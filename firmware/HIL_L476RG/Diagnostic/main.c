/* Standalone HIL-only USART2 diagnostic, not a shield or active HIL firmware.
   Register definitions: RM0351 RCC/GPIO/USART, DS10198, UM1724.
   G1 variant drives only PC6 for isolated, time-limited loopback. */
#include <stdint.h>
#include <stdbool.h>
#include "hil_safe.h"
#ifdef HIL_SCOPE_DIAGNOSTIC
#include "hil_scope.h"
#endif
#ifdef HIL_BUFFER_DIAGNOSTIC
#include "hil_buffer.h"
#endif
#define REG32(a) (*(volatile uint32_t *)(uintptr_t)(a))
#define RCC_BASE 0x40021000u
#define GPIOA_BASE 0x48000000u
#ifdef HIL_GPIO_INPUT_DIAGNOSTIC
#define GPIOC_BASE 0x48000800u
#define GPIOC_MODER REG32(GPIOC_BASE+0x00)
#define GPIOC_PUPDR REG32(GPIOC_BASE+0x0c)
#define GPIOC_IDR REG32(GPIOC_BASE+0x10)
#define GPIOC_OTYPER REG32(GPIOC_BASE+0x04)
#define GPIOC_BSRR REG32(GPIOC_BASE+0x18)
static bool read_button(void){return (GPIOC_IDR&(1u<<13))!=0;}
#ifdef HIL_D1_DIAGNOSTIC
/* One IDR snapshot for both PC7 (D1) and PC13 (B1 reference). */
static uint8_t read_d1(void){uint32_t r=GPIOC_IDR;return (uint8_t)(((r>>7)&1u)|(((r>>13)&1u)<<1));}
#endif
#endif
#define USART2_BASE 0x40004400u
#define RCC_CR REG32(RCC_BASE+0x00)
#define RCC_CFGR REG32(RCC_BASE+0x08)
#define RCC_APB2RSTR REG32(RCC_BASE+0x40)
#define RCC_APB2ENR REG32(RCC_BASE+0x60)
#define RCC_APB1RSTR1 REG32(RCC_BASE+0x38)
#define RCC_AHB2ENR REG32(RCC_BASE+0x4c)
#define RCC_APB1ENR1 REG32(RCC_BASE+0x58)
#define RCC_CCIPR REG32(RCC_BASE+0x88)
#define FLASH_ACR REG32(0x40022000u)
#define GPIOA_MODER REG32(GPIOA_BASE+0x00)
#define GPIOA_OTYPER REG32(GPIOA_BASE+0x04)
#define GPIOA_PUPDR REG32(GPIOA_BASE+0x0c)
#define GPIOA_IDR REG32(GPIOA_BASE+0x10)
#define GPIOA_BSRR REG32(GPIOA_BASE+0x18)
#define GPIOA_AFRL REG32(GPIOA_BASE+0x20)
#define GPIOA_AFRH REG32(GPIOA_BASE+0x24)
#define GPIOA_ASCR REG32(GPIOA_BASE+0x2c)
#define USART_CR1 REG32(USART2_BASE+0x00)
#define USART_CR2 REG32(USART2_BASE+0x04)
#define USART_CR3 REG32(USART2_BASE+0x08)
#define USART_BRR REG32(USART2_BASE+0x0c)
#define USART_RQR REG32(USART2_BASE+0x18)
#define USART_ISR REG32(USART2_BASE+0x1c)
#define USART_ICR REG32(USART2_BASE+0x20)
#define USART_RDR REG32(USART2_BASE+0x24)
#define USART_TDR REG32(USART2_BASE+0x28)
#define SYST_CSR REG32(0xe000e010u)
#define SYST_RVR REG32(0xe000e014u)
#define SYST_CVR REG32(0xe000e018u)
static volatile uint32_t ticks;
static hil_safe_t core;
static hil_frame_t response;
static uint8_t tx[HIL_ENCODED_MAX+1];
static size_t tx_n,tx_i;
static uint32_t last_ms;
static uint64_t elapsed_ms;
#ifdef HIL_BUFFER_DIAGNOSTIC
/* TIM2 free-running 32-bit clock, nominal 1 MHz (HSI16 / 16).
   SysTick obtains one GPIO snapshot and its timestamp each nominal millisecond. */
