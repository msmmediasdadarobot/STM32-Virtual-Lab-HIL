#include "hil_buffer.h"
#include <assert.h>
#include <stdio.h>
static hil_buffer_t b;
int main(void){
 hil_frame_t f={0};
 assert(!hil_buffer_command(&b,2,&f));
 assert(hil_buffer_command(&b,0,&f)&&f.type==HIL_STATUS&&f.data[0]==1);
 assert(!hil_buffer_start(&b));
 for(unsigned i=0;i<HIL_BUFFER_COUNT;i++)hil_buffer_sample(&b,0xfffffff0u+i*1000u,i&3u);
 assert(b.state==BUFFER_READY&&b.count==HIL_BUFFER_COUNT);
 hil_buffer_sample(&b,1,3);assert(b.count==HIL_BUFFER_COUNT);
 assert(hil_buffer_command(&b,1,&f)&&f.data[0]==2);
 for(unsigned i=0;i<HIL_BUFFER_COUNT;i+=HIL_BUFFER_PAGE){
  assert(hil_buffer_command(&b,2,&f)&&f.type==HIL_SAMPLES&&f.len==604);
  assert((unsigned)(f.data[0]+256*f.data[1])==i);
  uint32_t t=(uint32_t)f.data[4]|((uint32_t)f.data[5]<<8)|((uint32_t)f.data[6]<<16)|((uint32_t)f.data[7]<<24);
  assert(t==i*1000u&&f.data[8]==(i&3u));
 }
 assert(!hil_buffer_command(&b,2,&f));
 assert(hil_buffer_start(&b)&&b.cursor==0&&b.count==0);
 puts("PASS: buffered GPIO capture, wrap, bounds, pages, restart");return 0;
}
