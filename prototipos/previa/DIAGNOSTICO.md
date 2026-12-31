# Etapa 0: diagnóstico (2026-12-31)

Protótipo descartável. Não decide a tecnologia do Hyprsketch.

| Item | Versão ou situação |
|---|---|
| Hyprland | 0.57.2 |
| Quickshell | 0.3.2 (COPR lionheartp, revisão 9b0f339) |
| Qt do sistema | 6.12.1 |
| Python | 3.15.3 |
| PySide6 | 6.12.1 (instalado após o diagnóstico) |
| bwrap | 0.13.1 |
| labwc | 0.20.2, wlroots 0.20.3 (instalado após o diagnóstico) |
| grim | 1.5.0 |
| gcc | 16.2.1 |
| wayland-scanner | 1.26.0 (instalado após o diagnóstico) |
| wayland-protocols | 1.50 (instalado após o diagnóstico) |
| qmllint-qt6 | instalado após o diagnóstico |
| notify-send | libnotify 0.8.9 |
| dbus-run-session | presente |
| GPU | `/dev/dri/renderD128`, com leitura e escrita |

Pacotes que faltavam:

`sudo dnf install python3-pyside6 labwc wayland-devel wayland-protocols-devel wlr-protocols-devel qt6-qtdeclarative-devel`
