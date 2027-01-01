#include "hil_uart_adapter.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static uint32_t ms=0xfffffffeu;static unsigned disabled;
static uint8_t rx[HIL_ENCODED_MAX+1],tx[HIL_ENCODED_MAX+1];
static size_t pos,n,tn;static bool tx_error;
uint32_t HAL_GetTick(void){return ms;}
HAL_StatusTypeDef HAL_UART_Receive(UART_HandleTypeDef *u,uint8_t *b,uint16_t count,uint32_t delay){
 (void)u;assert(count==1&&delay==0);if(pos==n)return HAL_TIMEOUT;*b=rx[pos++];return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Transmit(UART_HandleTypeDef *u,uint8_t *b,uint16_t count,uint32_t delay){
 (void)u;assert(delay==200&&count<=sizeof tx);if(tx_error)return HAL_ERROR;memcpy(tx,b,count);tn=count;return HAL_OK;
}
static void isolate(void *p){(void)p;disabled++;}
int main(void){
 hil_uart_adapter_t a;UART_HandleTypeDef u={0};hil_frame_t f={.type=HIL_HELLO,.seq=1},g;
 assert(!hil_uart_adapter_init(&a,&u,NULL,NULL));
 assert(hil_uart_adapter_init(&a,&u,isolate,NULL)&&disabled==1);
 n=hil_encode(&f,rx,sizeof rx);ms=2;hil_uart_adapter_poll(&a);
 assert(a.elapsed_ms==4&&tn&&hil_decode(tx,tn-1,&g)&&g.type==HIL_CAPS);
 tn=0;pos=0;f.type=HIL_ARM;f.seq=2;n=hil_encode(&f,rx,sizeof rx);
 hil_uart_adapter_poll(&a);assert(tn&&hil_decode(tx,tn-1,&g)&&g.type==HIL_NACK&&disabled==2);
 pos=0;tx_error=true;hil_uart_adapter_poll(&a);assert(a.core.state==HIL_FAULT);
 puts("PASS: UART diagnostic adapter with mock HAL, timer wrap, refused ARM, TX failure");
}
