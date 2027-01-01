#ifndef HIL_BUFFER_H
#define HIL_BUFFER_H
#include "hil_protocol.h"
#define HIL_BUFFER_COUNT 12000u
#define HIL_BUFFER_PAGE 120u
typedef enum { BUFFER_IDLE, BUFFER_CAPTURING, BUFFER_READY } hil_buffer_state_t;
typedef struct {
 volatile uint16_t count;
 volatile uint8_t state;
 uint16_t cursor;
 uint32_t origin;
 volatile uint32_t time_us[HIL_BUFFER_COUNT];
 volatile uint8_t bits[HIL_BUFFER_COUNT];
} hil_buffer_t;
bool hil_buffer_start(hil_buffer_t *);
void hil_buffer_sample(hil_buffer_t *,uint32_t,uint8_t);
bool hil_buffer_command(hil_buffer_t *,uint8_t,hil_frame_t *);
#endif
