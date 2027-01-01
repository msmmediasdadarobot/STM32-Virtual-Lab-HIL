#include "hil_buffer.h"
static void put16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void put32(uint8_t *p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
bool hil_buffer_start(hil_buffer_t *b){
 if(b->state==BUFFER_CAPTURING)return false;
 b->state=BUFFER_IDLE;b->cursor=0;b->count=0;b->origin=0;b->state=BUFFER_CAPTURING;return true;
}
void hil_buffer_sample(hil_buffer_t *b,uint32_t now,uint8_t bits){
 if(b->state!=BUFFER_CAPTURING)return;
 uint16_t i=b->count;
 if(i>=HIL_BUFFER_COUNT){b->state=BUFFER_READY;return;}
 if(i==0)b->origin=now;
 b->time_us[i]=now-b->origin;b->bits[i]=bits&3u;
 b->count=i+1;
 if(b->count==HIL_BUFFER_COUNT)b->state=BUFFER_READY;
}
bool hil_buffer_command(hil_buffer_t *b,uint8_t cmd,hil_frame_t *out){
 if(cmd==0&&!hil_buffer_start(b))return false;
 if(cmd<=1){
  out->type=HIL_STATUS;out->len=3;out->data[0]=b->state;put16(out->data+1,b->count);return true;
 }
 if(cmd!=2||b->state!=BUFFER_READY||b->cursor>=HIL_BUFFER_COUNT)return false;
 uint16_t first=b->cursor,n=HIL_BUFFER_COUNT-first;
 if(n>HIL_BUFFER_PAGE)n=HIL_BUFFER_PAGE;
 out->type=HIL_SAMPLES;out->len=(uint16_t)(4+5*n);put16(out->data,first);put16(out->data+2,n);
 for(uint16_t i=0;i<n;i++){
  put32(out->data+4+5*i,b->time_us[first+i]);
  out->data[8+5*i]=b->bits[first+i];
 }
 b->cursor+=n;return true;
}