#define BUF_TIM2_BASE 0x40000000u
#define BUF_TIM2_CR1 REG32(BUF_TIM2_BASE+0x00)
#define BUF_TIM2_EGR REG32(BUF_TIM2_BASE+0x14)
#define BUF_TIM2_CNT REG32(BUF_TIM2_BASE+0x24)
#define BUF_TIM2_PSC REG32(BUF_TIM2_BASE+0x28)
#define BUF_TIM2_ARR REG32(BUF_TIM2_BASE+0x2c)
static hil_buffer_t capture_buffer;
#ifdef HIL_UNIVERSAL_DIAGNOSTIC
static bool buffer_busy(void){return capture_buffer.state==BUFFER_CAPTURING;}
static void buffer_timer_start(void){
 RCC_APB1ENR1|=1u;(void)RCC_APB1ENR1;
 RCC_APB1RSTR1|=1u;RCC_APB1RSTR1&=~1u;
 BUF_TIM2_CR1=0;BUF_TIM2_PSC=15;BUF_TIM2_ARR=0xffffffffu;
 BUF_TIM2_EGR=1;BUF_TIM2_CNT=0;BUF_TIM2_CR1=1;
}
#endif
static bool buffer_command(uint8_t cmd,hil_frame_t *out){
#ifdef HIL_UNIVERSAL_DIAGNOSTIC
 if(cmd==0){
  if(buffer_busy())return false;
  buffer_timer_start();
 }
#endif
 return hil_buffer_command(&capture_buffer,cmd,out);
}
#endif
void SysTick_Handler(void){
 ticks++;
#ifdef HIL_BUFFER_DIAGNOSTIC
 if(capture_buffer.state==BUFFER_CAPTURING){
  uint32_t stamp=BUF_TIM2_CNT;uint8_t bits=read_d1();
  hil_buffer_sample(&capture_buffer,stamp,bits);
#ifdef HIL_UNIVERSAL_DIAGNOSTIC
  if(capture_buffer.state==BUFFER_READY)BUF_TIM2_CR1=0;
#endif
 }
#endif
}
/* No OE or active driver exists in this image. Physical isolation must come
   from keeping the DUT/shield disconnected during this diagnostic. */
