idf_component_register(SRCS "replay.c" "ble_replay.c" INCLUDE_DIRS "." PRIV_REQUIRES esp_timer bt nvs_flash)
target_include_directories(${COMPONENT_LIB} PRIVATE "${CMAKE_BINARY_DIR}")
