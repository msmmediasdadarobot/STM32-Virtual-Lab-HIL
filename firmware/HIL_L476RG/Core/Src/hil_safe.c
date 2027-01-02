#include "hil_safe.h"
#include <string.h>
#ifdef HIL_STATUS_DIAGNOSTIC
#define UNIVERSAL_VERSION "0.31.0-universal-status"
#else
#define UNIVERSAL_VERSION "0.22.0-universal-diag"
#endif
/* Small bounded JSON response builder; no libc printf required on target. */
static void answer_payload(hil_frame_t *out,uint32_t seq,const char *suffix){
 char digits[10];unsigned n=0;const char prefix[]="{\"seq\":";
 do{digits[n++]=(char)('0'+seq%10u);seq/=10u;}while(seq);
 size_t offset=sizeof prefix-1;
 memcpy(out->data,prefix,offset);
 while(n)out->data[offset++]=(uint8_t)digits[--n];
 size_t len=strlen(suffix);memcpy(out->data+offset,suffix,len);out->len=(uint16_t)(offset+len);
}
static void isolate(hil_safe_t *s){if(s->disable)s->disable(s->context);s->led_active=false;}
static bool exact_payload(const hil_frame_t *in,const char *p){
 size_t n=strlen(p);if(in->len!=n)return false;
 for(size_t i=0;i<n;i++)if(in->data[i]!=(uint8_t)p[i])return false;
 return true;
}
void hil_init(hil_safe_t *s,hil_disable_fn fn,void *context){
 memset(s,0,sizeof(*s));s->state=HIL_BOOT;s->disable=fn;s->context=context;
 isolate(s);s->state=HIL_SAFE;
}
void hil_set_gpio_reader(hil_safe_t *s,hil_gpio_read_fn fn){s->gpio_read=fn;}
void hil_set_led_driver(hil_safe_t *s,hil_led_pulse_fn fn){s->led_pulse=fn;}
void hil_set_pwm_driver(hil_safe_t *s,hil_pwm_fn fn){s->pwm=fn;}
void hil_set_pwm_capture_driver(hil_safe_t *s,hil_pwm_capture_fn fn){s->pwm_capture=fn;}
void hil_set_adc_reader(hil_safe_t *s,hil_adc_fn fn){s->adc=fn;}
void hil_set_dac_driver(hil_safe_t *s,hil_dac_fn fn){s->dac=fn;}
void hil_set_d1_reader(hil_safe_t *s,hil_d1_fn fn){s->d1=fn;}
void hil_set_scope_driver(hil_safe_t *s,hil_buffer_fn fn){s->scope=fn;}
void hil_set_scope_dc_driver(hil_safe_t *s,hil_buffer_fn fn){s->scope=fn;s->scope_dc=true;}
void hil_set_buffer_driver(hil_safe_t *s,hil_buffer_fn fn){s->buffer=fn;}
bool hil_set_universal(hil_safe_t *s,hil_gpio_read_fn busy){
 if(!s||!busy||!s->gpio_read||!s->d1||!s->led_pulse||!s->pwm||!s->pwm_capture||
    !s->buffer||!s->scope||!s->scope_dc||!s->tp02||!s->g1_pulse||!s->g1_idle)return false;
 s->universal=true;s->buffer_busy=busy;return true;
}
void hil_set_g1_driver(hil_safe_t *s,hil_gpio_read_fn pulse,hil_gpio_read_fn idle){s->g1_pulse=pulse;s->g1_idle=idle;}
void hil_set_tp02_driver(hil_safe_t *s,hil_gpio_read_fn pulse,hil_gpio_read_fn idle){hil_set_g1_driver(s,pulse,idle);s->tp02=true;}
static size_t append_uint(uint8_t *dst,uint16_t v){
 uint8_t d[5];size_t n=0,k=0;do{d[n++]=(uint8_t)(48+v%10u);v/=10u;}while(v);
 while(n)dst[k++]=d[--n];
 return k;
}
void hil_fault(hil_safe_t *s){isolate(s);s->state=HIL_FAULT;s->have_session=false;}
void hil_tick(hil_safe_t *s,uint64_t now){
 if(s->led_active&&(now<s->led_start_us||now-s->led_start_us>=s->active_duration_us))isolate(s);
 if(s->have_session && (now<s->last_seen_us||now-s->last_seen_us>=1000000u))hil_fault(s);
}
bool hil_dispatch(hil_safe_t *s,const hil_frame_t *in,uint64_t now,hil_frame_t *out){
 if(!s||!in||!out)return false;
 hil_tick(s,now);
 memset(out,0,sizeof(*out));out->seq=++s->next_seq;out->time_us=now;out->flags=2;
 if(in->type==HIL_HELLO){
  /* CAPS frame contains only capabilities actually implemented. */
  s->last_seen_us=now;
  if(s->buffer){
   uint8_t command=255;
   if(exact_payload(in,"{\"diagnostic\":\"buffer_start\"}"))command=0;
   else if(exact_payload(in,"{\"diagnostic\":\"buffer_status\"}"))command=1;
   else if(exact_payload(in,"{\"diagnostic\":\"buffer_next\"}"))command=2;
   if(command!=255){
    if((command!=0||!s->universal||(s->state==HIL_SAFE&&!s->led_active))&&s->buffer(command,out))return true;
    out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;
   }
  }
  if(s->scope&&exact_payload(in,"{\"diagnostic\":\"scope_next\"}")){
   if(s->scope(1,out))return true;
   out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;
  }
  const char *caps="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.3.0-diagnostic\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false}";
  if(s->gpio_read){
   const char *query="{\"diagnostic\":\"gpio_input\"}";
   const char *base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.4.0-gpio-input\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\"";
   if(s->led_pulse){
    base=s->led_active?
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.5.0-led-pulse\",\"qualified\":false,\"channels\":[],\"physical_outputs\":true,\"diagnostic_gpio\":\"PC13\",\"diagnostic_led\":\"PA5\",\"lab_outputs_enabled\":false":
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.5.0-led-pulse\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_led\":\"PA5\",\"lab_outputs_enabled\":false";
   }
   if(s->pwm){
    base=s->led_active?
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.6.0-pwm\",\"qualified\":false,\"channels\":[],\"physical_outputs\":true,\"diagnostic_gpio\":\"PC13\",\"diagnostic_pwm\":\"TIM2_CH1_PA5\",\"lab_outputs_enabled\":false":
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.6.0-pwm\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_pwm\":\"TIM2_CH1_PA5\",\"lab_outputs_enabled\":false";
   }
   if(s->adc){
    base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.7.0-adc\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_adc\":\"ADC1_IN0_VREFINT\",\"lab_outputs_enabled\":false";
   }
   if(s->dac){
    base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.8.0-dac\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_dac\":\"DAC1_CH1_ADC2_IN17\",\"lab_outputs_enabled\":false";
   }
   if(s->d1){
    base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.9.0-d1-input\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"lab_outputs_enabled\":false";
   }
   if(s->g1_pulse){
    base=s->led_active?
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.13.0-g1-loopback\",\"qualified\":false,\"channels\":[],\"physical_outputs\":true,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"diagnostic_g1\":\"PC6_PC7\",\"lab_outputs_enabled\":false":
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.13.0-g1-loopback\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"diagnostic_g1\":\"PC6_PC7\",\"lab_outputs_enabled\":false";
   }
   if(s->tp02){
    base=s->led_active?
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.14.0-tp02-pulse\",\"qualified\":false,\"channels\":[],\"physical_outputs\":true,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"diagnostic_tp02\":\"PC6_PC7\",\"lab_outputs_enabled\":false":
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.14.0-tp02-pulse\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"diagnostic_tp02\":\"PC6_PC7\",\"lab_outputs_enabled\":false";
   }
   if(s->buffer){
    base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.16.0-buffered\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"diagnostic_buffer\":\"D1_B1_1KHZ\",\"lab_outputs_enabled\":false";
   }
   if(s->pwm_capture){
    base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.18.0-pwm-capture\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_pwm_capture\":\"PA5_TIM2_PA8_TIM1\",\"lab_outputs_enabled\":false";
   }
   if(s->scope){
    base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.20.0-analog-scope\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_scope\":\"PA4_DAC1_PA0_ADC1_1KHZ\",\"lab_outputs_enabled\":false";
   }
   if(s->scope_dc){
    base=s->led_active?
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.21.0-analog-dc\",\"qualified\":false,\"channels\":[],\"physical_outputs\":true,\"diagnostic_gpio\":\"PC13\",\"diagnostic_scope\":\"PA4_DAC1_PA0_ADC1_1KHZ\",\"diagnostic_dc\":true,\"lab_outputs_enabled\":false":
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.21.0-analog-dc\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_scope\":\"PA4_DAC1_PA0_ADC1_1KHZ\",\"diagnostic_dc\":true,\"lab_outputs_enabled\":false";
   }
   if(s->universal){
    base=s->led_active?
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"" UNIVERSAL_VERSION "\",\"qualified\":false,\"channels\":[],\"physical_outputs\":true,\"lab_outputs_enabled\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"diagnostic_led\":\"PA5\",\"diagnostic_pwm\":\"TIM2_CH1_PA5\",\"diagnostic_pwm_capture\":\"PA5_TIM2_PA8_TIM1\",\"diagnostic_buffer\":\"D1_B1_1KHZ\",\"diagnostic_scope\":\"PA4_DAC1_PA0_ADC1_1KHZ\",\"diagnostic_dc\":true,\"diagnostic_tp02\":\"PC6_PC7\"":
     "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"" UNIVERSAL_VERSION "\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"lab_outputs_enabled\":false,\"diagnostic_gpio\":\"PC13\",\"diagnostic_d1\":\"PC7\",\"diagnostic_led\":\"PA5\",\"diagnostic_pwm\":\"TIM2_CH1_PA5\",\"diagnostic_pwm_capture\":\"PA5_TIM2_PA8_TIM1\",\"diagnostic_buffer\":\"D1_B1_1KHZ\",\"diagnostic_scope\":\"PA4_DAC1_PA0_ADC1_1KHZ\",\"diagnostic_dc\":true,\"diagnostic_tp02\":\"PC6_PC7\"";
   }
   size_t n=strlen(base);memcpy(out->data,base,n);
#ifdef HIL_STATUS_DIAGNOSTIC
   if(s->universal){
    const char *state=s->state==HIL_SAFE?",\"safe_state\":\"SAFE\"":s->state==HIL_FAULT?",\"safe_state\":\"FAULT\"":",\"safe_state\":\"BOOT\"";
    const char *busy=s->buffer_busy&&s->buffer_busy()?",\"buffer_busy\":true":",\"buffer_busy\":false";
    size_t k=strlen(state);memcpy(out->data+n,state,k);n+=k;
    k=strlen(busy);memcpy(out->data+n,busy,k);n+=k;
   }
#endif

   if(s->g1_pulse){
    const char *field=s->g1_idle&&s->g1_idle()?",\"g1_idle\":true":",\"g1_idle\":false";
    size_t k=strlen(field);memcpy(out->data+n,field,k);n+=k;
   }

   bool requested=exact_payload(in,query);
   if(requested){
    const char *field=",\"gpio_raw\":";
    size_t k=strlen(field);memcpy(out->data+n,field,k);n+=k;
    out->data[n++]=s->gpio_read()?'1':'0';
   }
   if(s->adc&&exact_payload(in,"{\"diagnostic\":\"adc_vrefint\"}")){
    uint16_t raw=0,cal=0;
    if(s->adc(&raw,&cal)&&raw>0&&raw<=4095&&cal>0&&cal<=4095){
     const char *a=",\"adc_raw\":";size_t k=strlen(a);memcpy(out->data+n,a,k);n+=k;n+=append_uint(out->data+n,raw);
     const char *b=",\"vrefint_cal\":";k=strlen(b);memcpy(out->data+n,b,k);n+=k;n+=append_uint(out->data+n,cal);
    }else{
     const char *e=",\"adc_error\":\"ADC_NOT_READY\"";size_t k=strlen(e);memcpy(out->data+n,e,k);n+=k;
    }
   }
   if(s->d1&&exact_payload(in,"{\"diagnostic\":\"d1_input\"}")){
    uint8_t bits=s->d1();
    const char *a=",\"d1_raw\":";size_t k=strlen(a);memcpy(out->data+n,a,k);n+=k;out->data[n++]=(bits&1u)?'1':'0';
    const char *b=",\"b1_raw\":";k=strlen(b);memcpy(out->data+n,b,k);n+=k;out->data[n++]=(bits&2u)?'1':'0';
   }
   out->data[n++]='}';out->type=HIL_CAPS;out->len=(uint16_t)n;return true;
  }
  out->type=HIL_CAPS;out->len=(uint16_t)strlen(caps);memcpy(out->data,caps,out->len);return true;
 }
 if(in->type==HIL_HEARTBEAT){s->last_seen_us=now;return false;}
 if(in->type==HIL_STOP){
  isolate(s);
  /* Fault cannot be cleared from an unauthenticated command. */
  if(s->state!=HIL_FAULT)s->state=HIL_SAFE;
  s->have_session=false;out->type=HIL_ACK;
  answer_payload(out,in->seq,",\"code\":\"OK\"}");return true;
 }
 /* TIM2 ownership: no SET may interrupt a live buffered capture. */
 if(s->universal&&in->type==HIL_SET&&s->buffer_busy&&s->buffer_busy()){
  out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BUSY_BUFFER\"}");return true;
 }
 /* Local DC diagnosis only. DAC pulse uses existing nonblocking timeout. */
 if(in->type==HIL_SET&&s->scope_dc&&
    (exact_payload(in,"{\"diagnostic\":\"scope_adc_dc\",\"isolated\":true}")||
     exact_payload(in,"{\"diagnostic\":\"scope_dac_dc\",\"isolated\":true}"))){
  if(s->state!=HIL_SAFE||s->led_active){out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;}
  bool dac=exact_payload(in,"{\"diagnostic\":\"scope_dac_dc\",\"isolated\":true}");
  if(dac){s->led_start_us=now;s->active_duration_us=8000000u;s->led_active=true;}
  bool ok=s->scope(dac?3:2,out);
  if(!ok){hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"SCOPE_FAILED\"}");return true;}
  if(dac){out->type=HIL_ACK;answer_payload(out,in->seq,",\"code\":\"OK\",\"dac_code\":2048,\"duration_ms\":8000}");}
  else isolate(s);
  return true;
 }
 /* One bounded local DAC-ADC capture; driver releases DAC before reply. */
 if(in->type==HIL_SET&&s->scope&&exact_payload(in,"{\"diagnostic\":\"scope_loopback\",\"isolated\":true}")){
  if(s->state!=HIL_SAFE||s->led_active){out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;}
  bool ok=s->scope(0,out);isolate(s);
  if(ok)return true;
  hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"SCOPE_FAILED\"}");return true;
 }
 /* Whitelisted, fixed-duration onboard LED pulse. No general lab SET. */
 if(in->type==HIL_SET&&s->led_pulse&&exact_payload(in,"{\"diagnostic\":\"led_pulse\",\"isolated\":true}")){
  if(s->state!=HIL_SAFE||s->led_active){
   out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;
  }
  s->led_start_us=now;s->active_duration_us=500000u;s->led_active=true;
  if(!s->led_pulse()){hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"HW_FAULT\"}");return true;}
  out->type=HIL_ACK;answer_payload(out,in->seq,",\"code\":\"OK\",\"led_raw\":1,\"duration_ms\":500}");return true;
 }
 if(in->type==HIL_SET&&s->pwm){
  uint8_t duty=0;const char *suffix=0;
  if(exact_payload(in,"{\"diagnostic\":\"pwm_led\",\"duty_pct\":25,\"isolated\":true}")){
   duty=25;suffix=",\"code\":\"OK\",\"duty_pct\":25,\"frequency_hz_nominal\":1000,\"duration_ms\":1200,\"registers_ok\":true}";
  }else if(exact_payload(in,"{\"diagnostic\":\"pwm_led\",\"duty_pct\":50,\"isolated\":true}")){
   duty=50;suffix=",\"code\":\"OK\",\"duty_pct\":50,\"frequency_hz_nominal\":1000,\"duration_ms\":1200,\"registers_ok\":true}";
  }else if(exact_payload(in,"{\"diagnostic\":\"pwm_led\",\"duty_pct\":75,\"isolated\":true}")){
   duty=75;suffix=",\"code\":\"OK\",\"duty_pct\":75,\"frequency_hz_nominal\":1000,\"duration_ms\":1200,\"registers_ok\":true}";
  }
  if(duty){
   if(s->state!=HIL_SAFE||s->led_active){out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;}
   s->led_start_us=now;s->active_duration_us=1200000u;s->led_active=true;
   if(!s->pwm(duty)){hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"HW_FAULT\"}");return true;}
   out->type=HIL_ACK;answer_payload(out,in->seq,suffix);return true;
  }
 }
 /* Fixed local PWM loopback only. The callback releases output before ACK/NACK. */
 if(in->type==HIL_SET&&s->pwm_capture){
  uint8_t duty=0;
  if(exact_payload(in,"{\"diagnostic\":\"pwm_capture\",\"duty_pct\":25,\"isolated\":true}"))duty=25;
  else if(exact_payload(in,"{\"diagnostic\":\"pwm_capture\",\"duty_pct\":50,\"isolated\":true}"))duty=50;
  else if(exact_payload(in,"{\"diagnostic\":\"pwm_capture\",\"duty_pct\":75,\"isolated\":true}"))duty=75;
  if(duty){
   if(s->state!=HIL_SAFE||s->led_active){out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;}
   uint16_t period=0,high=0;
   bool ok=s->pwm_capture(duty,&period,&high);
   isolate(s);
   if(!ok||!period||!high||high>=period){
    hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"CAPTURE_FAILED\"}");return true;
   }
   out->type=HIL_ACK;answer_payload(out,in->seq,",\"code\":\"OK\",\"duty_pct\":");
   size_t n=out->len;n+=append_uint(out->data+n,duty);
   const char *a=",\"period_ticks\":";size_t k=strlen(a);memcpy(out->data+n,a,k);n+=k;n+=append_uint(out->data+n,period);
   const char *b=",\"high_ticks\":";k=strlen(b);memcpy(out->data+n,b,k);n+=k;n+=append_uint(out->data+n,high);
   const char *c=",\"output_released\":true}";k=strlen(c);memcpy(out->data+n,c,k);n+=k;out->len=(uint16_t)n;return true;
  }
 }
 if(in->type==HIL_SET&&s->dac){
  uint16_t code=0,raw=0;
  if(exact_payload(in,"{\"diagnostic\":\"dac_loopback\",\"dac_code\":1024,\"isolated\":true}"))code=1024;
  else if(exact_payload(in,"{\"diagnostic\":\"dac_loopback\",\"dac_code\":2048,\"isolated\":true}"))code=2048;
  else if(exact_payload(in,"{\"diagnostic\":\"dac_loopback\",\"dac_code\":3072,\"isolated\":true}"))code=3072;
  if(code){
   if(s->state!=HIL_SAFE||s->led_active){out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;}
   if(!s->dac(code,&raw)||raw>4095){hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"HW_FAULT\"}");return true;}
   /* Callback guarantees DAC stopped before ACK, not an external voltage measurement. */
   out->type=HIL_ACK;answer_payload(out,in->seq,",\"code\":\"OK\",\"dac_code\":");
   size_t n=out->len;n+=append_uint(out->data+n,code);
   const char *a=",\"adc_raw\":";size_t k=strlen(a);memcpy(out->data+n,a,k);n+=k;n+=append_uint(out->data+n,raw);
   const char *b=",\"dac_disabled\":true}";k=strlen(b);memcpy(out->data+n,b,k);n+=k;out->len=(uint16_t)n;return true;
  }
 }
 /* Fixed isolated G1 loopback pulse; no general laboratory output. */
 if(in->type==HIL_SET&&s->g1_pulse&&!s->tp02&&exact_payload(in,"{\"diagnostic\":\"g1_loopback\",\"isolated\":true}")){
  if(s->state!=HIL_SAFE||s->led_active||!s->g1_idle||!s->g1_idle()){
   isolate(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;
  }
  s->led_start_us=now;s->active_duration_us=1200000u;s->led_active=true;
  if(!s->g1_pulse()){hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"HW_FAULT\"}");return true;}
  out->type=HIL_ACK;answer_payload(out,in->seq,",\"code\":\"OK\",\"g1_raw\":1,\"d1_raw\":1,\"duration_ms\":1200}");return true;
 }
 if(in->type==HIL_SET&&s->g1_pulse&&s->tp02&&exact_payload(in,"{\"diagnostic\":\"tp02_pulse\",\"protected_verified\":true}")){
  if(s->state!=HIL_SAFE||s->led_active||!s->g1_idle||!s->g1_idle()){
   isolate(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"BAD_STATE\"}");return true;
  }
  s->led_start_us=now;s->active_duration_us=1200000u;s->led_active=true;
  if(!s->g1_pulse()){hil_fault(s);out->type=HIL_NACK;answer_payload(out,in->seq,",\"code\":\"HW_FAULT\"}");return true;}
  out->type=HIL_ACK;answer_payload(out,in->seq,",\"code\":\"OK\",\"g1_raw\":1,\"duration_ms\":1200}");return true;
 }
 /* All lab physically active operations remain forbidden in L1. */
 isolate(s);out->type=HIL_NACK;
 answer_payload(out,in->seq,",\"code\":\"NOT_QUALIFIED\",\"detail\":\"Diagnostic only\"}");return true;
}
bool hil_feed(hil_safe_t *s,uint8_t byte,uint64_t now,hil_frame_t *out){
 if(byte==0){
  bool ok=false;
  if(!s->drop&&s->rx_len){
   hil_frame_t in;
   if(hil_decode(s->rx,s->rx_len,&in))ok=hil_dispatch(s,&in,now,out);
   else ++s->errors;
  }
  s->drop=false;s->rx_len=0;return ok;
 }
 if(!s->drop){
  if(s->rx_len==sizeof(s->rx)){s->rx_len=0;s->drop=true;++s->errors;}
  else s->rx[s->rx_len++]=byte;
 }
 return false;
}