#ifdef HIL_LED_PULSE_DIAGNOSTIC
static bool led_live;
static bool led_pulse(void){
 GPIOA_OTYPER&=~(1u<<5);
 GPIOA_PUPDR&=~(3u<<10);
 GPIOA_BSRR=1u<<5;
 GPIOA_MODER=(GPIOA_MODER&~(3u<<10))|(1u<<10);
 led_live=true;
 /* Allow readback to propagate; input register, not output latch. */
 for(unsigned i=0;i<32;i++)if(GPIOA_IDR&(1u<<5))return true;
 return false;
}
#endif
#ifdef HIL_PWM_DIAGNOSTIC
#define TIM2_BASE 0x40000000u
#define TIM2_CR1 REG32(TIM2_BASE+0x00)
#define TIM2_EGR REG32(TIM2_BASE+0x14)
#define TIM2_CCMR1 REG32(TIM2_BASE+0x18)
#define TIM2_CCER REG32(TIM2_BASE+0x20)
#define TIM2_CNT REG32(TIM2_BASE+0x24)
#define TIM2_PSC REG32(TIM2_BASE+0x28)
#define TIM2_ARR REG32(TIM2_BASE+0x2c)
#define TIM2_CCR1 REG32(TIM2_BASE+0x34)
static bool pwm_live;
static bool pwm_start(uint8_t duty){
 if(duty!=25&&duty!=50&&duty!=75)return false;
 RCC_APB1ENR1|=1u;(void)RCC_APB1ENR1;
 RCC_APB1RSTR1|=1u;RCC_APB1RSTR1&=~1u;
 TIM2_CR1=0;TIM2_CCER=0;TIM2_PSC=15;TIM2_ARR=999;TIM2_CCR1=(uint32_t)duty*10u;
 TIM2_CCMR1=(6u<<4)|(1u<<3);TIM2_CR1=1u<<7;TIM2_EGR=1;TIM2_CNT=0;
 GPIOA_OTYPER&=~(1u<<5);GPIOA_PUPDR&=~(3u<<10);
 GPIOA_AFRL=(GPIOA_AFRL&~(15u<<20))|(1u<<20);
 GPIOA_MODER=(GPIOA_MODER&~(3u<<10))|(2u<<10);
 pwm_live=true;TIM2_CCER=1;TIM2_CR1|=1;
 return TIM2_PSC==15&&TIM2_ARR==999&&TIM2_CCR1==(uint32_t)duty*10u&&
        (TIM2_CCER&1u)&&(TIM2_CR1&1u);
}
#endif
#ifdef HIL_DAC_DIAGNOSTIC
#define DAC_CR REG32(0x40007400u)
#define DAC_DHR12R1 REG32(0x40007408u)
#define DAC_DOR1 REG32(0x4000742cu)
#define DAC_MCR REG32(0x4000743cu)
static bool dac_live;
#endif
#ifdef HIL_G1_DIAGNOSTIC
static bool g1_live;
static bool g1_idle(void){
#ifdef HIL_TP02_DIAGNOSTIC
 return !g1_live && (GPIOC_MODER&(3u<<12))==(3u<<12);
#else
 return !g1_live && (GPIOC_MODER&(3u<<12))==(3u<<12) && !(GPIOC_IDR&(1u<<7));
#endif
}
static bool g1_pulse(void){
 if(!g1_idle())return false;
 GPIOC_OTYPER&=~(1u<<6);
 GPIOC_PUPDR&=~(3u<<12);
 GPIOC_BSRR=1u<<6;
 GPIOC_MODER=(GPIOC_MODER&~(3u<<12))|(1u<<12);
 g1_live=true;
 /* Wait briefly for pad and resistive local loopback to settle. */
#ifdef HIL_TP02_DIAGNOSTIC
 for(unsigned i=0;i<256;i++)if(GPIOC_IDR&(1u<<6))return true;
#else
 for(unsigned i=0;i<256;i++)if((GPIOC_IDR&((1u<<6)|(1u<<7)))==((1u<<6)|(1u<<7)))return true;
#endif
 return false;
}
#endif
static void isolate(void *unused){
 (void)unused;
#ifdef HIL_UNIVERSAL_DIAGNOSTIC
 /* Stop only an active acquisition; do not discard completed pages. */
 if(buffer_busy()){capture_buffer.state=BUFFER_IDLE;BUF_TIM2_CR1=0;}
#endif
#ifdef HIL_SCOPE_DIAGNOSTIC
 if(RCC_APB1ENR1&(1u<<29))REG32(0x40007400u)=0;
#endif
#ifdef HIL_G1_DIAGNOSTIC
 if(g1_live){GPIOC_MODER|=3u<<12;GPIOC_BSRR=1u<<22;g1_live=false;}
#endif
#ifdef HIL_DAC_DIAGNOSTIC
 if(dac_live){DAC_CR=0;dac_live=false;}
#endif
#ifdef HIL_PWM_DIAGNOSTIC
 if(pwm_live){GPIOA_MODER|=3u<<10;TIM2_CCER=0;TIM2_CR1=0;RCC_APB1ENR1&=~1u;pwm_live=false;}
#endif
#ifdef HIL_LED_PULSE_DIAGNOSTIC
 if(led_live){GPIOA_MODER|=3u<<10;GPIOA_BSRR=1u<<21;led_live=false;}
#endif
}
#ifdef HIL_PWM_CAPTURE_DIAGNOSTIC
/* TIM1 free-running at 1 MHz nominal: CH1 rising (TI1), CH2 falling (TI1).
   No TIM1 output, never enable MOE. One complete cycle after first rise.
   TIM2 PWM PA5 remains enabled for <=20 ms nominal plus cleanup.
   An independent iteration bound handles timer/interrupt malfunction. */
