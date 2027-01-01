#include "hil_scope.h"
#include <assert.h>
#include <stdio.h>
int main(void){
 hil_scope_t s;hil_frame_t f;
 hil_scope_reset(&s);assert(!hil_scope_next(&s,&f));assert(!hil_scope_finish(&s,&f));
 assert(!hil_scope_add(&s,1,1024));
 for(unsigned i=0;i<HIL_SCOPE_COUNT;i++)assert(hil_scope_add(&s,i*1000u,i%2?3072:1024));
 assert(!hil_scope_add(&s,1000000,1024));assert(hil_scope_finish(&s,&f));
 assert(f.type==HIL_STATUS&&f.len==3&&f.data[0]==232&&f.data[1]==3&&f.data[2]==1);
 for(unsigned i=0;i<10;i++){assert(hil_scope_next(&s,&f)&&f.type==HIL_SAMPLES&&f.len==604);assert((unsigned)(f.data[0]+256*f.data[1])==i*100);}
 assert(!hil_scope_next(&s,&f));hil_scope_reset(&s);assert(!hil_scope_add(&s,0,4096));
 assert(hil_scope_add(&s,0,1024));assert(!hil_scope_add(&s,0,1024));
 puts("PASS: analog buffer bounds, chronological records, pages, reset");
}
