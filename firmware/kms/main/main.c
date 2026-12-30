// Board part of the disk key server: settings, Wi-Fi with a fixed address, start.
#include <stdio.h>
#include <string.h>

#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "kms.h"
#include "nvs_flash.h"

// No DHCP: that server runs on the nodes that wait for this board. No gateway: the
// board can only talk to the LAN.
#define ADDRESS "10.10.20.12"
#define NETMASK "255.255.0.0"
#define PORT "4050"

#define VALUE_SIZE 2048

static const char *const names[] = {"nodes", "cert", "key", "master", "ssid", "password"};
enum { NODES, CERT, KEY, MASTER, SSID, PASSWORD, COUNT };
static char values[COUNT][VALUE_SIZE];

static int load(nvs_handle_t nvs) {
  int missing = 0;
  for (int i = 0; i < COUNT; i++) {
    size_t size = VALUE_SIZE;
    missing += nvs_get_str(nvs, names[i], values[i], &size) != ESP_OK;
  }
  return missing;
}

// Ask for missing settings as "name value" lines over USB. A complete board accepts
// none: erase the nvs partition to start again. PEM text has "\n" for a new line.
static void setup(nvs_handle_t nvs) {
  static char line[VALUE_SIZE + 16];
  usb_serial_jtag_driver_config_t usb = {.tx_buffer_size = 1024, .rx_buffer_size = 4096};
  ESP_ERROR_CHECK(usb_serial_jtag_driver_install(&usb));
  usb_serial_jtag_vfs_use_driver();
  usb_serial_jtag_vfs_set_rx_line_endings(ESP_LINE_ENDINGS_LF);

  while (load(nvs)) {
    printf("setup: missing");
    for (int i = 0; i < COUNT; i++)
      if (!values[i][0]) printf(" %s", names[i]);
    printf("\n");
    if (!fgets(line, sizeof line, stdin)) {
      vTaskDelay(pdMS_TO_TICKS(500));
      continue;
    }
    line[strcspn(line, "\r\n")] = 0;
    char *value = strchr(line, ' ');
    if (!value) continue;
    *value++ = 0;
    char *out = value;
    for (char *in = value; *in; in++)
      if (in[0] == '\\' && in[1] == 'n' && strncmp(line, "password", 9))
        *out++ = '\n', in++;
      else
        *out++ = *in;
    *out = 0;

    // Never print a value.
    int known = 0;
    for (int i = 0; i < COUNT; i++) known |= !strcmp(line, names[i]);
    static kms_config check;
    if (!known || !*value || (!strcmp(line, "master") && kms_parse_master(check.master, value)) ||
        (!strcmp(line, "nodes") && kms_parse_nodes(&check, value))) {
      printf("setup: refused\n");
    } else {
      ESP_ERROR_CHECK(nvs_set_str(nvs, line, value));
      ESP_ERROR_CHECK(nvs_commit(nvs));
      printf("setup: saved %s\n", line);
    }
    memset(line, 0, sizeof line);
  }
  printf("setup: complete\n");
  vTaskDelay(pdMS_TO_TICKS(500));
  esp_restart();
}

static void on_wifi(void *arg, esp_event_base_t base, int32_t id, void *data) {
  (void)arg, (void)base;
  if (id == WIFI_EVENT_STA_DISCONNECTED) {
    printf("wifi: disconnected (reason %d)\n", ((wifi_event_sta_disconnected_t *)data)->reason);
    vTaskDelay(pdMS_TO_TICKS(1000));
  }
  if (id == WIFI_EVENT_STA_CONNECTED) printf("wifi: connected, address " ADDRESS "\n");
  if (id == WIFI_EVENT_STA_START || id == WIFI_EVENT_STA_DISCONNECTED) esp_wifi_connect();
}

static void start_wifi(void) {
  ESP_ERROR_CHECK(esp_netif_init());
  ESP_ERROR_CHECK(esp_event_loop_create_default());
  esp_netif_t *netif = esp_netif_create_default_wifi_sta();
  esp_netif_ip_info_t ip = {0};
  ESP_ERROR_CHECK(esp_netif_str_to_ip4(ADDRESS, &ip.ip));
  ESP_ERROR_CHECK(esp_netif_str_to_ip4(NETMASK, &ip.netmask));
  ESP_ERROR_CHECK(esp_netif_dhcpc_stop(netif));
  ESP_ERROR_CHECK(esp_netif_set_ip_info(netif, &ip));

  wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
  ESP_ERROR_CHECK(esp_wifi_init(&init));
  ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
  ESP_ERROR_CHECK(esp_event_handler_register(WIFI_EVENT, ESP_EVENT_ANY_ID, on_wifi, NULL));
  wifi_config_t wifi = {.sta = {.threshold.authmode = WIFI_AUTH_WPA2_PSK,
                                .sae_pwe_h2e = WPA3_SAE_PWE_BOTH,
                                .scan_method = WIFI_ALL_CHANNEL_SCAN}};
  strncpy((char *)wifi.sta.ssid, values[SSID], sizeof wifi.sta.ssid);
  strncpy((char *)wifi.sta.password, values[PASSWORD], sizeof wifi.sta.password);
  ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
  ESP_ERROR_CHECK(esp_wifi_set_config(WIFI_IF_STA, &wifi));
  ESP_ERROR_CHECK(esp_wifi_start());
  ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
}

static void serve(void *arg) {
  (void)arg;
  static kms_config cfg;
  if (kms_parse_master(cfg.master, values[MASTER]) || kms_parse_nodes(&cfg, values[NODES])) {
    printf("kms: bad settings\n");
  } else {
    cfg.cert_pem = values[CERT];
    cfg.key_pem = values[KEY];
    kms_serve(&cfg, PORT);
  }
  // Only a setup error comes here. Do not restart in a fast loop.
  vTaskDelay(pdMS_TO_TICKS(10000));
  esp_restart();
}

void app_main(void) {
  // No automatic erase on an error: that would delete the master key.
  ESP_ERROR_CHECK(nvs_flash_init());
  nvs_handle_t nvs;
  ESP_ERROR_CHECK(nvs_open("kms", NVS_READWRITE, &nvs));
  if (load(nvs)) setup(nvs);
  nvs_close(nvs);
  start_wifi();
  xTaskCreate(serve, "kms", 16384, NULL, 5, NULL);
}
