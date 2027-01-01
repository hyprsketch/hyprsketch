#!/usr/bin/env bash
# Roda DENTRO do isolamento, chamado pelo hyprland.lua.
set -u

if [[ "${PREVIA_SEM_JANELA:-}" == 1 ]]; then
    # Saída virtual de tamanho fixo; a janela dentro do labwc deixa de ser usada.
    hyprctl output create headless PREVIA
    hyprctl output remove WAYLAND-1
    hyprctl dispatch 'hl.dsp.focus({ workspace = 1 })'
fi

# O Fedora desliga os console.log do QML por padrão; a regra religa.
qs --no-color --log-times --log-rules qml.debug=true -p /previa/shell/shell.qml > /saida/shell.log 2>&1 &

# Modos de captura usados por janela.py (etapa 4).
case "${PREVIA_CAPTURA:-}" in
    grim)
        # O mv troca o arquivo de uma vez: o editor nunca lê uma imagem pela metade.
        while grim -t ppm /saida/quadro.tmp && mv -f /saida/quadro.tmp /saida/quadro.ppm; do :; done \
            2> /saida/captura.log &
        ;;
    shm)
        /previa/construido/captura /saida/quadros.shm 2> /saida/captura.log &
        ;;
esac

[[ "${PREVIA_TESTE:-}" == 1 ]] && bash /previa/teste-interno.sh > /saida/teste.log 2>&1
wait
