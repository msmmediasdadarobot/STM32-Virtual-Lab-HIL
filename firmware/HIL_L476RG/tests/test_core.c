#include "hil_protocol.h"
#include "hil_safe.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static void disable(void *p){(*(unsigned*)p)++;}
static bool led_ok(void){return true;}
static bool led_bad(void){return false;}
static unsigned scope_starts,dc_starts;
static bool buffer_running;
static unsigned buffer_starts;
static bool busy(void){return buffer_running;}
static void universal_disable(void *p){disable(p);buffer_running=false;}
static bool buffer_fake(uint8_t cmd,hil_frame_t *f){
 if(cmd==0){if(buffer_running)return false;buffer_running=true;buffer_starts++;}
 f->type=HIL_STATUS;return true;
}
static bool scope_dc_ok(uint8_t cmd,hil_frame_t *f){if(cmd==2||cmd==3){dc_starts++;f->type=HIL_STATUS;return true;}return false;}
static bool scope_ok(uint8_t cmd,hil_frame_t *f){if(cmd==0){scope_starts++;f->type=HIL_STATUS;return true;}if(cmd==1){f->type=HIL_SAMPLES;return true;}return false;}
static unsigned captures;
static bool capture_ok(uint8_t duty,uint16_t *period,uint16_t *high){captures++;*period=1000;*high=duty*10;return true;}
static bool capture_bad(uint8_t duty,uint16_t *period,uint16_t *high){(void)duty;*period=1000;*high=1000;return true;}
static bool pwm_ok(uint8_t duty){return duty==50;}
static bool adc_ok(uint16_t *raw,uint16_t *cal){*raw=1500;*cal=1650;return true;}
static bool adc_bad(uint16_t *raw,uint16_t *cal){(void)raw;(void)cal;return false;}
static bool gpio(void){return true;}
static bool dac_ok(uint16_t code,uint16_t *raw){*raw=code+2;return true;}
static bool dac_bad(uint16_t code,uint16_t *raw){(void)code;(void)raw;return false;}
static uint8_t d1_read(void){return 2;}
int main(void){
 assert(hil_crc16((const uint8_t*)"123456789",9)==0x29b1);
 uint8_t bytes[HIL_ENCODED_MAX+1];hil_frame_t f={0},g;
 f.type=HIL_HELLO;f.seq=9;f.time_us=123456789;f.flags=1;f.len=HIL_MAX_PAYLOAD;
 for(unsigned i=0;i<f.len;i++)f.data[i]=(uint8_t)i;
 size_t n=hil_encode(&f,bytes,sizeof bytes);assert(n&&bytes[n-1]==0);
 assert(hil_decode(bytes,n-1,&g));assert(g.seq==f.seq&&g.time_us==f.time_us&&g.len==f.len);
 assert(!memcmp(f.data,g.data,f.len));bytes[3]^=1;assert(!hil_decode(bytes,n-1,&g));
 hil_safe_t s;unsigned disabled=0;hil_init(&s,disable,&disabled);assert(s.state==HIL_SAFE&&disabled==1);
 f.len=0;assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_CAPS);
 f.type=HIL_ARM;assert(hil_dispatch(&s,&f,100,&g)&&g.type==HIL_NACK&&disabled==2);
 f.type=HIL_STOP;assert(hil_dispatch(&s,&f,200,&g)&&g.type==HIL_ACK&&disabled==3);
 s.have_session=true;s.last_seen_us=200;hil_tick(&s,1000200);
 assert(s.state==HIL_FAULT&&disabled==4);assert(hil_dispatch(&s,&f,1000300,&g)&&s.state==HIL_FAULT);
 f.type=HIL_HELLO;n=hil_encode(&f,bytes,sizeof bytes);
 for(size_t i=0;i<n-1;i++)assert(!hil_feed(&s,bytes[i],0,&g));
 assert(hil_feed(&s,bytes[n-1],0,&g)&&g.type==HIL_CAPS);
 hil_init(&s,disable,&disabled);hil_set_led_driver(&s,led_ok);
 f.type=HIL_SET;const char *pulse="{\"diagnostic\":\"led_pulse\",\"isolated\":true}";
 f.len=(uint16_t)strlen(pulse);memcpy(f.data,pulse,f.len);
 assert(hil_dispatch(&s,&f,10,&g)&&g.type==HIL_ACK&&s.led_active);
 assert(hil_dispatch(&s,&f,11,&g)&&g.type==HIL_NACK&&s.led_active);
 hil_tick(&s,500009);assert(s.led_active);hil_tick(&s,500010);assert(!s.led_active);
 assert(hil_dispatch(&s,&f,600000,&g)&&g.type==HIL_ACK&&s.led_active);
 f.type=HIL_STOP;assert(hil_dispatch(&s,&f,600001,&g)&&!s.led_active);
 f.type=HIL_SET;hil_set_led_driver(&s,led_bad);
 assert(hil_dispatch(&s,&f,700000,&g)&&g.type==HIL_NACK&&s.state==HIL_FAULT&&!s.led_active);
 hil_init(&s,disable,&disabled);hil_set_pwm_driver(&s,pwm_ok);
 const char *pw="{\"diagnostic\":\"pwm_led\",\"duty_pct\":50,\"isolated\":true}";
 f.len=(uint16_t)strlen(pw);memcpy(f.data,pw,f.len);f.type=HIL_SET;
 assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_ACK&&s.led_active);
 hil_tick(&s,1199999);assert(s.led_active);hil_tick(&s,1200000);assert(!s.led_active);
 f.data[0]='x';assert(hil_dispatch(&s,&f,1200001,&g)&&g.type==HIL_NACK&&!s.led_active);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_adc_reader(&s,adc_ok);
 const char *ad="{\"diagnostic\":\"adc_vrefint\"}";
 f.len=(uint16_t)strlen(ad);memcpy(f.data,ad,f.len);f.type=HIL_HELLO;
 assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"adc_raw\":1500")&&strstr((char*)g.data,"\"vrefint_cal\":1650"));
 hil_set_adc_reader(&s,adc_bad);assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"ADC_NOT_READY"));
 f.type=HIL_ARM;assert(hil_dispatch(&s,&f,2,&g)&&g.type==HIL_NACK);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_dac_driver(&s,dac_ok);
 const char *da="{\"diagnostic\":\"dac_loopback\",\"dac_code\":1024,\"isolated\":true}";
 f.len=(uint16_t)strlen(da);memcpy(f.data,da,f.len);f.type=HIL_SET;
 assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_ACK&&!s.led_active);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"adc_raw\":1026")&&strstr((char*)g.data,"\"dac_disabled\":true"));
 f.data[0]='x';assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_NACK);
 memcpy(f.data,da,f.len);hil_set_dac_driver(&s,dac_bad);
 assert(hil_dispatch(&s,&f,2,&g)&&g.type==HIL_NACK&&s.state==HIL_FAULT);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_d1_reader(&s,d1_read);
 const char *di="{\"diagnostic\":\"d1_input\"}";
 f.len=(uint16_t)strlen(di);memcpy(f.data,di,f.len);f.type=HIL_HELLO;
 assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"d1_raw\":0")&&strstr((char*)g.data,"\"b1_raw\":1"));
 f.type=HIL_SET;assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_NACK);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_d1_reader(&s,d1_read);hil_set_g1_driver(&s,led_ok,led_ok);
 const char *g1="{\"diagnostic\":\"g1_loopback\",\"isolated\":true}";
 f.len=(uint16_t)strlen(g1);memcpy(f.data,g1,f.len);f.type=HIL_SET;
 assert(hil_dispatch(&s,&f,10,&g)&&g.type==HIL_ACK&&s.led_active);
 hil_tick(&s,1200009);assert(s.led_active);hil_tick(&s,1200010);assert(!s.led_active);
 assert(hil_dispatch(&s,&f,1300000,&g)&&g.type==HIL_ACK&&s.led_active);
 f.type=HIL_STOP;assert(hil_dispatch(&s,&f,1300001,&g)&&g.type==HIL_ACK&&!s.led_active);
 f.type=HIL_SET;hil_set_g1_driver(&s,led_ok,led_bad);
 assert(hil_dispatch(&s,&f,1400000,&g)&&g.type==HIL_NACK&&!s.led_active);
 hil_set_g1_driver(&s,led_bad,led_ok);
 assert(hil_dispatch(&s,&f,1500000,&g)&&g.type==HIL_NACK&&s.state==HIL_FAULT&&!s.led_active);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_d1_reader(&s,d1_read);hil_set_tp02_driver(&s,led_ok,led_ok);
 f.type=HIL_SET;f.len=(uint16_t)strlen(g1);memcpy(f.data,g1,f.len);
 assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_NACK&&!s.led_active);
 const char *tp="{\"diagnostic\":\"tp02_pulse\",\"protected_verified\":true}";
 f.len=(uint16_t)strlen(tp);memcpy(f.data,tp,f.len);
 assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_ACK&&s.led_active);
 hil_tick(&s,1200001);assert(!s.led_active);
 assert(hil_dispatch(&s,&f,1300000,&g)&&g.type==HIL_ACK);
 f.type=HIL_STOP;assert(hil_dispatch(&s,&f,1300001,&g)&&!s.led_active);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_pwm_capture_driver(&s,capture_ok);
 f.type=HIL_HELLO;f.len=0;assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"0.18.0-pwm-capture"));
 const char *pc="{\"diagnostic\":\"pwm_capture\",\"duty_pct\":25,\"isolated\":true}";
 f.type=HIL_SET;f.len=(uint16_t)strlen(pc);memcpy(f.data,pc,f.len);
 assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_ACK&&!s.led_active&&captures==1);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"period_ticks\":1000")&&strstr((char*)g.data,"\"high_ticks\":250")&&strstr((char*)g.data,"\"output_released\":true"));
 f.data[0]='x';assert(hil_dispatch(&s,&f,2,&g)&&g.type==HIL_NACK&&captures==1);
 memcpy(f.data,pc,f.len);hil_set_pwm_capture_driver(&s,capture_bad);
 assert(hil_dispatch(&s,&f,3,&g)&&g.type==HIL_NACK&&s.state==HIL_FAULT);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_scope_driver(&s,scope_ok);
 f.type=HIL_HELLO;f.len=0;assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"0.20.0-analog-scope"));
 const char *sc="{\"diagnostic\":\"scope_loopback\",\"isolated\":true}";
 f.type=HIL_SET;f.len=(uint16_t)strlen(sc);memcpy(f.data,sc,f.len);
 assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_STATUS&&scope_starts==1);
 f.data[0]='x';assert(hil_dispatch(&s,&f,2,&g)&&g.type==HIL_NACK&&scope_starts==1);
 f.type=HIL_ARM;assert(hil_dispatch(&s,&f,3,&g)&&g.type==HIL_NACK&&scope_starts==1);
 hil_init(&s,disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_scope_dc_driver(&s,scope_dc_ok);
 const char *adc_dc="{\"diagnostic\":\"scope_adc_dc\",\"isolated\":true}";
 const char *dac_dc="{\"diagnostic\":\"scope_dac_dc\",\"isolated\":true}";
 f.type=HIL_SET;f.len=(uint16_t)strlen(adc_dc);memcpy(f.data,adc_dc,f.len);
 assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_STATUS&&!s.led_active&&dc_starts==1);
 f.len=(uint16_t)strlen(dac_dc);memcpy(f.data,dac_dc,f.len);
 assert(hil_dispatch(&s,&f,100,&g)&&g.type==HIL_ACK&&s.led_active&&dc_starts==2);
 assert(hil_dispatch(&s,&f,200,&g)&&g.type==HIL_NACK&&dc_starts==2);
 hil_tick(&s,8000099u);assert(s.led_active);
 hil_tick(&s,8000100u);assert(!s.led_active);
 assert(hil_dispatch(&s,&f,9000000u,&g)&&g.type==HIL_ACK&&s.led_active);
 f.type=HIL_STOP;f.len=0;assert(hil_dispatch(&s,&f,9001000u,&g)&&g.type==HIL_ACK&&!s.led_active);
 /* Universal build arbitration: same identity whichever instrument is used. */
 hil_init(&s,universal_disable,&disabled);hil_set_gpio_reader(&s,gpio);hil_set_d1_reader(&s,d1_read);
 hil_set_led_driver(&s,led_ok);hil_set_pwm_driver(&s,pwm_ok);hil_set_pwm_capture_driver(&s,capture_ok);
 hil_set_scope_dc_driver(&s,scope_dc_ok);hil_set_tp02_driver(&s,led_ok,led_ok);
 assert(!hil_set_universal(&s,busy));hil_set_buffer_driver(&s,buffer_fake);assert(hil_set_universal(&s,busy));
 f.type=HIL_HELLO;f.len=0;assert(hil_dispatch(&s,&f,0,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;
#ifdef HIL_STATUS_DIAGNOSTIC
 assert(strstr((char*)g.data,"0.31.0-universal-status")&&strstr((char*)g.data,"\"safe_state\":\"SAFE\"")&&strstr((char*)g.data,"\"buffer_busy\":false"));
#else
 assert(strstr((char*)g.data,"0.22.0-universal-diag"));
#endif
 assert(strstr((char*)g.data,"\"physical_outputs\":false")&&strstr((char*)g.data,"diagnostic_scope")&&strstr((char*)g.data,"diagnostic_buffer"));
 const char *bs="{\"diagnostic\":\"buffer_start\"}";
 f.len=(uint16_t)strlen(bs);memcpy(f.data,bs,f.len);
 assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_STATUS&&buffer_running&&buffer_starts==1);
 #ifdef HIL_STATUS_DIAGNOSTIC
 f.type=HIL_HELLO;f.len=0;assert(hil_dispatch(&s,&f,1,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"buffer_busy\":true")&&buffer_running);
#endif
 f.type=HIL_SET;f.len=(uint16_t)strlen(dac_dc);memcpy(f.data,dac_dc,f.len);
 unsigned prev_dc=dc_starts;
 assert(hil_dispatch(&s,&f,2,&g)&&g.type==HIL_NACK&&buffer_running&&dc_starts==prev_dc);
 f.len=(uint16_t)strlen(pc);memcpy(f.data,pc,f.len);
 unsigned prev_pwm=captures;
 assert(hil_dispatch(&s,&f,3,&g)&&g.type==HIL_NACK&&buffer_running&&captures==prev_pwm);
 f.type=HIL_STOP;f.len=0;assert(hil_dispatch(&s,&f,4,&g)&&g.type==HIL_ACK&&!buffer_running);
 f.type=HIL_SET;f.len=(uint16_t)strlen(dac_dc);memcpy(f.data,dac_dc,f.len);
 assert(hil_dispatch(&s,&f,5,&g)&&g.type==HIL_ACK&&s.led_active);
 f.type=HIL_HELLO;f.len=(uint16_t)strlen(bs);memcpy(f.data,bs,f.len);
 assert(hil_dispatch(&s,&f,6,&g)&&g.type==HIL_NACK&&!buffer_running&&buffer_starts==1&&s.led_active);
 f.len=0;assert(hil_dispatch(&s,&f,7,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"physical_outputs\":true"));
 f.type=HIL_STOP;assert(hil_dispatch(&s,&f,8,&g)&&g.type==HIL_ACK&&!s.led_active);
 f.type=HIL_SET;f.len=(uint16_t)strlen(pc);memcpy(f.data,pc,f.len);
 assert(hil_dispatch(&s,&f,9,&g)&&g.type==HIL_ACK&&captures==prev_pwm+1&&!s.led_active);
 f.type=HIL_HELLO;f.len=(uint16_t)strlen(bs);memcpy(f.data,bs,f.len);
 assert(hil_dispatch(&s,&f,10,&g)&&g.type==HIL_STATUS&&buffer_running&&buffer_starts==2);
 f.type=HIL_STOP;f.len=0;assert(hil_dispatch(&s,&f,11,&g)&&g.type==HIL_ACK&&!buffer_running);
 hil_fault(&s);
 f.type=HIL_HELLO;f.len=(uint16_t)strlen(bs);memcpy(f.data,bs,f.len);
 assert(hil_dispatch(&s,&f,12,&g)&&g.type==HIL_NACK&&!buffer_running);
 f.type=HIL_ARM;f.len=0;assert(hil_dispatch(&s,&f,13,&g)&&g.type==HIL_NACK);
#ifdef HIL_STATUS_DIAGNOSTIC
 f.type=HIL_HELLO;f.len=0;assert(hil_dispatch(&s,&f,14,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"safe_state\":\"FAULT\"")&&strstr((char*)g.data,"\"physical_outputs\":false"));
 f.type=HIL_STOP;assert(hil_dispatch(&s,&f,15,&g)&&g.type==HIL_ACK&&s.state==HIL_FAULT);
 f.type=HIL_HELLO;assert(hil_dispatch(&s,&f,16,&g)&&g.type==HIL_CAPS);
 g.data[g.len]=0;assert(strstr((char*)g.data,"\"safe_state\":\"FAULT\""));
#endif
 puts("PASS: CRC, COBS, maximum payload, SAFE/NACK, STOP, fault, stream");return 0;
}
