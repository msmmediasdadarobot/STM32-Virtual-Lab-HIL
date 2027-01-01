/* Stdio integration fixture only. No hardware access, no DUT code. */
#include "hil_controller.h"
#include <stdio.h>
static bool qualify(void *ctx){(void)ctx;return true;}
static bool config(void *ctx,uint8_t p){(void)ctx;(void)p;return true;}
static bool drive(void *ctx,uint8_t c,uint32_t v){(void)ctx;(void)c;(void)v;return true;}
static void isolate(void *ctx){(void)ctx;}
int main(void){
 hc_t state;hc_io_t io={NULL,qualify,config,drive,isolate,true};hc_init(&state,io);
 uint64_t now=0;int ch;hil_frame_t out;uint8_t tx[HIL_ENCODED_MAX+1];
 while((ch=getchar())!=EOF){
  if(hc_feed(&state,(uint8_t)ch,now,&out)){
   size_t n=hil_encode(&out,tx,sizeof tx);if(!n||fwrite(tx,1,n,stdout)!=n)return 1;
   if(fflush(stdout))return 1;
  }
  if(ch==0)now+=1000;
 }return 0;
}
