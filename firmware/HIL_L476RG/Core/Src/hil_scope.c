#include "hil_scope.h"
static void put16(uint8_t *p,uint16_t v){p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);}
static void put32(uint8_t *p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(v>>(8*i));}
void hil_scope_reset(hil_scope_t *s){s->count=0;s->cursor=0;s->ready=false;}
bool hil_scope_add(hil_scope_t *s,uint32_t stamp,uint16_t adc){
 uint16_t i=s->count;
 if(s->ready||i>=HIL_SCOPE_COUNT||adc>4095u||(!i&&stamp)||(i&&stamp<=s->time_us[i-1]))return false;
 s->time_us[i]=stamp;s->adc[i]=adc;s->count++;return true;
}
bool hil_scope_finish(hil_scope_t *s,hil_frame_t *f){
 if(s->count!=HIL_SCOPE_COUNT||s->ready)return false;
 s->ready=true;s->cursor=0;f->type=HIL_STATUS;f->len=3;
 put16(f->data,s->count);f->data[2]=1;return true; /* caller confirms output off */
}
bool hil_scope_next(hil_scope_t *s,hil_frame_t *f){
 if(!s->ready||s->cursor>=s->count)return false;
 uint16_t first=s->cursor,n=s->count-first;
 if(n>HIL_SCOPE_PAGE)n=HIL_SCOPE_PAGE;
 f->type=HIL_SAMPLES;f->len=(uint16_t)(4+6*n);put16(f->data,first);put16(f->data+2,n);
 for(uint16_t i=0;i<n;i++){put32(f->data+4+6*i,s->time_us[first+i]);put16(f->data+8+6*i,s->adc[first+i]);}
 s->cursor+=n;return true;
}
