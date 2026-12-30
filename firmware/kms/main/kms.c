#include "kms.h"

#include <ctype.h>
#include <stdio.h>
#include <string.h>

#include "mbedtls/ctr_drbg.h"
#include "mbedtls/entropy.h"
#include "mbedtls/gcm.h"
#include "mbedtls/hkdf.h"
#include "mbedtls/net_sockets.h"
#include "mbedtls/platform_util.h"
#include "mbedtls/ssl.h"
#include "nghttp2/nghttp2.h"
#include "psa/crypto.h"

#define MAX_BODY 256
#define MAX_STREAMS 2
#define IDLE_MS 10000
#define GRPC_INVALID_ARGUMENT 3
#define GRPC_PERMISSION_DENIED 7
#define GRPC_UNIMPLEMENTED 12
#define GRPC_INTERNAL 13

typedef struct {
  int used;
  char path[48];
  uint8_t body[MAX_BODY];
  size_t body_len;
  int too_long;
  uint8_t reply[5 + 2 + KMS_SEALED_SIZE];
  size_t reply_len, reply_sent;
} stream;

typedef struct {
  const kms_config *cfg;
  mbedtls_ctr_drbg_context *rng;
  mbedtls_ssl_context *ssl;
  uint8_t peer[4];
  stream streams[MAX_STREAMS];
} conn;

static int hex_digit(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  c = (char)tolower((unsigned char)c);
  return c >= 'a' && c <= 'f' ? c - 'a' + 10 : -1;
}

int kms_parse_master(uint8_t out[KMS_KEY_SIZE], const char *hex) {
  if (strlen(hex) != 2 * KMS_KEY_SIZE) return -1;
  for (size_t i = 0; i < KMS_KEY_SIZE; i++) {
    int high = hex_digit(hex[2 * i]), low = hex_digit(hex[2 * i + 1]);
    if (high < 0 || low < 0) return -1;
    out[i] = (uint8_t)(high << 4 | low);
  }
  return 0;
}

int kms_parse_nodes(kms_config *cfg, const char *text) {
  cfg->node_count = 0;
  while (*text) {
    if (cfg->node_count == KMS_MAX_NODES || strlen(text) <= KMS_UUID_SIZE) return -1;
    kms_node *node = &cfg->nodes[cfg->node_count];
    for (size_t i = 0; i < KMS_UUID_SIZE; i++) {
      node->uuid[i] = (char)tolower((unsigned char)text[i]);
      if (node->uuid[i] != '-' && hex_digit(node->uuid[i]) < 0) return -1;
    }
    node->uuid[KMS_UUID_SIZE] = 0;
    unsigned a, b, c, d;
    int used = 0;
    if (sscanf(text + KMS_UUID_SIZE, "=%3u.%3u.%3u.%3u%n", &a, &b, &c, &d, &used) != 4 || a > 255 ||
        b > 255 || c > 255 || d > 255)
      return -1;
    node->ip[0] = (uint8_t)a, node->ip[1] = (uint8_t)b;
    node->ip[2] = (uint8_t)c, node->ip[3] = (uint8_t)d;
    cfg->node_count++;
    text += KMS_UUID_SIZE + used;
    if (*text == ',') {
      if (!*++text) return -1;
    } else if (*text) {
      return -1;
    }
  }
  return cfg->node_count ? 0 : -1;
}

int kms_node_key(const uint8_t master[KMS_KEY_SIZE], const char *uuid, uint8_t out[KMS_KEY_SIZE]) {
  char info[14 + KMS_UUID_SIZE];
  int len = snprintf(info, sizeof info, "infra-kms/v1/%s", uuid);
  if (len != 13 + KMS_UUID_SIZE) return -1;
  return mbedtls_hkdf(mbedtls_md_info_from_type(MBEDTLS_MD_SHA256), NULL, 0, master, KMS_KEY_SIZE,
                      (const uint8_t *)info, (size_t)len, out, KMS_KEY_SIZE);
}

