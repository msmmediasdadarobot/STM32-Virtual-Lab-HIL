#include "hil_safe.h"
#include <string.h>
/* Small bounded JSON response builder; no libc printf required on target. */
static void answer_payload(hil_frame_t *out,uint32_t seq,const char *suffix){
 char digits[10];unsigned n=0;const char prefix[]="{\"seq\":";
 do{digits[n++]=(char)('0'+seq%10u);seq/=10u;}while(seq);
 size_t offset=sizeof prefix-1;
 memcpy(out->data,prefix,offset);
 while(n)out->data[offset++]=(uint8_t)digits[--n];
 size_t len=strlen(suffix);memcpy(out->data+offset,suffix,len);out->len=(uint16_t)(offset+len);
}
static void isolate(hil_safe_t *s){if(s->disable)s->disable(s->context);}
void hil_init(hil_safe_t *s,hil_disable_fn fn,void *context){
 memset(s,0,sizeof(*s));s->state=HIL_BOOT;s->disable=fn;s->context=context;
 isolate(s);s->state=HIL_SAFE;
}
void hil_set_gpio_reader(hil_safe_t *s,hil_gpio_read_fn fn){s->gpio_read=fn;}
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
  const char *caps="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.3.0-diagnostic\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false}";
  if(s->gpio_read){
   const char *query="{\"diagnostic\":\"gpio_input\"}";
   const char *base="{\"device\":\"STM32-Virtual-Lab-HIL\",\"protocol\":1,\"firmware\":\"0.4.0-gpio-input\",\"qualified\":false,\"channels\":[],\"physical_outputs\":false,\"diagnostic_gpio\":\"PC13\"";
   size_t n=strlen(base);memcpy(out->data,base,n);
   bool requested=in->len==strlen(query);
   for(size_t i=0;requested&&i<in->len;i++)if(in->data[i]!=(uint8_t)query[i])requested=false;
   if(requested){
    const char *field=",\"gpio_raw\":";
    size_t k=strlen(field);memcpy(out->data+n,field,k);n+=k;
    out->data[n++]=s->gpio_read()?'1':'0';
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
 /* All physically active operations remain forbidden in L1. */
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
