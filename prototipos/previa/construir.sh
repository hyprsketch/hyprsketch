#!/usr/bin/env bash
# Compila o capturador em construido/. Pode rodar quantas vezes quiser.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
mkdir -p construido
xml=$(pkg-config --variable=pkgdatadir wlr-protocols)/unstable/wlr-screencopy-unstable-v1.xml
nome=construido/wlr-screencopy-unstable-v1
wayland-scanner client-header "$xml" "$nome-client-protocol.h"
wayland-scanner private-code "$xml" "$nome-protocol.c"
# shellcheck disable=SC2046
gcc -O2 -Wall -Wextra -Iconstruido -o construido/captura captura.c "$nome-protocol.c" \
    $(pkg-config --cflags --libs wayland-client)