static int read_varint(const uint8_t **p, const uint8_t *end, uint32_t *out) {
  *out = 0;
  for (int shift = 0; shift < 28; shift += 7) {
    if (*p == end) return -1;
    uint8_t byte = *(*p)++;
    *out |= (uint32_t)(byte & 0x7f) << shift;
    if (!(byte & 0x80)) return 0;
  }
  return -1;
}

// Request: field 1 is the node UUID, field 2 the data. Both are length-delimited.
static int parse_request(const uint8_t *p, size_t len, char uuid[KMS_UUID_SIZE + 1],
                         const uint8_t **data, size_t *data_len) {
  if (len < 5 || p[0] != 0 || ((uint32_t)p[1] << 24 | p[2] << 16 | p[3] << 8 | p[4]) != len - 5)
    return -1;
  const uint8_t *end = p + len;
  p += 5;
  uuid[0] = 0, *data = NULL, *data_len = 0;
  while (p < end) {
    uint32_t tag, size;
    if (read_varint(&p, end, &tag) || (tag & 7) != 2 || read_varint(&p, end, &size) ||
        size > (size_t)(end - p))
      return -1;
    if (tag >> 3 == 1) {
      if (size != KMS_UUID_SIZE) return -1;
      for (size_t i = 0; i < size; i++) uuid[i] = (char)tolower(p[i]);
      uuid[size] = 0;
    } else if (tag >> 3 == 2) {
      *data = p, *data_len = size;
    }
    p += size;
  }
  return uuid[0] && *data ? 0 : -1;
}

// Returns a gRPC status. On 0 the framed reply is in s->reply.
static int answer(conn *c, stream *s) {
  int sealing = !strcmp(s->path, "/sidero.kms.KMSService/Seal");
  if (!sealing && strcmp(s->path, "/sidero.kms.KMSService/Unseal")) return GRPC_UNIMPLEMENTED;

  char uuid[KMS_UUID_SIZE + 1];
  const uint8_t *data;
  size_t data_len;
  if (s->too_long || parse_request(s->body, s->body_len, uuid, &data, &data_len))
    return GRPC_INVALID_ARGUMENT;

  // Refuse before any key work. A volume sealed for an unknown node could be lost.
  int allowed = 0;
  for (size_t i = 0; i < c->cfg->node_count; i++)
    allowed |= !strcmp(uuid, c->cfg->nodes[i].uuid) && !memcmp(c->peer, c->cfg->nodes[i].ip, 4);
  // The UUID comes from the network: print it only when it is a known one.
  printf("kms: %s %s from %u.%u.%u.%u\n", sealing ? "seal" : "unseal", allowed ? uuid : "REFUSED",
         c->peer[0], c->peer[1], c->peer[2], c->peer[3]);
  if (!allowed) return GRPC_PERMISSION_DENIED;
  if (data_len != (sealing ? KMS_KEY_SIZE : KMS_SEALED_SIZE)) return GRPC_INVALID_ARGUMENT;

  uint8_t key[KMS_KEY_SIZE], *out = s->reply + 7;
  size_t out_len = sealing ? KMS_SEALED_SIZE : KMS_KEY_SIZE;
  mbedtls_gcm_context gcm;
  mbedtls_gcm_init(&gcm);
  int err = kms_node_key(c->cfg->master, uuid, key);
  if (!err) err = mbedtls_gcm_setkey(&gcm, MBEDTLS_CIPHER_ID_AES, key, 256);
  if (!err && sealing) {
    err = mbedtls_ctr_drbg_random(c->rng, out, 12);
    if (!err)
      err = mbedtls_gcm_crypt_and_tag(&gcm, MBEDTLS_GCM_ENCRYPT, KMS_KEY_SIZE, out, 12, NULL, 0,
                                      data, out + 12, 16, out + 12 + KMS_KEY_SIZE);
  } else if (!err) {
    err = mbedtls_gcm_auth_decrypt(&gcm, KMS_KEY_SIZE, data, 12, NULL, 0, data + 12 + KMS_KEY_SIZE,
                                   16, data + 12, out);
  }
  mbedtls_gcm_free(&gcm);
  mbedtls_platform_zeroize(key, sizeof key);
  if (err) {
    printf("kms: failed (-0x%04x)\n", (unsigned)-err);
    return err == MBEDTLS_ERR_GCM_AUTH_FAILED ? GRPC_PERMISSION_DENIED : GRPC_INTERNAL;
  }

  // gRPC frame, then Response: field 1 is the data.
  uint8_t head[7] = {0, 0, 0, 0, (uint8_t)(2 + out_len), 1 << 3 | 2, (uint8_t)out_len};
  memcpy(s->reply, head, sizeof head);
  s->reply_len = sizeof head + out_len;
  return 0;
}

