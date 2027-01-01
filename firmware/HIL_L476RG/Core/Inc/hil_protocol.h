#ifndef HIL_PROTOCOL_H
#define HIL_PROTOCOL_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#define HIL_MAX_PAYLOAD 1024u
#define HIL_HEADER 18u
#define HIL_RAW_MAX (HIL_HEADER+HIL_MAX_PAYLOAD+2u)
#define HIL_ENCODED_MAX (HIL_RAW_MAX+HIL_RAW_MAX/254u+1u)
typedef enum { HIL_HELLO=1,HIL_CAPS=2,HIL_CONFIG=0x10,HIL_ARM=0x11,HIL_START=0x12,
 HIL_STOP=0x13,HIL_SET=0x14,HIL_SAMPLES=0x20,HIL_EDGES=0x21,HIL_BUS=0x22,
 HIL_STATUS=0x23,HIL_ACK=0x30,HIL_NACK=0x31,HIL_HEARTBEAT=0x40 } hil_kind_t;
typedef struct { uint8_t type; uint16_t flags; uint32_t seq; uint64_t time_us;
 uint16_t len; uint8_t data[HIL_MAX_PAYLOAD]; } hil_frame_t;
uint16_t hil_crc16(const uint8_t *p,size_t n);
size_t hil_encode(const hil_frame_t *f,uint8_t *out,size_t cap);
bool hil_decode(const uint8_t *encoded,size_t n,hil_frame_t *f);
#endif
