#!/bin/sh
# Reproducible diagnostic image - does not flash any device.
set -eu
cd "$(dirname "$0")/../firmware/HIL_L476RG"
ZIG="${ZIG:-zig}"
out="${1:-build/diagnostic}"
mkdir -p "$out"
case "${HIL_GPIO_INPUT:-0}" in
 0) variant= ;;
 1) variant=-DHIL_GPIO_INPUT_DIAGNOSTIC ;;
 2) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_LED_PULSE_DIAGNOSTIC" ;;
 3) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_PWM_DIAGNOSTIC" ;;
 4) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_ADC_DIAGNOSTIC" ;;
 5) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_DAC_DIAGNOSTIC" ;;
 6) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_D1_DIAGNOSTIC" ;;
 7) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_D1_DIAGNOSTIC -DHIL_G1_DIAGNOSTIC" ;;
 8) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_D1_DIAGNOSTIC -DHIL_G1_DIAGNOSTIC -DHIL_TP02_DIAGNOSTIC" ;;
 9) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_D1_DIAGNOSTIC -DHIL_BUFFER_DIAGNOSTIC" ;;
 10) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_PWM_DIAGNOSTIC -DHIL_PWM_CAPTURE_DIAGNOSTIC" ;;
 11) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_SCOPE_DIAGNOSTIC" ;;
 12) variant="-DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_SCOPE_DIAGNOSTIC -DHIL_SCOPE_DC_DIAGNOSTIC" ;;
 13) variant="-DHIL_UNIVERSAL_DIAGNOSTIC -DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_D1_DIAGNOSTIC -DHIL_G1_DIAGNOSTIC -DHIL_TP02_DIAGNOSTIC -DHIL_LED_PULSE_DIAGNOSTIC -DHIL_PWM_DIAGNOSTIC -DHIL_PWM_CAPTURE_DIAGNOSTIC -DHIL_SCOPE_DIAGNOSTIC -DHIL_SCOPE_DC_DIAGNOSTIC -DHIL_BUFFER_DIAGNOSTIC" ;;
 14) variant="-DHIL_STATUS_DIAGNOSTIC -DHIL_UNIVERSAL_DIAGNOSTIC -DHIL_GPIO_INPUT_DIAGNOSTIC -DHIL_D1_DIAGNOSTIC -DHIL_G1_DIAGNOSTIC -DHIL_TP02_DIAGNOSTIC -DHIL_LED_PULSE_DIAGNOSTIC -DHIL_PWM_DIAGNOSTIC -DHIL_PWM_CAPTURE_DIAGNOSTIC -DHIL_SCOPE_DIAGNOSTIC -DHIL_SCOPE_DC_DIAGNOSTIC -DHIL_BUFFER_DIAGNOSTIC" ;;
 *) echo "HIL_GPIO_INPUT must be 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13 or 14" >&2; exit 1 ;;
esac
"$ZIG" cc -target thumb-freestanding-eabi -mcpu=cortex_m4 -mfloat-abi=soft -Os \
 -ffreestanding -fno-builtin -fno-stack-protector -fdata-sections -ffunction-sections \
 -Wall -Wextra -Werror $variant -I Diagnostic/include -I Core/Inc -nostdlib \
 -Wl,--gc-sections -Wl,-e,Reset_Handler -Wl,-T,Diagnostic/stm32l476rg.ld \
 Diagnostic/startup.S Diagnostic/main.c Diagnostic/memory.c Core/Src/hil_protocol.c Core/Src/hil_safe.c Core/Src/hil_buffer.c Core/Src/hil_scope.c \
 -o "$out/hil_diagnostic.elf"
"$ZIG" objcopy -O binary "$out/hil_diagnostic.elf" "$out/hil_diagnostic.bin"
python3 ../../scripts/bin_to_hex.py "$out/hil_diagnostic.bin" "$out/hil_diagnostic.hex"
