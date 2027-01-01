#include "hil_controller.h"
#include <stdio.h>
#include <string.h>

static void isolate(hc_t *s){if(s->io.isolate)s->io.isolate(s->io.ctx);}
void hc_init(hc_t *s,hc_io_t io){memset(s,0,sizeof(*s));s->io=io;isolate(s);s->state=HC_SAFE;}
void hc_fault(hc_t *s){isolate(s);s->state=HC_FAULT;}
static bool allowed(hc_t *s){return s->io.fixture && s->io.qualify && s->io.configure && s->io.drive && s->io.isolate && s->io.qualify(s->io.ctx);}
void hc_tick(hc_t *s,uint64_t now){
 if(s->state==HC_ARMED||s->state==HC_RUNNING){
  if(now<s->heartbeat_us||now-s->heartbeat_us>=1000000u||!allowed(s))hc_fault(s);
 }
}
static void frame(hc_t *s,hil_frame_t *out,uint8_t type,uint64_t now){
 memset(out,0,sizeof(*out));out->type=type;out->seq=++s->tx_seq;out->flags=2;out->time_us=now;
}
static bool answer(hc_t *s,const hil_frame_t *in,hil_frame_t *out,uint64_t now,const char *code){
 frame(s,out,!strcmp(code,"OK")?HIL_ACK:HIL_NACK,now);
 int n=snprintf((char*)out->data,sizeof(out->data),"{\"seq\":%lu,\"code\":\"%s\"}",(unsigned long)in->seq,code);
 out->len=(uint16_t)n;return true;
}
static bool exact(const hil_frame_t *in,const char *p){return strlen(p)==in->len&&!memcmp(in->data,p,in->len);}
static uint8_t profile(const hil_frame_t *in){
 char buf[32];for(unsigned i=1;i<=8;i++){
  snprintf(buf,sizeof(buf),"{\"profile\":\"TP%02u\"}",i);
  if(exact(in,buf))return (uint8_t)i;
 }return 0;
}
static uint8_t output_channel(uint8_t p){
 if(p==2||p==3)return HIL_CH_G1;
 if(p==5)return HIL_CH_G3;
 if(p==6||p==7)return HIL_CH_S1;
 return 0;
}
static uint32_t initial_value(uint8_t p){return p==5?500u:(p==6||p==7?1500u:0u);}
static bool valid_value(uint8_t p,uint32_t v){
 if(p==2||p==3)return v<=1;
 if(p==5)return v>=100&&v<=1000;
 if(p==6||p==7)return v>=200&&v<=3000;
 return false;
}
/* Canonical, bounded JSON: no whitespace, leading zeros, unknown keys or suffixes. */
static bool parse_value(const hil_frame_t *in,uint32_t *value){
 const char *prefix="{\"value\":";size_t n=strlen(prefix);
 if(in->len<n+2||in->len>n+5||memcmp(in->data,prefix,n)||in->data[in->len-1]!='}')return false;
 if(in->data[n]=='0'&&in->len>n+2)return false;
 uint32_t v=0;
 for(size_t j=n;j+1u<in->len;j++){if(in->data[j]<'0'||in->data[j]>'9')return false;v=v*10+(in->data[j]-'0');}
 *value=v;return true;
}
static bool same(const hil_frame_t *a,const hil_frame_t *b){
 return a->type==b->type&&a->flags==b->flags&&a->seq==b->seq&&a->time_us==b->time_us&&a->len==b->len&&!memcmp(a->data,b->data,a->len);
}
bool hc_dispatch(hc_t *s,const hil_frame_t *in,uint64_t now,hil_frame_t *out){
 if(!s||!in||!out||in->len>HIL_MAX_PAYLOAD)return false;
 hc_tick(s,now);
 /* STOP never waits for a session or sequence, and cannot clear a fault. */
 if(in->type==HIL_STOP){isolate(s);if(s->state!=HC_FAULT)s->state=HC_SAFE;s->session=false;s->has_last=false;return answer(s,in,out,now,"OK");}
 if(in->type==HIL_HELLO){
  if(s->state==HC_ARMED||s->state==HC_RUNNING)return answer(s,in,out,now,"BAD_STATE");
  frame(s,out,HIL_CAPS,now);
  const char *caps=s->io.fixture?
   "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"transport\":\"host-fixture\",\"qualified\":false,\"physical_outputs\":false}":
   "{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"transport\":\"diagnostic\",\"qualified\":false,\"physical_outputs\":false}";
  out->len=(uint16_t)strlen(caps);memcpy(out->data,caps,out->len);
  s->session=true;s->has_last=false;s->last_seq=in->seq;return true;
 }
 if(!s->session)return answer(s,in,out,now,"BAD_STATE");
 if(s->state==HC_FAULT)return answer(s,in,out,now,"HW_FAULT");
 if(s->has_last&&in->seq==s->last_seq){
  if(!same(in,&s->last_request))return answer(s,in,out,now,"BAD_PARAM");
  *out=s->last_response;return true;
 }
 if(in->seq<=s->last_seq)return answer(s,in,out,now,"BAD_PARAM");
 const char *code="BAD_STATE";
 if(s->state==HC_FAULT)code="HW_FAULT";
 else if(in->type==HIL_HEARTBEAT){
  if((s->state==HC_ARMED||s->state==HC_RUNNING)&&in->len==0){s->heartbeat_us=now;code="OK";}
 }else if(in->type==HIL_CONFIG){
  uint8_t p=profile(in);
  if(!p)code="BAD_PARAM";
  else if(s->state==HC_SAFE||s->state==HC_CONFIGURED){
   isolate(s);
   if(!allowed(s))code="NOT_QUALIFIED";
   else if(!s->io.configure(s->io.ctx,p)){hc_fault(s);code="HW_FAULT";}
   else{s->profile=p;s->value=initial_value(p);s->state=HC_CONFIGURED;code="OK";}
  }
 }else if(in->type==HIL_ARM){
  if(!exact(in,"{\"confirmed\":true}"))code="BAD_PARAM";
  else if(s->state==HC_CONFIGURED){
   if(!allowed(s))code="NOT_QUALIFIED";
   else{s->state=HC_ARMED;s->heartbeat_us=now;code="OK";}
  }
 }else if(in->type==HIL_START){
  if(in->len)code="BAD_PARAM";
  else if(s->state==HC_ARMED){
   uint8_t ch=output_channel(s->profile);
   if(!allowed(s)||(ch&&!s->io.drive(s->io.ctx,ch,s->value))){hc_fault(s);code="HW_FAULT";}
   else{s->state=HC_RUNNING;code="OK";}
  }
 }else if(in->type==HIL_SET){
  uint32_t v;
  if(!parse_value(in,&v)||!valid_value(s->profile,v))code="BAD_PARAM";
  else if(s->state==HC_RUNNING){
   if(!allowed(s)||!s->io.drive(s->io.ctx,output_channel(s->profile),v)){hc_fault(s);code="HW_FAULT";}
   else{s->value=v;code="OK";}
  }
 }
 answer(s,in,out,now,code);
 s->last_seq=in->seq;s->has_last=true;s->last_request=*in;s->last_response=*out;return true;
}
bool hc_feed(hc_t *s,uint8_t b,uint64_t now,hil_frame_t *out){
 if(!b){bool result=false;if(s->rx_len&&!s->dropping){
  hil_frame_t in;if(hil_decode(s->rx,s->rx_len,&in))result=hc_dispatch(s,&in,now,out);else s->errors++;
 }s->rx_len=0;s->dropping=false;return result;}
 if(!s->dropping){if(s->rx_len==sizeof s->rx){s->rx_len=0;s->dropping=true;s->errors++;}else s->rx[s->rx_len++]=b;}
 return false;
}
static bool edge_allowed(uint8_t p,uint8_t ch){
 return ((p==1||p==2)&&ch==HIL_CH_D1)||((p==3||p==4||p==6)&&ch==HIL_CH_P1)||((p==2||p==3)&&ch==HIL_CH_G1)||(p==5&&ch==HIL_CH_G3);
}
bool hc_edge(hc_t *s,uint8_t ch,uint8_t level,uint64_t now,hil_frame_t *out){
 hc_tick(s,now);
 if(s->state!=HC_RUNNING||level>1||!edge_allowed(s->profile,ch))return false;
 frame(s,out,HIL_EDGES,now);out->len=2;out->data[0]=ch;out->data[1]=level;return true;
}
bool hc_samples(hc_t *s,uint8_t ch,uint32_t period,const uint16_t *codes,uint16_t n,uint64_t first,hil_frame_t *out){
 if(s->state!=HC_RUNNING||!codes||!period||!n||n>508||!((s->profile==8&&ch==HIL_CH_A1)||((s->profile==6||s->profile==7)&&ch==HIL_CH_S1)))return false;
 for(unsigned i=0;i<n;i++)if(codes[i]>4095)return false;
 frame(s,out,HIL_SAMPLES,first);out->len=(uint16_t)(8+2*n);out->data[0]=ch;out->data[1]=1;
 out->data[2]=(uint8_t)n;out->data[3]=(uint8_t)(n>>8);
 for(unsigned i=0;i<4;i++)out->data[4+i]=(uint8_t)(period>>(8*i));
 for(unsigned i=0;i<n;i++){out->data[8+2*i]=(uint8_t)codes[i];out->data[9+2*i]=(uint8_t)(codes[i]>>8);}
 return true;
}