#define TIM1_BASE 0x40012c00u
#define T1_CR1 REG32(TIM1_BASE+0x00)
#define T1_SR REG32(TIM1_BASE+0x10)
#define T1_EGR REG32(TIM1_BASE+0x14)
#define T1_CCMR1 REG32(TIM1_BASE+0x18)
#define T1_CCER REG32(TIM1_BASE+0x20)
#define T1_CNT REG32(TIM1_BASE+0x24)
#define T1_PSC REG32(TIM1_BASE+0x28)
#define T1_ARR REG32(TIM1_BASE+0x2c)
#define T1_CCR1 REG32(TIM1_BASE+0x34)
#define T1_CCR2 REG32(TIM1_BASE+0x38)
#define T1_BDTR REG32(TIM1_BASE+0x44)
static bool pwm_capture(uint8_t duty,uint16_t *period,uint16_t *high){
 bool ok=false;unsigned stage=0;uint16_t first=0,fall=0;
 RCC_APB2ENR|=1u<<11;(void)RCC_APB2ENR;
 RCC_APB2RSTR|=1u<<11;RCC_APB2RSTR&=~(1u<<11);
 T1_CR1=0;T1_CCER=0;T1_BDTR=0;T1_PSC=15;T1_ARR=0xffff;
 T1_CCMR1=1u|(2u<<8); /* CC1 direct TI1, CC2 indirect TI1 */
 T1_EGR=1;T1_SR=0;T1_CNT=0;
 GPIOA_PUPDR=(GPIOA_PUPDR&~(3u<<16))|(2u<<16);
 GPIOA_AFRH=(GPIOA_AFRH&~15u)|1u;
 GPIOA_MODER=(GPIOA_MODER&~(3u<<16))|(2u<<16);
 T1_CCER=1u|(1u<<4)|(1u<<5); /* CH1 rising, CH2 falling */
 T1_CR1=1;
 uint32_t start=ticks;
 if(pwm_start(duty)){
  for(uint32_t i=0;i<100000u&&(uint32_t)(ticks-start)<20u;i++){
   uint32_t flags=T1_SR;
   if(flags&((1u<<9)|(1u<<10)))break; /* no overcapture */
   if((flags&6u)==6u)break; /* ambiguous order */
   if(flags&2u){
    uint16_t stamp=(uint16_t)T1_CCR1;
    if(stage==0){first=stamp;stage=1;}
    else if(stage==2){
     *period=(uint16_t)(stamp-first);*high=(uint16_t)(fall-first);
     ok=*period>0&&*high>0&&*high<*period;break;
    }else break;
   }else if(flags&4u){
    uint16_t stamp=(uint16_t)T1_CCR2;
    if(stage==1){fall=stamp;stage=2;}
    else if(stage==2)break;
   }
  }
 }
 isolate(0); /* disable PWM even on timeout or malformed capture */
 T1_CCER=0;T1_CR1=0;T1_BDTR=0;
 GPIOA_MODER|=3u<<16;GPIOA_PUPDR&=~(3u<<16);
 return ok&&!pwm_live&&(GPIOA_MODER&(3u<<10))==(3u<<10);
}
#endif
static bool wait_mask(volatile uint32_t *reg,uint32_t mask,uint32_t value){
 for(uint32_t i=0;i<1000000u;i++)if((*reg&mask)==value)return true;
 return false;
}
#ifdef HIL_SCOPE_DIAGNOSTIC
/* ADC1 channel 5, PA0 analog switch, DAC1 channel1 buffered PA4 output.
   TIM2 1 MHz free counter; bounded synchronous acquisition, no DMA. */
