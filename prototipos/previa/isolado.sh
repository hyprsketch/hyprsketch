#!/usr/bin/env bash
# Abre um Hyprland isolado com o shell de teste.
# Uso: ./isolado.sh [--sem-janela] [--teste]
#   sem opções     etapa 2: abre uma janela comum no desktop
#   --sem-janela   etapa 3: 1920x1080 em memória, sem acesso ao desktop
#   --teste        roda teste-interno.sh lá dentro e fecha sozinho
# Variáveis: PREVIA_SAIDA (pasta de logs e quadros), PREVIA_CAPTURA (grim ou shm),
#            PREVIA_SHELL (pasta com shell.qml), PREVIA_GPU (nó de renderização)
set -euo pipefail

aqui=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
teste=0
janela=1
for opcao in "$@"; do
    case "$opcao" in
        --teste) teste=1 ;;
        --sem-janela) janela=0 ;;
        *) echo "Opção desconhecida: $opcao" >&2; exit 2 ;;
    esac
done

for programa in bwrap dbus-run-session Hyprland qs labwc grim; do
    command -v "$programa" >/dev/null || { echo "Falta o programa: $programa" >&2; exit 1; }
done

# Só o nó de renderização entra; o card* (controle de monitores) fica de fora.
gpu=${PREVIA_GPU:-/dev/dri/renderD128}
[[ -r "$gpu" && -w "$gpu" ]] || { echo "Sem acesso à GPU: $gpu" >&2; exit 1; }

# Única pasta gravável que sobrevive: logs e capturas.
saida=${PREVIA_SAIDA:-$(mktemp -d "${TMPDIR:-/tmp}/hyprsketch-previa.XXXXXX")}
echo "Logs em: $saida"

shell=${PREVIA_SHELL:-$aqui/shell}
[[ -f "$shell/shell.qml" ]] || { echo "Não achei shell.qml em: $shell" >&2; exit 1; }

argumentos=(
    --unshare-all --die-with-parent --new-session --clearenv
    --ro-bind /usr /usr
    --symlink usr/bin /bin --symlink usr/sbin /sbin
    --symlink usr/lib /lib --symlink usr/lib64 /lib64
    --proc /proc --dev /dev --dev-bind "$gpu" "$gpu"
    # O Mesa lê daqui o modelo da GPU.
    --ro-bind /sys/dev/char /sys/dev/char --ro-bind /sys/devices /sys/devices
    --tmpfs /tmp --dir /var
    --perms 0700 --dir /run/previa
    --perms 0700 --dir /casa
    --ro-bind "$aqui" /previa
    --ro-bind "$shell" /shell
    --bind "$saida" /saida
    --chdir /casa
    --setenv PATH /usr/bin
    --setenv HOME /casa
    --setenv XDG_RUNTIME_DIR /run/previa
    --setenv XDG_CONFIG_HOME /casa/.config
    --setenv XDG_CACHE_HOME /casa/.cache
    --setenv XDG_DATA_HOME /casa/.local/share
    --setenv XDG_STATE_HOME /casa/.local/state
    --setenv XDG_CURRENT_DESKTOP Hyprland
    --setenv LANG "${LANG:-C.UTF-8}"
    --setenv HYPRLAND_NO_SD_NOTIFY 1
    --setenv HYPRLAND_NO_SD_VARS 1
    --setenv HYPRLAND_NO_RT 1
    --setenv PREVIA_TESTE "$teste"
    --setenv PREVIA_CAPTURA "${PREVIA_CAPTURA:-}"
)
# De /etc entra só o necessário para bibliotecas, fontes, GPU, D-Bus e relógio.
for item in ld.so.cache alternatives fonts glvnd vulkan dbus-1 localtime passwd group; do
    [[ -e "/etc/$item" ]] && argumentos+=(--ro-bind "/etc/$item" "/etc/$item")
done

hyprland=(Hyprland --config /previa/hypr/hyprland.lua)
if ((janela)); then
    # Só aqui o socket do desktop entra no isolamento.
    : "${WAYLAND_DISPLAY:?Rode dentro de uma sessão Wayland}"
    case "$WAYLAND_DISPLAY" in
        /*) socket_desktop=$WAYLAND_DISPLAY ;;
        *)  socket_desktop=${XDG_RUNTIME_DIR:?}/$WAYLAND_DISPLAY ;;
    esac
    [[ -S "$socket_desktop" ]] || { echo "Socket Wayland não encontrado: $socket_desktop" >&2; exit 1; }
    argumentos+=(--ro-bind "$socket_desktop" /run/wayland-desktop
                 --setenv WAYLAND_DISPLAY /run/wayland-desktop)
    comando=("${hyprland[@]}")
else
    # O labwc só empresta uma base Wayland; quem desenha o shell é o Hyprland.
    argumentos+=(--setenv WLR_BACKENDS headless --setenv PREVIA_SEM_JANELA 1
                 --setenv PREVIA_MODO 1920x1080@60)
    comando=(labwc -S "${hyprland[*]}")
fi

# exec: o PID deste script passa a ser o do bwrap. Encerrá-lo encerra tudo lá dentro.
exec bwrap "${argumentos[@]}" -- dbus-run-session -- "${comando[@]}" \
    > "$saida/hyprland.log" 2>&1
