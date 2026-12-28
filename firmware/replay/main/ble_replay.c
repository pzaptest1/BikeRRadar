#include "ble_replay.h"
#include <assert.h>
#include <string.h>
#include "esp_log.h"
#include "esp_timer.h"
#include "nvs_flash.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "host/ble_hs.h"
#include "host/util/util.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"

#define REPLAY_UUID(id) BLE_UUID128_INIT(0x57,0x11,0x80,0xac,0x09,0xc3,0xf8,0x8d,0xa2,0x4d,0xb7,0x8c,id,0xf1,0x85,0x3e)
static const ble_uuid128_t service = REPLAY_UUID(0), stream = REPLAY_UUID(1);
static const struct replay_event *rows;
static size_t total, index_next;
static uint16_t stream_handle, subscriber = BLE_HS_CONN_HANDLE_NONE;
static uint8_t address_type;
static int64_t epoch;
static struct ble_npl_callout timer;

static int access_stream(uint16_t conn, uint16_t attr, struct ble_gatt_access_ctxt *ctx, void *arg)
{
    return BLE_ATT_ERR_READ_NOT_PERMITTED;
}

static const struct ble_gatt_chr_def characteristics[] = {
    {.uuid = &stream.u, .flags = BLE_GATT_CHR_F_NOTIFY, .access_cb = access_stream,
     .val_handle = &stream_handle}, {0}
};
static const struct ble_gatt_svc_def services[] = {
    {.type = BLE_GATT_SVC_TYPE_PRIMARY, .uuid = &service.u, .characteristics = characteristics}, {0}
};

// The NimBLE host queue owns subscription state, packet transmission and timing.
static void send_due(struct ble_npl_event *event)
{
    if (subscriber == BLE_HS_CONN_HANDLE_NONE || index_next >= total) return;
    const int64_t wait_us = epoch + (int64_t)rows[index_next].ms * 1000 - esp_timer_get_time();
    if (wait_us > 0) {
        ble_npl_callout_reset(&timer, ble_npl_time_ms_to_ticks32((wait_us + 999) / 1000) + 1);
        return;
    }
    const char *json = rows[index_next].json;
    size_t length = strlen(json);
    uint8_t packet[244];
    size_t capacity = ble_att_mtu(subscriber) - 3;
    if (capacity > sizeof(packet)) capacity = sizeof(packet);
    if (capacity <= 5 || length > UINT16_MAX) goto failed;
    for (size_t offset = 0; offset < length;) {
        size_t n = length - offset;
        if (n > capacity - 5) n = capacity - 5;
        packet[0] = index_next;
        packet[1] = index_next >> 8;
        packet[2] = offset;
        packet[3] = offset >> 8;
        packet[4] = offset + n == length;
        memcpy(packet + 5, json + offset, n);
        struct os_mbuf *mb = ble_hs_mbuf_from_flat(packet, n + 5);
        if (!mb || ble_gatts_notify_custom(subscriber, stream_handle, mb)) goto failed;
        offset += n;
    }
    ++index_next;
    ble_npl_callout_reset(&timer, 1);
    return;
failed:
    ESP_LOGE("replay", "BLE send failed at event %u", (unsigned)index_next);
    ble_gap_terminate(subscriber, BLE_ERR_REM_USER_CONN_TERM);
}

static void advertise(void);

static int gap_event(struct ble_gap_event *e, void *arg)
{
    switch (e->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (e->connect.status) advertise();
        break;
    case BLE_GAP_EVENT_DISCONNECT:
        subscriber = BLE_HS_CONN_HANDLE_NONE;
        ble_npl_callout_stop(&timer);
        advertise();
        break;
    case BLE_GAP_EVENT_SUBSCRIBE:
        if (e->subscribe.attr_handle != stream_handle) break;
        ble_npl_callout_stop(&timer);
        subscriber = e->subscribe.cur_notify ? e->subscribe.conn_handle : BLE_HS_CONN_HANDLE_NONE;
        if (e->subscribe.cur_notify) {
            index_next = 0;
            epoch = esp_timer_get_time();
            ble_npl_callout_reset(&timer, 1);
        }
        break;
    }
    return 0;
}

static void advertise(void)
{
    struct ble_hs_adv_fields fields = {
        .flags = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP,
        .uuids128 = &service, .num_uuids128 = 1, .uuids128_is_complete = 1
    };
    struct ble_gap_adv_params params = {
        .conn_mode = BLE_GAP_CONN_MODE_UND, .disc_mode = BLE_GAP_DISC_MODE_GEN
    };
    ESP_ERROR_CHECK(ble_gap_adv_set_fields(&fields));
    ESP_ERROR_CHECK(ble_gap_adv_start(address_type, NULL, BLE_HS_FOREVER, &params, gap_event, NULL));
}

static void synced(void)
{
    subscriber = BLE_HS_CONN_HANDLE_NONE;
    ESP_ERROR_CHECK(ble_hs_util_ensure_addr(0));
    ESP_ERROR_CHECK(ble_hs_id_infer_auto(0, &address_type));
    advertise();
}

static void host(void *arg)
{
    nimble_port_run();
    nimble_port_freertos_deinit();
}

void ble_replay_init(const struct replay_event *events, size_t count)
{
    assert(count <= UINT16_MAX);
    rows = events;
    total = count;
    ESP_ERROR_CHECK(nvs_flash_init());
    ESP_ERROR_CHECK(nimble_port_init());
    ble_svc_gap_init();
    ble_svc_gatt_init();
    ESP_ERROR_CHECK(ble_svc_gap_device_name_set("VeloRadar Replay"));
    ESP_ERROR_CHECK(ble_gatts_count_cfg(services));
    ESP_ERROR_CHECK(ble_gatts_add_svcs(services));
    ble_npl_callout_init(&timer, nimble_port_get_dflt_eventq(), send_due, NULL);
    ble_hs_cfg.sync_cb = synced;
    nimble_port_freertos_init(host);
}
