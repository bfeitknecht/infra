// Portable core of the disk key server. It speaks the Talos KMS protocol and
// derives the same node keys as images/kms (Go, the reference).
#pragma once

#include <stddef.h>
#include <stdint.h>

#define KMS_KEY_SIZE 32
#define KMS_UUID_SIZE 36
#define KMS_MAX_NODES 4
#define KMS_SEALED_SIZE (12 + KMS_KEY_SIZE + 16) // nonce, passphrase, tag

typedef struct {
  char uuid[KMS_UUID_SIZE + 1]; // lower case
  uint8_t ip[4];                // the only address that may use this UUID
} kms_node;

typedef struct {
  uint8_t master[KMS_KEY_SIZE];
  kms_node nodes[KMS_MAX_NODES];
  size_t node_count;
  const char *cert_pem;
  const char *key_pem;
} kms_config;

// Parse "uuid=ip,uuid=ip". Returns 0 on success.
int kms_parse_nodes(kms_config *cfg, const char *text);

// Parse 64 hexadecimal characters. Returns 0 on success.
int kms_parse_master(uint8_t out[KMS_KEY_SIZE], const char *hex);

// This derivation must never change: it opens existing disks.
int kms_node_key(const uint8_t master[KMS_KEY_SIZE], const char *uuid, uint8_t out[KMS_KEY_SIZE]);

// Serve one connection at a time. Returns only on a setup error.
int kms_serve(const kms_config *cfg, const char *port);
