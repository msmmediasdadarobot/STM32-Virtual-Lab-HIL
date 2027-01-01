#include "hil_protocol.h"
#include <string.h>
static void put(uint8_t *p,uint64_t value,size_t n){for(size_t i=0;i<n;i++)p[i]=(uint8_t)(value>>(8*i));}
static uint64_t get(const uint8_t *p,size_t n){uint64_t v=0;for(size_t i=0;i<n;i++)v|=(uint64_t)p[i]<<(8*i);return v;}
uint16_t hil_crc16(const uint8_t *p,size_t n){
 uint16_t c=0xffff;for(size_t i=0;i<n;i++){c^=(uint16_t)p[i]<<8;for(int b=0;b<8;b++)c=(uint16_t)((c&0x8000)?(c<<1)^0x1021:(c<<1));}return c;
}
static bool valid_kind(uint8_t k){return k==1||k==2||(k>=0x10&&k<=0x14)||(k>=0x20&&k<=0x23)||k==0x30||k==0x31||k==0x40;}
size_t hil_encode(const hil_frame_t *f,uint8_t *out,size_t cap){
 if(!f||!out||f->len>HIL_MAX_PAYLOAD||(f->flags&~3u)||!valid_kind(f->type)||cap<2u)return 0;
 uint8_t raw[HIL_RAW_MAX];raw[0]=1;raw[1]=f->type;put(raw+2,f->flags,2);put(raw+4,f->seq,4);
 put(raw+8,f->len,2);put(raw+10,f->time_us,8);memcpy(raw+18,f->data,f->len);
 size_t n=18u+f->len;put(raw+n,hil_crc16(raw,n),2);n+=2;
 size_t write=1,start=0;uint8_t code=1;
 for(size_t i=0;i<n;i++){
  if(raw[i]==0){out[start]=code;if(write>=cap)return 0;start=write++;code=1;}
  else {if(write>=cap)return 0;out[write++]=raw[i];if(++code==255){out[start]=code;if(write>=cap)return 0;start=write++;code=1;}}
 }
 out[start]=code;if(write>=cap)return 0;out[write++]=0;return write;
}
bool hil_decode(const uint8_t *encoded,size_t n,hil_frame_t *f){
 if(!encoded||!f||n==0||n>HIL_ENCODED_MAX)return false;
 uint8_t raw[HIL_RAW_MAX];size_t w=0;
 for(size_t i=0;i<n;){
  uint8_t code=encoded[i++];if(!code||i+(size_t)code-1>n)return false;
  for(unsigned j=1;j<code;j++){if(w>=sizeof raw||encoded[i]==0)return false;raw[w++]=encoded[i++];}
  if(code!=255&&i<n){if(w>=sizeof raw)return false;raw[w++]=0;}
 }
 if(w<20||raw[0]!=1||!valid_kind(raw[1])||(get(raw+2,2)&~3u)||get(raw+8,2)!=w-20||
    hil_crc16(raw,w-2)!=get(raw+w-2,2))return false;
 f->type=raw[1];f->flags=(uint16_t)get(raw+2,2);f->seq=(uint32_t)get(raw+4,4);
 f->len=(uint16_t)get(raw+8,2);f->time_us=get(raw+10,8);memcpy(f->data,raw+18,f->len);return true;
}