#define HEADER(n, v)                                                                               \
  {(uint8_t *)(n), (uint8_t *)(v), strlen(n), strlen(v), NGHTTP2_NV_FLAG_NONE}

static ssize_t read_reply(nghttp2_session *h2, int32_t id, uint8_t *buf, size_t len,
                          uint32_t *flags, nghttp2_data_source *source, void *user) {
  (void)user;
  stream *s = source->ptr;
  size_t n = s->reply_len - s->reply_sent;
  if (n > len) n = len;
  memcpy(buf, s->reply + s->reply_sent, n);
  s->reply_sent += n;
  if (s->reply_sent == s->reply_len) {
    nghttp2_nv trailer[] = {HEADER("grpc-status", "0")};
    *flags |= NGHTTP2_DATA_FLAG_EOF | NGHTTP2_DATA_FLAG_NO_END_STREAM;
    if (nghttp2_submit_trailer(h2, id, trailer, 1)) return NGHTTP2_ERR_CALLBACK_FAILURE;
  }
  return (ssize_t)n;
}

static int on_begin_headers(nghttp2_session *h2, const nghttp2_frame *frame, void *user) {
  conn *c = user;
  if (frame->hd.type != NGHTTP2_HEADERS || frame->headers.cat != NGHTTP2_HCAT_REQUEST) return 0;
  for (size_t i = 0; i < MAX_STREAMS; i++)
    if (!c->streams[i].used) {
      c->streams[i].used = 1;
      return nghttp2_session_set_stream_user_data(h2, frame->hd.stream_id, &c->streams[i])
                 ? NGHTTP2_ERR_CALLBACK_FAILURE
                 : 0;
    }
  return NGHTTP2_ERR_TEMPORAL_CALLBACK_FAILURE; // resets this stream only
}

static int on_header(nghttp2_session *h2, const nghttp2_frame *frame, const uint8_t *name,
                     size_t name_len, const uint8_t *value, size_t value_len, uint8_t flags,
                     void *user) {
  (void)flags, (void)user;
  stream *s = nghttp2_session_get_stream_user_data(h2, frame->hd.stream_id);
  if (s && name_len == 5 && !memcmp(name, ":path", 5) && value_len < sizeof s->path) {
    memcpy(s->path, value, value_len);
    s->path[value_len] = 0;
  }
  return 0;
}

static int on_data(nghttp2_session *h2, uint8_t flags, int32_t id, const uint8_t *data, size_t len,
                   void *user) {
  (void)flags, (void)user;
  stream *s = nghttp2_session_get_stream_user_data(h2, id);
  if (!s) return 0;
  if (len > sizeof s->body - s->body_len) {
    s->too_long = 1;
    return 0;
  }
  memcpy(s->body + s->body_len, data, len);
  s->body_len += len;
  return 0;
}

