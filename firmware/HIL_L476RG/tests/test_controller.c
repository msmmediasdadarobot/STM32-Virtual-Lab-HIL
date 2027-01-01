#include "hil_controller.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
typedef struct { unsigned stops,configs,drives;uint8_t p,ch;uint32_t v;bool ok; } mock_t;
static bool qualify(void *p){return ((mock_t*)p)->ok;}
static bool config(void *p,uint8_t n){mock_t *m=p;m->configs++;m->p=n;return m->ok;}
static bool drive(void *p,uint8_t c,uint32_t v){mock_t *m=p;m->drives++;m->ch=c;m->v=v;return m->ok;}
static void stop(void *p){((mock_t*)p)->stops++;}
static hil_frame_t cmd(uint8_t kind,uint32_t seq,const char *data){
 hil_frame_t f={.type=kind,.seq=seq,.flags=1};f.len=(uint16_t)strlen(data);memcpy(f.data,data,f.len);return f;
}
static hil_frame_t send(hc_t *s,uint8_t kind,uint32_t seq,const char *data,uint64_t time,uint8_t expect){
 hil_frame_t in=cmd(kind,seq,data),out;
 assert(hc_dispatch(s,&in,time,&out));assert(out.type==expect);return out;
}
int main(void){
 mock_t m={.ok=true};hc_t s;hc_io_t io={&m,qualify,config,drive,stop,true};
 hc_init(&s,io);assert(s.state==HC_SAFE&&m.stops==1);
 send(&s,HIL_CONFIG,1,"{\"profile\":\"TP06\"}",0,HIL_NACK);
 send(&s,HIL_HELLO,2,"{}",0,HIL_CAPS);
 send(&s,HIL_CONFIG,3,"{\"profile\":\"TP06\"}",1,HIL_ACK);assert(m.configs==1);
 send(&s,HIL_CONFIG,3,"{\"profile\":\"TP06\"}",2,HIL_ACK);assert(m.configs==1);
 send(&s,HIL_CONFIG,3,"{\"profile\":\"TP08\"}",3,HIL_NACK);assert(m.configs==1);
 send(&s,HIL_START,4,"",4,HIL_NACK);
 send(&s,HIL_ARM,5,"{}",5,HIL_NACK);
 send(&s,HIL_ARM,6,"{\"confirmed\":true}",6,HIL_ACK);assert(m.drives==0);
 send(&s,HIL_START,7,"",7,HIL_ACK);assert(m.drives==1&&m.ch==HIL_CH_S1&&m.v==1500);
 send(&s,HIL_SET,8,"{\"value\":3300}",8,HIL_NACK);assert(m.drives==1);
 send(&s,HIL_SET,9,"{\"value\":2500}",9,HIL_ACK);assert(m.drives==2&&m.v==2500);
 send(&s,HIL_SET,9,"{\"value\":2500}",10,HIL_ACK);assert(m.drives==2);
 send(&s,HIL_SET,8,"{\"value\":1000}",11,HIL_NACK);assert(m.drives==2);
 hil_frame_t out;uint16_t codes[]={0,1,4095};
 assert(hc_edge(&s,HIL_CH_P1,1,20,&out)&&out.type==HIL_EDGES&&out.data[0]==3);
 assert(!hc_edge(&s,HIL_CH_D1,1,20,&out));
 assert(hc_samples(&s,HIL_CH_S1,100000,codes,3,20,&out)&&out.type==HIL_SAMPLES&&out.len==14);
 codes[0]=4096;assert(!hc_samples(&s,HIL_CH_S1,100000,codes,3,20,&out));
 send(&s,HIL_HEARTBEAT,10,"",250000,HIL_ACK);hc_tick(&s,1249999);assert(s.state==HC_RUNNING);
 hc_tick(&s,1250000);assert(s.state==HC_FAULT);
 send(&s,HIL_STOP,1,"",1250001,HIL_ACK);assert(s.state==HC_FAULT);
 hc_init(&s,io);send(&s,HIL_HELLO,1,"{}",0,HIL_CAPS);
 send(&s,HIL_CONFIG,2,"{\"profile\":\"TP02\"}",1,HIL_ACK);
 send(&s,HIL_ARM,3,"{\"confirmed\":true}",2,HIL_ACK);
 send(&s,HIL_START,4,"",3,HIL_ACK);m.ok=false;hc_tick(&s,4);assert(s.state==HC_FAULT);
 m.ok=true;io.fixture=false;hc_init(&s,io);send(&s,HIL_HELLO,1,"{}",0,HIL_CAPS);
 send(&s,HIL_CONFIG,2,"{\"profile\":\"TP02\"}",1,HIL_NACK);assert(s.state==HC_SAFE);
 puts("PASS: controller lifecycle, qualification, limits, duplicates, STOP, watchdog, acquisition codecs, fault");
}
