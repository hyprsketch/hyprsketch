#!/usr/bin/env bash
# Roda DENTRO do isolamento, chamado pelo hyprland.lua.
set -u

if [[ "${PREVIA_SEM_JANELA:-}" == 1 ]]; then
    # Saída virtual de tamanho fixo; a janela dentro do labwc deixa de ser usada.
    hyprctl output create headless PREVIA
    hyprctl output remove WAYLAND-1
    hyprctl dispatch 'hl.dsp.focus({ workspace = 1 })'
fi

# Sem avisos do próprio Quickshell por cima do desenho: o editor mostra os erros.
export QS_NO_RELOAD_POPUP=1 QS_DISABLE_CRASH_HANDLER=1
# O Fedora desliga os console.log do QML por padrão; a regra religa.
qs --no-color --log-times --log-rules qml.debug=true -p /shell/shell.qml > /saida/shell.log 2>&1 &
shell=$!

# Pulso: uma vez por segundo, pergunta ao shell se ele ainda responde.
# Um shell parado por laço infinito continua vivo, mas não atende o IPC.
vigiar() {
    local n=0 estado
    while sleep 1; do
        if ! kill -0 "$shell" 2>/dev/null; then estado=caiu
        elif timeout 2 qs ipc --pid "$shell" show >/dev/null 2>&1; then estado=vivo
        else estado=travado
        fi
        n=$((n + 1))
        echo "$n $estado" > /saida/pulso.tmp && mv -f /saida/pulso.tmp /saida/pulso
    done
}

# Modos de captura usados por janela.py.
case "${PREVIA_CAPTURA:-}" in
    grim)
        vigiar &
        # O mv troca o arquivo de uma vez: o editor nunca lê uma imagem pela metade.
        while grim -t ppm /saida/quadro.tmp && mv -f /saida/quadro.tmp /saida/quadro.ppm; do :; done \
            2> /saida/captura.log &
        ;;
    shm)
        vigiar &
        /previa/construido/captura /saida/quadros.shm 2> /saida/captura.log &
        ;;
esac
[[ -p /saida/ponteiro ]] && /previa/construido/ponteiro PREVIA < /saida/ponteiro 2> /saida/ponteiro.log &

[[ "${PREVIA_TESTE:-}" == 1 ]] && bash /previa/teste-interno.sh > /saida/teste.log 2>&1
wait