static int on_frame(nghttp2_session *h2, const nghttp2_frame *frame, void *user) {
  if ((frame->hd.type != NGHTTP2_DATA && frame->hd.type != NGHTTP2_HEADERS) ||
      !(frame->hd.flags & NGHTTP2_FLAG_END_STREAM))
    return 0;
  stream *s = nghttp2_session_get_stream_user_data(h2, frame->hd.stream_id);
  if (!s) return 0;

  int status = answer(user, s);
  mbedtls_platform_zeroize(s->body, sizeof s->body);
  if (!status) {
    nghttp2_nv headers[] = {HEADER(":status", "200"), HEADER("content-type", "application/grpc")};
    nghttp2_data_provider body = {.source.ptr = s, .read_callback = read_reply};
    return nghttp2_submit_response(h2, frame->hd.stream_id, headers, 2, &body)
               ? NGHTTP2_ERR_CALLBACK_FAILURE
               : 0;
  }
  char code[4];
  snprintf(code, sizeof code, "%d", status);
  nghttp2_nv headers[] = {HEADER(":status", "200"), HEADER("content-type", "application/grpc"),
                          HEADER("grpc-status", code), HEADER("grpc-message", "refused")};
  return nghttp2_submit_response(h2, frame->hd.stream_id, headers, 4, NULL)
             ? NGHTTP2_ERR_CALLBACK_FAILURE
             : 0;
}

static int on_close(nghttp2_session *h2, int32_t id, uint32_t error, void *user) {
  (void)error, (void)user;
  stream *s = nghttp2_session_get_stream_user_data(h2, id);
  if (s) mbedtls_platform_zeroize(s, sizeof *s);
  return 0;
}

static int flush(conn *c, nghttp2_session *h2) {
  const uint8_t *data;
  ssize_t len;
  while ((len = nghttp2_session_mem_send(h2, &data)) > 0) {
    while (len > 0) {
      int n = mbedtls_ssl_write(c->ssl, data, (size_t)len);
      if (n == MBEDTLS_ERR_SSL_WANT_READ || n == MBEDTLS_ERR_SSL_WANT_WRITE) continue;
      if (n <= 0) return -1;
      data += n, len -= n;
    }
  }
  return len < 0 ? -1 : 0;
}

static void serve_connection(conn *c) {
  int err;
  while ((err = mbedtls_ssl_handshake(c->ssl)))
    if (err != MBEDTLS_ERR_SSL_WANT_READ && err != MBEDTLS_ERR_SSL_WANT_WRITE) {
      printf("kms: TLS handshake failed (-0x%04x)\n", (unsigned)-err);
      return;
    }

  nghttp2_session_callbacks *callbacks;
  if (nghttp2_session_callbacks_new(&callbacks)) return;
  nghttp2_session_callbacks_set_on_begin_headers_callback(callbacks, on_begin_headers);
  nghttp2_session_callbacks_set_on_header_callback(callbacks, on_header);
  nghttp2_session_callbacks_set_on_data_chunk_recv_callback(callbacks, on_data);
  nghttp2_session_callbacks_set_on_frame_recv_callback(callbacks, on_frame);
  nghttp2_session_callbacks_set_on_stream_close_callback(callbacks, on_close);
  nghttp2_session *h2;
  err = nghttp2_session_server_new(&h2, callbacks, c);
  nghttp2_session_callbacks_del(callbacks);
  if (err) return;

  nghttp2_settings_entry settings[] = {{NGHTTP2_SETTINGS_MAX_CONCURRENT_STREAMS, MAX_STREAMS},
                                       {NGHTTP2_SETTINGS_MAX_HEADER_LIST_SIZE, 4096}};
  uint8_t buf[1024];
  err = nghttp2_submit_settings(h2, NGHTTP2_FLAG_NONE, settings, 2);
  while (!err && !flush(c, h2) && (nghttp2_session_want_read(h2) || nghttp2_session_want_write(h2))) {
    int n = mbedtls_ssl_read(c->ssl, buf, sizeof buf);
    if (n == MBEDTLS_ERR_SSL_WANT_READ || n == MBEDTLS_ERR_SSL_WANT_WRITE) continue;
    if (n <= 0 || nghttp2_session_mem_recv(h2, buf, (size_t)n) < 0) break;
  }
  mbedtls_platform_zeroize(buf, sizeof buf);
  nghttp2_session_del(h2);
  mbedtls_ssl_close_notify(c->ssl);
}