#define SC_ADC_ISR REG32(0x50040000u)
#define SC_ADC_CR REG32(0x50040008u)
#define SC_ADC_CFGR REG32(0x5004000cu)
#define SC_ADC_SMPR1 REG32(0x50040014u)
#define SC_ADC_SQR1 REG32(0x50040030u)
#define SC_ADC_DR REG32(0x50040040u)
#define SC_ADC_CCR REG32(0x50040308u)
#define SC_DAC_CR REG32(0x40007400u)
#define SC_DAC_DHR REG32(0x40007408u)
#define SC_DAC_MCR REG32(0x4000743cu)
#define SC_TIM_CR1 REG32(0x40000000u)
#define SC_TIM_EGR REG32(0x40000014u)
#define SC_TIM_CNT REG32(0x40000024u)
#define SC_TIM_PSC REG32(0x40000028u)
#define SC_TIM_ARR REG32(0x4000002cu)
static hil_scope_t scope;
static bool scope_adc_ready;
static bool scope_init_adc(void){
 if(scope_adc_ready)return true;
 RCC_AHB2ENR|=1u<<13;(void)RCC_AHB2ENR;
 SC_ADC_CCR=2u<<16;
 SC_ADC_CR=0;SC_ADC_CR=1u<<28;
 for(volatile unsigned i=0;i<1600u;i++){}
 SC_ADC_CR|=1u<<31;
 if(!wait_mask(&SC_ADC_CR,1u<<31,0))return false;
 for(volatile unsigned i=0;i<1600u;i++){}
 SC_ADC_CFGR=0;SC_ADC_SMPR1=6u<<15;SC_ADC_SQR1=5u<<6;
 SC_ADC_ISR=1u;SC_ADC_CR|=1u;
 if(!wait_mask(&SC_ADC_ISR,1u,1u))return false;
 scope_adc_ready=true;return true;
}
static bool scope_wait(uint32_t origin,uint32_t offset,uint32_t start_ms){
 for(uint32_t i=0;i<20000u;i++){
  if((uint32_t)(ticks-start_ms)>=1100u)return false;
  if((uint32_t)(SC_TIM_CNT-origin)>=offset)return true;
 }
 return false;
}
static bool scope_command(uint8_t cmd,hil_frame_t *out){
 if(cmd==1)return hil_scope_next(&scope,out);
#ifdef HIL_SCOPE_DC_DIAGNOSTIC
 if(cmd==3){
  hil_scope_reset(&scope);
  GPIOA_MODER|=3u<<8;GPIOA_PUPDR&=~(3u<<8);
  RCC_APB1ENR1|=1u<<29;(void)RCC_APB1ENR1;
  SC_DAC_CR=0;SC_DAC_MCR=0;SC_DAC_DHR=2048u;SC_DAC_CR=1u;
  return (SC_DAC_CR&1u)!=0;
 }
 if(cmd!=0&&cmd!=2)return false;
#else
 if(cmd!=0)return false;
#endif
 hil_scope_reset(&scope);
 if(!scope_init_adc())return false; /* no DAC enabled yet */
 GPIOA_MODER|=3u|(3u<<8);
 GPIOA_PUPDR&=~(3u|(3u<<8));
 GPIOA_ASCR|=1u;
 RCC_APB1ENR1|=(1u<<29)|1u;(void)RCC_APB1ENR1;
 SC_DAC_CR=0;SC_DAC_MCR=0;SC_DAC_DHR=1024u;
 RCC_APB1RSTR1|=1u;RCC_APB1RSTR1&=~1u;
 SC_TIM_CR1=0;SC_TIM_PSC=15;SC_TIM_ARR=0xffffffffu;
 SC_TIM_EGR=1;SC_TIM_CNT=0;SC_TIM_CR1=1;
 uint32_t start_ms=ticks,start=SC_TIM_CNT,first=0;
 if(cmd==0)SC_DAC_CR=1u;
 bool ok=true;
 for(uint16_t i=0;i<HIL_SCOPE_COUNT;i++){
  /* Drive first, settle 100 us before conversion; fixed 50-sample half-period. */
  if(!scope_wait(start,2000u+(uint32_t)i*1000u,start_ms)){ok=false;break;}
  if(cmd==0)SC_DAC_DHR=((i/50u)&1u)?3072u:1024u;
  if(!scope_wait(start,2100u+(uint32_t)i*1000u,start_ms)){ok=false;break;}
  uint32_t stamp=SC_TIM_CNT;if(!i)first=stamp;
  SC_ADC_ISR=(1u<<2)|(1u<<3)|(1u<<4);SC_ADC_CR|=1u<<2;
  bool converted=false;
  for(uint32_t j=0;j<3000u;j++){
   if((uint32_t)(ticks-start_ms)>=1100u)break;
   uint32_t flags=SC_ADC_ISR;
   if(flags&(1u<<4))break;
   if(flags&(1u<<2)){converted=true;break;}
  }
  if(!converted||!hil_scope_add(&scope,stamp-first,(uint16_t)(SC_ADC_DR&0xffffu))){ok=false;break;}
 }
 SC_DAC_CR=0;SC_TIM_CR1=0;GPIOA_ASCR&=~1u;
 return ok&&!(SC_DAC_CR&1u)&&hil_scope_finish(&scope,out);
}
#endif
#ifdef HIL_ADC_DIAGNOSTIC
/* ADC1 VREFINT only, no pin or DAC configured. Synchronous HCLK/2 = 8 MHz.
   RM0351 ADC registers; DS10198 factory calibration and timing. */
