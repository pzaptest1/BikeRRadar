#pragma once
#include <stdint.h>
#include <stddef.h>

struct replay_event {
    uint32_t ms;
    const char *json;
};

void ble_replay_init(const struct replay_event *events, size_t count);
