idf_component_register(SRCS "main.c" "kms.c"
                       PRIV_REQUIRES mbedtls nvs_flash esp_wifi esp_netif esp_event esp_driver_usb_serial_jtag)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror -Wno-deprecated-declarations
                                                -Wno-missing-field-initializers)
