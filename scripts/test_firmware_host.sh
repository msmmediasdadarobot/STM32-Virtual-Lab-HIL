#!/bin/sh
set -eu
cd "$(dirname "$0")/../firmware/HIL_L476RG"
bin="$(mktemp)"
trap 'rm -f "$bin"' EXIT
cc -std=c11 -Wall -Wextra -Werror -I Core/Inc Core/Src/hil_protocol.c Core/Src/hil_safe.c tests/test_core.c -o "$bin"
"$bin"
