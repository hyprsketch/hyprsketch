#!/usr/bin/env bash
# Compila o capturador e o ponteiro em construido/. Pode rodar quantas vezes quiser.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
mkdir -p construido
pasta_xml=$(pkg-config --variable=pkgdatadir wlr-protocols)/unstable
opcoes=$(pkg-config --cflags --libs wayland-client)

compilar() { # programa protocolo
    local nome=construido/$2
    wayland-scanner client-header "$pasta_xml/$2.xml" "$nome-client-protocol.h"
    wayland-scanner private-code "$pasta_xml/$2.xml" "$nome-protocol.c"
    # Só recompila o que mudou: o binário pode estar em uso por outra prévia.
    if [[ construido/$1 -nt $1.c ]]; then return; fi
    # shellcheck disable=SC2086
    gcc -O2 -Wall -Wextra -Iconstruido -o "construido/$1.novo" "$1.c" "$nome-protocol.c" $opcoes
    mv -f "construido/$1.novo" "construido/$1"
}
compilar captura wlr-screencopy-unstable-v1
compilar ponteiro wlr-virtual-pointer-unstable-v1
