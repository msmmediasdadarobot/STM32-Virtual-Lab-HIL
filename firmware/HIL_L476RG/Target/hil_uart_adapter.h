#ifndef HIL_UART_ADAPTER_H
#define HIL_UART_ADAPTER_H
#include "stm32l4xx_hal.h"
#include "hil_safe.h"
/* STM32Cube HAL diagnostic adapter; no pin activation or student code. */
typedef struct {
 UART_HandleTypeDef *uart;
 hil_safe_t core;
 uint32_t last_ms;
 uint64_t elapsed_ms;
} hil_uart_adapter_t;
bool hil_uart_adapter_init(hil_uart_adapter_t *,UART_HandleTypeDef *,hil_disable_fn,void *);
void hil_uart_adapter_poll(hil_uart_adapter_t *);
#endif
