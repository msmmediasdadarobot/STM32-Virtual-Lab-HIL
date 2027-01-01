#include <string.h>
void *memcpy(void *dest,const void *src,size_t n){unsigned char *d=dest;const unsigned char *s=src;for(size_t i=0;i<n;i++)d[i]=s[i];return dest;}
void *memset(void *dest,int val,size_t n){unsigned char *d=dest;for(size_t i=0;i<n;i++)d[i]=(unsigned char)val;return dest;}
size_t strlen(const char *s){size_t n=0;while(s[n])n++;return n;}
