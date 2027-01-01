#!/usr/bin/env bash
# Roda DENTRO do isolamento, chamado pelo inicio.sh quando PREVIA_TESTE=1.
# Todos os comandos abaixo falam só com o Hyprland isolado.
set -u

echo "== ambiente"
env | sort
echo "== /dev/dri"; ls /dev/dri
echo "== rede"; ls /sys/class/net 2>/dev/null; cat /proc/net/dev
echo "== pastas pessoais visíveis"; ls -A /home 2>&1
echo "== sockets visíveis"; find / -xdev \( -path /proc -o -path /sys -o -path /usr \) -prune -o -type s -print 2>/dev/null; find /run /tmp -type s 2>/dev/null
echo "== sockets na rede isolada"; awk 'NR>1 && $8 {print $8}' /proc/net/unix | sort -u
# /saida/sonda-caminhos traz caminhos do desktop; aqui só se testa se existem ou abrem.
if [[ -f /saida/sonda-caminhos ]]; then
    echo "== caminhos do desktop"
    while read -r caminho; do
        for raiz in "" /proc/1/root /proc/self/root; do
            if [[ -e "$raiz$caminho" ]]; then echo "VAZOU $raiz$caminho"; else echo "oculto $raiz$caminho"; fi
        done
    done < /saida/sonda-caminhos
    echo "== escrita no projeto"; touch /previa/nao-deveria 2>&1 && echo "VAZOU escrita"
fi
echo "== processos visíveis"; for p in /proc/[0-9]*; do echo "${p#/proc/} $(tr '\0' ' ' < "$p/cmdline")"; done

for _ in $(seq 50); do
    hyprctl layers | grep -q quickshell && break
    sleep 0.2
done
sleep 1
echo "== versão";     hyprctl version | head -1
echo "== erros de configuração"; hyprctl configerrors
echo "== monitores";  hyprctl monitors
echo "== camadas";    hyprctl layers
echo "== workspaces"; hyprctl workspaces

grim /saida/1-antes.png
# Posiciona pelo Hyprland isolado; o wlrctl só aperta o botão virtual.
mover() { hyprctl dispatch "hl.dsp.cursor.move({ x = $1, y = $2 })"; }
mover "${BOTAO_X:-385}" 20; mover "${BOTAO_X:-385}" 24
echo "== cursor e cliques (o mouse real sobre a janela também move este cursor)"
hyprctl cursorpos
for n in 1 2; do
    mover "${BOTAO_X:-385}" 24; echo "clique $n em $(hyprctl cursorpos), $(date +%T.%N)"
    wlrctl pointer click; sleep 0.3
done
notify-send "PREVIA-ISOLADA" "so aqui dentro"; echo "notify-send saiu com $?"
sleep 1
grim /saida/2-depois.png
echo "== workspaces vistos pelo Quickshell"
cat > /tmp/sonda.qml <<'QML'
import QtQuick
import Quickshell
import Quickshell.Hyprland
ShellRoot {
    Connections {
        target: Hyprland
        function onFocusedWorkspaceChanged() { console.log("WORKSPACE", Hyprland.focusedWorkspace?.id); }
    }
}
QML
timeout 2.5 qs --no-color --log-rules qml.debug=true -p /tmp/sonda.qml & sonda=$!
sleep 1.2; hyprctl dispatch 'hl.dsp.focus({ workspace = 3 })'
wait "$sonda"
echo "== fim"
hyprctl dispatch 'hl.dsp.exit()'
