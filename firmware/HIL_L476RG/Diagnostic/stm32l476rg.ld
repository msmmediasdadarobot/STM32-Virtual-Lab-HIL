ENTRY(Reset_Handler)
MEMORY {
  FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 1024K
  SRAM (rwx) : ORIGIN = 0x20000000, LENGTH = 96K
}
_estack = ORIGIN(SRAM) + LENGTH(SRAM);
SECTIONS {
 .isr_vector : ALIGN(512) { KEEP(*(.isr_vector)) } > FLASH
 .text : ALIGN(4) { *(.text*) *(.rodata*) . = ALIGN(4); } > FLASH
 .ARM.exidx : { *(.ARM.exidx*) } > FLASH
 .data : ALIGN(4) {
   _sdata = .; *(.data*) . = ALIGN(4); _edata = .;
 } > SRAM AT>FLASH
 _sidata = LOADADDR(.data);
 .bss (NOLOAD) : ALIGN(4) {
   _sbss = .; *(.bss*) *(COMMON) . = ALIGN(4); _ebss = .;
 } > SRAM
 /DISCARD/ : { *(.comment) *(.note*) }
 ASSERT(_ebss < _estack - 8192, "insufficient stack reservation")
}
