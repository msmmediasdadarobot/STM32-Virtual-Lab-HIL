#!/bin/sh
set -eu
cd "$(dirname "$0")/../firmware/HIL_L476RG"
bin="$(mktemp)"
trap 'rm -f "$bin"' EXIT
cc -std=c11 -Wall -Wextra -Werror -I Core/Inc Core/Src/hil_protocol.c Core/Src/hil_safe.c tests/test_core.c -o "$bin"
"$bin"
cc -DHIL_STATUS_DIAGNOSTIC -std=c11 -Wall -Wextra -Werror -I Core/Inc Core/Src/hil_protocol.c Core/Src/hil_safe.c tests/test_core.c -o "$bin"
"$bin"
cc -std=c11 -Wall -Wextra -Werror -I Core/Inc Core/Src/hil_protocol.c Core/Src/hil_controller.c tests/test_controller.c -o "$bin"
"$bin"
cc -std=c11 -Wall -Wextra -Werror -I tests/fake_hal -I Core/Inc -I Target Core/Src/hil_protocol.c Core/Src/hil_safe.c Target/hil_uart_adapter.c tests/test_uart_adapter.c -o "$bin"
"$bin"
cc -std=c11 -Wall -Wextra -Werror -I Core/Inc Core/Src/hil_buffer.c tests/test_buffer.c -o "$bin"
"$bin"
cc -std=c11 -Wall -Wextra -Werror -I Core/Inc Core/Src/hil_scope.c tests/test_scope.c -o "$bin"
"$bin"
