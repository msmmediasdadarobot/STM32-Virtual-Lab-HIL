#!/bin/sh
# Reproducible diagnostic image - does not flash any device.
set -eu
cd "$(dirname "$0")/../firmware/HIL_L476RG"
ZIG="${ZIG:-zig}"
out="${1:-build/diagnostic}"
mkdir -p "$out"
"$ZIG" cc -target thumb-freestanding-eabi -mcpu=cortex_m4 -mfloat-abi=soft -Os \
 -ffreestanding -fno-builtin -fno-stack-protector -fdata-sections -ffunction-sections \
 -Wall -Wextra -Werror -I Diagnostic/include -I Core/Inc -nostdlib \
 -Wl,--gc-sections -Wl,-e,Reset_Handler -Wl,-T,Diagnostic/stm32l476rg.ld \
 Diagnostic/startup.S Diagnostic/main.c Diagnostic/memory.c Core/Src/hil_protocol.c Core/Src/hil_safe.c \
 -o "$out/hil_diagnostic.elf"
"$ZIG" objcopy -O binary "$out/hil_diagnostic.elf" "$out/hil_diagnostic.bin"
python3 ../../scripts/bin_to_hex.py "$out/hil_diagnostic.bin" "$out/hil_diagnostic.hex"