#define ADC_ISR REG32(0x50040000u)
#define ADC_CR REG32(0x50040008u)
#define ADC_CFGR REG32(0x5004000cu)
#define ADC_SMPR1 REG32(0x50040014u)
#define ADC_SQR1 REG32(0x50040030u)
#define ADC_DR REG32(0x50040040u)
#define ADC_CCR REG32(0x50040308u)
static bool adc_ready,adc_failed;
static bool adc_vrefint(uint16_t *raw,uint16_t *cal){
 if(adc_failed)return false;
 if(!adc_ready){
  RCC_AHB2ENR|=1u<<13;(void)RCC_AHB2ENR;
  ADC_CCR=(2u<<16)|(1u<<22); /* CKMODE HCLK/2, VREFEN */
  ADC_CR=0;ADC_CR=1u<<28; /* exit DEEPPWD; ADVREGEN */
  /* Conservative bounded delay >20 us at HSI16; each iteration >=1 cycle. */
  for(volatile unsigned i=0;i<1600u;i++){}
  ADC_CR|=1u<<31; /* single-ended self-calibration */
  if(!wait_mask(&ADC_CR,1u<<31,0))goto fail;
  for(volatile unsigned i=0;i<1600u;i++){}
  ADC_CFGR=0;ADC_SMPR1=7u;ADC_SQR1=0; /* 12-bit, 640.5 cycles, SQ1=0 */
  ADC_ISR=1u;ADC_CR|=1u;
  if(!wait_mask(&ADC_ISR,1u,1u))goto fail;
  for(volatile unsigned i=0;i<1600u;i++){}
  adc_ready=true;
 }
 ADC_ISR=(1u<<2)|(1u<<3)|(1u<<4);
 ADC_CR|=1u<<2;
 if(!wait_mask(&ADC_ISR,1u<<2,1u<<2)||(ADC_ISR&(1u<<4)))goto fail;
 *raw=(uint16_t)(ADC_DR&0xffffu);
 *cal=*(volatile const uint16_t *)(uintptr_t)0x1fff75aau;
 return *raw>0&&*raw<=4095&&*cal>0&&*cal<=4095;
 fail:adc_failed=true;return false;
}
#endif
#ifdef HIL_DAC_DIAGNOSTIC
/* RM0351: DAC1_CH1, mode 011 (internal only, unbuffered), ADC2_IN17.
   No GPIO pin setup; DAC disabled before sending response. */
