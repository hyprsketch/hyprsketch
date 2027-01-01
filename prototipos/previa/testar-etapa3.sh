#!/usr/bin/env bash
# Repete a etapa 3 do zero (5 vezes por padrão) e confere isolamento e captura.
# Cria um arquivo falso na pasta pessoal para provar que ela está oculta, e o apaga no fim.
set -euo pipefail
aqui=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
base=$(mktemp -d "${TMPDIR:-/tmp}/hyprsketch-etapa3.XXXXXX")
canario=$(mktemp "$HOME/.hyprsketch-canario.XXXXXX")
trap 'rm -f -- "$canario"' EXIT
echo "arquivo falso" > "$canario"
[[ "$(cat "$canario")" == "arquivo falso" ]] || exit 1   # controle: fora do isolamento ele abre
falhas=0
for n in $(seq "${1:-5}"); do
    saida=$base/$n; mkdir "$saida"
    printf '%s\n' "$canario" "$HOME" "$HOME/.ssh" "$HOME/.config" "$HOME/.mozilla" \
        "${XDG_RUNTIME_DIR:-/run/user/$UID}" "${XDG_RUNTIME_DIR:-/run/user/$UID}/${WAYLAND_DISPLAY:-wayland-1}" \
        > "$saida/sonda-caminhos"
    # Sem WAYLAND_DISPLAY: prova que o modo sem janela não depende do desktop.
    inicio=$(date +%s%N)
    estado=0
    env -u WAYLAND_DISPLAY PREVIA_SAIDA="$saida" timeout 40 "$aqui/isolado.sh" --sem-janela --teste >/dev/null || estado=$?
    ms=$((($(date +%s%N) - inicio) / 1000000))
    tamanho=$(file -b "$saida/2-depois.png" 2>/dev/null | grep -o '[0-9]* x [0-9]*' || true)
    vazou=$(grep -c VAZOU "$saida/teste.log" || true)
    ocultos=$(grep -c '^oculto' "$saida/teste.log" || true)
    # Ponto da barra à direita e ponto do fundo: a barra tem de estar desenhada.
    cores=$(python3 -c 'import sys
from PySide6.QtGui import QImage
i = QImage(sys.argv[1]); print(i.pixelColor(1900, 24).name(), i.pixelColor(1900, 500).name())' "$saida/2-depois.png")
    # Cliques são só informativos: sem janela não há mouse permanente (etapa 6).
    cliques=$(grep -c CLIQUE "$saida/shell.log" || true)
    avisos=$(grep -c NOTIFICACAO "$saida/shell.log" || true)
    veredito=ok
    [[ $estado == 0 && $tamanho == "1920 x 1080" && $vazou == 0 && $ocultos == 21 && $cores == "#1e1e2e "* && $avisos == 1 ]] || { veredito=FALHOU; falhas=$((falhas + 1)); }
    echo "$n: $veredito saida=$estado captura='$tamanho' vazou=$vazou ocultos=$ocultos cores='$cores' cliques=$cliques notificacoes=$avisos ${ms}ms"
done
echo "Resultados em: $base"
exit "$falhas"
