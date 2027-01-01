#ifndef HIL_CONTROLLER_H
#define HIL_CONTROLLER_H
#include "hil_protocol.h"

/* Channel IDs match the PC protocol. All levels are integer mV or Hz. */
enum { HIL_CH_S1=1,HIL_CH_A1=2,HIL_CH_P1=3,HIL_CH_G1=4,HIL_CH_G3=5,HIL_CH_D1=6 };
typedef enum { HC_SAFE,HC_CONFIGURED,HC_ARMED,HC_RUNNING,HC_FAULT } hc_state_t;
typedef struct {
 void *ctx;
 /* qualify must verify interlock and hardware before configure/arm/drive.
    A fixture may qualify itself only when explicitly marked fixture. */
 bool (*qualify)(void *);
 bool (*configure)(void *,uint8_t profile);
 bool (*drive)(void *,uint8_t channel,uint32_t value);
 void (*isolate)(void *);
 bool fixture;
} hc_io_t;
typedef struct {
 hc_io_t io;
 hc_state_t state;
 uint8_t profile;
 uint32_t value;
 uint64_t heartbeat_us;
 uint32_t tx_seq,last_seq;
 bool session,has_last;
 hil_frame_t last_request,last_response;
 uint8_t rx[HIL_ENCODED_MAX];
 size_t rx_len;
 bool dropping;
 uint32_t errors;
} hc_t;
void hc_init(hc_t *,hc_io_t);
void hc_tick(hc_t *,uint64_t now);
void hc_fault(hc_t *);
bool hc_dispatch(hc_t *,const hil_frame_t *,uint64_t,hil_frame_t *);
bool hc_feed(hc_t *,uint8_t,uint64_t,hil_frame_t *);
bool hc_edge(hc_t *,uint8_t channel,uint8_t level,uint64_t now,hil_frame_t *);
bool hc_samples(hc_t *,uint8_t channel,uint32_t period_ns,const uint16_t *,uint16_t count,uint64_t first_us,hil_frame_t *);
#endif
