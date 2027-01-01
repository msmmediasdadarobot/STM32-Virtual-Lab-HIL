#include "hil_uart_adapter.h"
#include <string.h>
bool hil_uart_adapter_init(hil_uart_adapter_t *s,UART_HandleTypeDef *uart,hil_disable_fn isolate,void *context){
 if(!s||!uart||!isolate)return false;
 memset(s,0,sizeof(*s));s->uart=uart;s->last_ms=HAL_GetTick();
 hil_init(&s->core,isolate,context);return true;
}
void hil_uart_adapter_poll(hil_uart_adapter_t *s){
 if(!s||!s->uart)return;
 uint32_t now=HAL_GetTick();
 s->elapsed_ms+=(uint32_t)(now-s->last_ms);s->last_ms=now;
 uint64_t stamp=s->elapsed_ms*1000u;
 hil_tick(&s->core,stamp);
 /* Bounded RX quota per call. Diagnostic mode never enables outputs. */
 for(unsigned i=0;i<64;i++){
  uint8_t b;HAL_StatusTypeDef status=HAL_UART_Receive(s->uart,&b,1,0);
  if(status==HAL_TIMEOUT||status==HAL_BUSY)break;
  if(status!=HAL_OK){hil_fault(&s->core);break;}
  hil_frame_t out;
  if(hil_feed(&s->core,b,stamp,&out)){
   uint8_t tx[HIL_ENCODED_MAX+1];size_t n=hil_encode(&out,tx,sizeof tx);
   if(!n||HAL_UART_Transmit(s->uart,tx,(uint16_t)n,200)!=HAL_OK){hil_fault(&s->core);break;}
  }
 }
}