int kms_serve(const kms_config *cfg, const char *port) {
  static const char *alpn[] = {"h2", NULL};
  mbedtls_entropy_context entropy;
  mbedtls_ctr_drbg_context rng;
  mbedtls_ssl_config tls;
  mbedtls_x509_crt cert;
  mbedtls_pk_context key;
  mbedtls_net_context listener;
  mbedtls_entropy_init(&entropy);
  mbedtls_ctr_drbg_init(&rng);
  mbedtls_ssl_config_init(&tls);
  mbedtls_x509_crt_init(&cert);
  mbedtls_pk_init(&key);
  mbedtls_net_init(&listener);

  int err = psa_crypto_init() != PSA_SUCCESS;
  if (!err) err = mbedtls_ctr_drbg_seed(&rng, mbedtls_entropy_func, &entropy, NULL, 0);
  if (!err)
    err = mbedtls_x509_crt_parse(&cert, (const uint8_t *)cfg->cert_pem, strlen(cfg->cert_pem) + 1);
  if (!err)
    err = mbedtls_pk_parse_key(&key, (const uint8_t *)cfg->key_pem, strlen(cfg->key_pem) + 1, NULL,
                               0, mbedtls_ctr_drbg_random, &rng);
  if (!err) err = mbedtls_pk_check_pair(&cert.pk, &key, mbedtls_ctr_drbg_random, &rng);
  if (!err)
    err = mbedtls_ssl_config_defaults(&tls, MBEDTLS_SSL_IS_SERVER, MBEDTLS_SSL_TRANSPORT_STREAM,
                                      MBEDTLS_SSL_PRESET_DEFAULT);
  if (!err) {
    mbedtls_ssl_conf_rng(&tls, mbedtls_ctr_drbg_random, &rng);
    mbedtls_ssl_conf_min_tls_version(&tls, MBEDTLS_SSL_VERSION_TLS1_3);
    mbedtls_ssl_conf_read_timeout(&tls, IDLE_MS);
    err = mbedtls_ssl_conf_alpn_protocols(&tls, alpn);
  }
  if (!err) err = mbedtls_ssl_conf_own_cert(&tls, &cert, &key);
  if (!err) err = mbedtls_net_bind(&listener, NULL, port, MBEDTLS_NET_PROTO_TCP);
  if (err) {
    printf("kms: setup failed (-0x%04x)\n", (unsigned)(err < 0 ? -err : err));
    return -1;
  }
  printf("kms: listening on port %s for %u nodes\n", port, (unsigned)cfg->node_count);

  for (;;) {
    mbedtls_net_context client;
    mbedtls_net_init(&client);
    uint8_t ip[16];
    size_t ip_len = 0;
    if (mbedtls_net_accept(&listener, &client, ip, sizeof ip, &ip_len)) continue;

    // An IPv4 peer has 4 bytes, or 16 when it is mapped into IPv6.
    conn c = {.cfg = cfg, .rng = &rng};
    int known = 0;
    if (ip_len == 4 || ip_len == 16) memcpy(c.peer, ip + ip_len - 4, 4);
    for (size_t i = 0; i < cfg->node_count; i++) known |= !memcmp(c.peer, cfg->nodes[i].ip, 4);
    if (known) {
      mbedtls_ssl_context ssl;
      mbedtls_ssl_init(&ssl);
      c.ssl = &ssl;
      if (!mbedtls_ssl_setup(&ssl, &tls)) {
        mbedtls_ssl_set_bio(&ssl, &client, mbedtls_net_send, NULL, mbedtls_net_recv_timeout);
        serve_connection(&c);
      }
      mbedtls_ssl_free(&ssl);
      mbedtls_platform_zeroize(&c, sizeof c);
    } else {
      printf("kms: closed a connection from %u.%u.%u.%u\n", c.peer[0], c.peer[1], c.peer[2],
             c.peer[3]);
    }
    mbedtls_net_free(&client);
  }
}
