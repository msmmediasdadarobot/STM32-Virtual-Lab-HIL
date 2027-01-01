#ifndef HIL_SAFE_H
#define HIL_SAFE_H
#include "hil_protocol.h"
/* L1 diagnostic core. Optional isolated onboard LED test only; lab channels locked. */
typedef enum { HIL_BOOT,HIL_SAFE,HIL_FAULT } hil_state_t;
typedef void (*hil_disable_fn)(void *context);
typedef bool (*hil_gpio_read_fn)(void);
typedef bool (*hil_led_pulse_fn)(void);
typedef bool (*hil_pwm_fn)(uint8_t duty_pct);
typedef bool (*hil_pwm_capture_fn)(uint8_t duty_pct,uint16_t *period,uint16_t *high);
typedef bool (*hil_adc_fn)(uint16_t *raw,uint16_t *cal);
typedef bool (*hil_dac_fn)(uint16_t code,uint16_t *raw);
typedef uint8_t (*hil_d1_fn)(void);
typedef bool (*hil_buffer_fn)(uint8_t,hil_frame_t *);
typedef struct {
 hil_state_t state;
 hil_disable_fn disable;
 hil_gpio_read_fn gpio_read;
 hil_led_pulse_fn led_pulse;
 hil_pwm_fn pwm;
 hil_pwm_capture_fn pwm_capture;
 hil_adc_fn adc;
 hil_dac_fn dac;
 hil_d1_fn d1;
 hil_buffer_fn buffer;
 hil_buffer_fn scope;
 bool scope_dc;
 bool universal;
 hil_gpio_read_fn buffer_busy;
 hil_gpio_read_fn g1_pulse;
 hil_gpio_read_fn g1_idle;
 bool tp02;
 uint32_t active_duration_us;
 bool led_active;
 uint64_t led_start_us;
 void *context;
 uint64_t last_seen_us;
 uint32_t next_seq;
 bool have_session;
 uint8_t rx[HIL_ENCODED_MAX];
 size_t rx_len;
 bool drop;
 uint32_t errors;
} hil_safe_t;
void hil_init(hil_safe_t *s,hil_disable_fn disable,void *context);
void hil_set_gpio_reader(hil_safe_t *,hil_gpio_read_fn);
void hil_set_led_driver(hil_safe_t *,hil_led_pulse_fn);
void hil_set_pwm_driver(hil_safe_t *,hil_pwm_fn);
void hil_set_pwm_capture_driver(hil_safe_t *,hil_pwm_capture_fn);
void hil_set_adc_reader(hil_safe_t *,hil_adc_fn);
void hil_set_dac_driver(hil_safe_t *,hil_dac_fn);
void hil_set_d1_reader(hil_safe_t *,hil_d1_fn);
void hil_set_scope_driver(hil_safe_t *,hil_buffer_fn);
void hil_set_scope_dc_driver(hil_safe_t *,hil_buffer_fn);
void hil_set_buffer_driver(hil_safe_t *,hil_buffer_fn);
bool hil_set_universal(hil_safe_t *,hil_gpio_read_fn);
void hil_set_g1_driver(hil_safe_t *,hil_gpio_read_fn,hil_gpio_read_fn);
void hil_set_tp02_driver(hil_safe_t *,hil_gpio_read_fn,hil_gpio_read_fn);
void hil_fault(hil_safe_t *s);
void hil_tick(hil_safe_t *s,uint64_t now);
bool hil_dispatch(hil_safe_t *s,const hil_frame_t *in,uint64_t now,hil_frame_t *out);
bool hil_feed(hil_safe_t *s,uint8_t byte,uint64_t now,hil_frame_t *out);
#endif
