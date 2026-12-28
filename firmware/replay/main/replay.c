#include <stdint.h>
#include <stdio.h>

#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "ble_replay.h"

static const struct replay_event events[] = {
#include "walk_events.inc"
};

void app_main(void)
{
    ble_replay_init(events, sizeof(events) / sizeof(events[0]));
    const int64_t start_us = esp_timer_get_time();
    for (size_t i = 0; i < sizeof(events) / sizeof(events[0]); ++i) {
        const int64_t deadline_us = start_us + (int64_t)events[i].ms * 1000;
        while (esp_timer_get_time() < deadline_us) {
            vTaskDelay(1);
        }
        puts(events[i].json);
    }
    fflush(stdout);
}
