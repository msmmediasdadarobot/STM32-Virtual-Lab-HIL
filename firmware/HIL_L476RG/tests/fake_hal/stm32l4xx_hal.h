#ifndef FAKE_STM32L4XX_HAL_H
#define FAKE_STM32L4XX_HAL_H
/* Small host mock, NOT an STM32 HAL implementation. */
#include <stdint.h>
typedef enum { HAL_OK,HAL_ERROR,HAL_BUSY,HAL_TIMEOUT } HAL_StatusTypeDef;
typedef struct { int unused; } UART_HandleTypeDef;
uint32_t HAL_GetTick(void);
HAL_StatusTypeDef HAL_UART_Receive(UART_HandleTypeDef *,uint8_t *,uint16_t,uint32_t);
HAL_StatusTypeDef HAL_UART_Transmit(UART_HandleTypeDef *,uint8_t *,uint16_t,uint32_t);
#endif
