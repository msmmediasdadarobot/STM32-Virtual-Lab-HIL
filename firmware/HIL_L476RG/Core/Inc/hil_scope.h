#ifndef HIL_SCOPE_H
#define HIL_SCOPE_H
#include "hil_protocol.h"
#define HIL_SCOPE_COUNT 1000u
#define HIL_SCOPE_PAGE 100u
typedef struct {
 uint16_t count,cursor;
 bool ready;
 uint32_t time_us[HIL_SCOPE_COUNT];
 uint16_t adc[HIL_SCOPE_COUNT];
} hil_scope_t;
void hil_scope_reset(hil_scope_t *);
bool hil_scope_add(hil_scope_t *,uint32_t stamp,uint16_t adc);
bool hil_scope_finish(hil_scope_t *,hil_frame_t *);
bool hil_scope_next(hil_scope_t *,hil_frame_t *);
#endif