#define ADC2_ISR REG32(0x50040100u)
#define ADC2_CR REG32(0x50040108u)
#define ADC2_CFGR REG32(0x5004010cu)
#define ADC2_SMPR2 REG32(0x50040118u)
#define ADC2_SQR1 REG32(0x50040130u)
#define ADC2_DR REG32(0x50040140u)
#define ADC_COMMON_CCR REG32(0x50040308u)
static bool adc2_ready;
static bool dac_loopback(uint16_t code,uint16_t *raw){
 if(code!=1024&&code!=2048&&code!=3072)return false;
 if(!adc2_ready){
  RCC_AHB2ENR|=1u<<13;(void)RCC_AHB2ENR;
  ADC_COMMON_CCR=2u<<16; /* 8 MHz synchronous ADC clock */
  ADC2_CR=0;ADC2_CR=1u<<28;
  for(volatile unsigned i=0;i<1600u;i++){}
  ADC2_CR|=1u<<31;
  if(!wait_mask(&ADC2_CR,1u<<31,0))return false;
  for(volatile unsigned i=0;i<1600u;i++){}
  ADC2_CFGR=0;ADC2_SMPR2=7u<<21;ADC2_SQR1=17u<<6;
  ADC2_ISR=1u;ADC2_CR|=1u;
  if(!wait_mask(&ADC2_ISR,1u,1u))return false;
  adc2_ready=true;
 }
 RCC_APB1ENR1|=1u<<29;(void)RCC_APB1ENR1;
 DAC_CR=0;DAC_MCR=3u; /* internal only, channel 1 */
 if((DAC_MCR&7u)!=3u)return false;
 DAC_DHR12R1=code;dac_live=true;DAC_CR=1u;
 for(volatile unsigned i=0;i<16000u;i++){}
 bool ok=(DAC_DOR1&4095u)==code;
 /* Discard first conversion; then read the second. */
 for(unsigned j=0;ok&&j<2;j++){
  ADC2_ISR=(1u<<2)|(1u<<3)|(1u<<4);ADC2_CR|=1u<<2;
  if(!wait_mask(&ADC2_ISR,1u<<2,1u<<2)||(ADC2_ISR&(1u<<4)))ok=false;
  else *raw=(uint16_t)(ADC2_DR&0xffffu);
 }
 DAC_CR=0;bool stopped=(DAC_CR&1u)==0;
 if(stopped)dac_live=false;
 return ok&&stopped&&*raw<=4095u;
}
#endif
static bool initialize(void){
 /* Set flash wait states conservatively, system clock to HSI16. */
 FLASH_ACR=(FLASH_ACR&~7u)|1u;
 if(!wait_mask(&FLASH_ACR,7u,1u))return false;
 RCC_CR|=1u<<8;
 if(!wait_mask(&RCC_CR,1u<<10,1u<<10))return false;
 RCC_CFGR=(RCC_CFGR&~((15u<<4)|(7u<<8)|(7u<<11)|3u))|1u;
 if(!wait_mask(&RCC_CFGR,3u<<2,1u<<2))return false;
 RCC_AHB2ENR|=1u; (void)RCC_AHB2ENR;
#ifdef HIL_GPIO_INPUT_DIAGNOSTIC
 RCC_AHB2ENR|=1u<<2; (void)RCC_AHB2ENR;
 /* PC13/B1 only: input, no internal pull; board owns the bias. */
 GPIOC_MODER&=~(3u<<26);
 GPIOC_PUPDR&=~(3u<<26);
 hil_set_gpio_reader(&core,read_button);
#ifdef HIL_SCOPE_DIAGNOSTIC
#ifdef HIL_SCOPE_DC_DIAGNOSTIC
 hil_set_scope_dc_driver(&core,scope_command);
#else
 hil_set_scope_driver(&core,scope_command);
#endif
#endif
#ifdef HIL_D1_DIAGNOSTIC
 GPIOC_MODER&=~(3u<<14);
 GPIOC_PUPDR&=~(3u<<14);
 hil_set_d1_reader(&core,read_d1);
#ifdef HIL_G1_DIAGNOSTIC
 GPIOC_MODER|=3u<<12;GPIOC_PUPDR&=~(3u<<12);
 GPIOC_PUPDR=(GPIOC_PUPDR&~(3u<<14))|(2u<<14); /* PC7 weak pull-down for local loopback */
#ifdef HIL_TP02_DIAGNOSTIC
 hil_set_tp02_driver(&core,g1_pulse,g1_idle);
#else
 hil_set_g1_driver(&core,g1_pulse,g1_idle);
#endif
#endif
#endif
#ifdef HIL_DAC_DIAGNOSTIC
 hil_set_dac_driver(&core,dac_loopback);
#endif
#ifdef HIL_ADC_DIAGNOSTIC
 hil_set_adc_reader(&core,adc_vrefint);
#endif
#ifdef HIL_LED_PULSE_DIAGNOSTIC
 hil_set_led_driver(&core,led_pulse);
#endif
#ifdef HIL_PWM_DIAGNOSTIC
#ifdef HIL_PWM_CAPTURE_DIAGNOSTIC
 hil_set_pwm_capture_driver(&core,pwm_capture);
#ifdef HIL_UNIVERSAL_DIAGNOSTIC
 hil_set_pwm_driver(&core,pwm_start);
#endif
#else
 hil_set_pwm_driver(&core,pwm_start);
#endif
#endif
#endif
 RCC_APB1ENR1|=1u<<17; (void)RCC_APB1ENR1;
 RCC_APB1RSTR1|=1u<<17;RCC_APB1RSTR1&=~(1u<<17);
 RCC_CCIPR=(RCC_CCIPR&~(3u<<2))|(2u<<2); /* USART2 HSI16 */
 GPIOA_AFRL=(GPIOA_AFRL&~((15u<<8)|(15u<<12)))|(7u<<8)|(7u<<12);
 GPIOA_OTYPER&=~((1u<<2)|(1u<<3));
 GPIOA_PUPDR&=~((3u<<4)|(3u<<6));
 GPIOA_MODER=(GPIOA_MODER&~((3u<<4)|(3u<<6)))|(2u<<4)|(2u<<6);
 USART_CR1=0;USART_CR2=0;USART_CR3=0;USART_BRR=139u; /* 16 MHz / 115200, OVER8=0 */
 USART_CR1=(1u<<3)|(1u<<2)|1u;
 if(!wait_mask(&USART_ISR,(3u<<21),(3u<<21)))return false;
#ifdef HIL_BUFFER_DIAGNOSTIC
#ifndef HIL_UNIVERSAL_DIAGNOSTIC
 RCC_APB1ENR1|=1u;(void)RCC_APB1ENR1;
 RCC_APB1RSTR1|=1u;RCC_APB1RSTR1&=~1u;
 BUF_TIM2_CR1=0;BUF_TIM2_PSC=15;BUF_TIM2_ARR=0xffffffffu;
 BUF_TIM2_EGR=1;BUF_TIM2_CNT=0;BUF_TIM2_CR1=1;
#endif
 hil_set_buffer_driver(&core,buffer_command);
#ifdef HIL_UNIVERSAL_DIAGNOSTIC
 if(!hil_set_universal(&core,buffer_busy))return false;
#endif
#endif
 SYST_RVR=16000u-1u;SYST_CVR=0;SYST_CSR=7u;
 __asm volatile("cpsie i" ::: "memory");
 return true;
}
int main(void){
 hil_init(&core,isolate,0);
 if(!initialize())for(;;){}
 for(;;){
  uint32_t ms=ticks;elapsed_ms+=(uint32_t)(ms-last_ms);last_ms=ms;
  uint64_t now=elapsed_ms*1000u;
  hil_tick(&core,now);
  uint32_t status=USART_ISR;
  if(status&15u){
   USART_ICR=status&15u;
   USART_RQR=1u<<3;core.rx_len=0;core.drop=true;core.errors++;
  }else if((status&(1u<<5))&&tx_i==tx_n){
   uint8_t b=(uint8_t)USART_RDR;
   if(hil_feed(&core,b,now,&response)){
    tx_n=hil_encode(&response,tx,sizeof tx);tx_i=0;
   }
  }
  if(tx_i<tx_n&&(USART_ISR&(1u<<7)))USART_TDR=tx[tx_i++];
 }
}
