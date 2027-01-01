#include "hil_safe.h"
#include <stdio.h>
#include <string.h>
static void isolate(hil_safe_t *s){if(s->disable)s->disable(s->context);}
void hil_init(hil_safe_t *s,hil_disable_fn fn,void *context){
 memset(s,0,sizeof(*s));s->state=HIL_BOOT;s->disable=fn;s->context=context;
 isolate(s);s->state=HIL_SAFE;
}
void hil_fault(hil_safe_t *s){isolate(s);s->state=HIL_FAULT;s->have_session=false;}
void hil_tick(hil_safe_t *s,uint64_t now){
 if(s->have_session && (now<s->last_seen_us||now-s->last_seen_us>=1000000u))hil_fault(s);
}
bool hil_dispatch(hil_safe_t *s,const hil_frame_t *in,uint64_t now,hil_frame_t *out){
 if(!s||!in||!out)return false;
 memset(out,0,sizeof(*out));out->seq=++s->next_seq;out->time_us=now;out->flags=2;
 if(in->type==HIL_HELLO){
  /* CAPS frame contains only capabilities actually implemented. */
  s->last_seen_us=now;
  const char *caps="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.1.0-diagnostic\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false}";
  out->type=HIL_CAPS;out->len=(uint16_t)strlen(caps);memcpy(out->data,caps,out->len);return true;
 }
 if(in->type==HIL_HEARTBEAT){s->last_seen_us=now;return false;}
 if(in->type==HIL_STOP){
  isolate(s);
  /* Fault cannot be cleared from an unauthenticated command. */
  if(s->state!=HIL_FAULT)s->state=HIL_SAFE;
  s->have_session=false;out->type=HIL_ACK;
  int len=snprintf((char*)out->data,sizeof(out->data),"{\"seq\":%lu,\"code\":\"OK\"}",(unsigned long)in->seq);
  out->len=(uint16_t)len;return true;
 }
 /* All physically active operations remain forbidden in L1. */
 isolate(s);out->type=HIL_NACK;
 int len=snprintf((char*)out->data,sizeof(out->data),
   "{\"seq\":%lu,\"code\":\"NOT_QUALIFIED\",\"detail\":\"Diagnostic only\"}",(unsigned long)in->seq);
 out->len=(uint16_t)len;return true;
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
