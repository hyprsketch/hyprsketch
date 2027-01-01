# Plano: prévia isolada

Objetivo: descobrir se um editor em PySide6 consegue mostrar, na própria janela, um shell Quickshell real rodando em um Hyprland isolado.

## Regras

- Trabalhar só em `prototipos/previa/`.
- Não alterar `~/.config`.
- Não recarregar nem encerrar meu Hyprland ou Quickshell.
- Encerrar só processos que você iniciou, pelo PID.
- Rodar `hyprctl` só dentro do isolamento.
- Não instalar pacotes sem pedir.
- Parar ao fim de cada etapa e esperar meu ok.

## Etapas

- **Etapa 0, diagnóstico:** feita.
- **Etapa 1, shell de teste:** validar a sintaxe do `shell.qml` sem rodar no meu desktop.
- **Etapa 2, janela comum:** Hyprland isolado com configuração Lua própria, dentro de `bwrap` e `dbus-run-session`. HOME, XDG e D-Bus próprios, sem rede, só o nó de renderização da GPU, sem herdar `HYPRLAND_INSTANCE_SIGNATURE` nem `DBUS_SESSION_BUS_ADDRESS`. O socket Wayland do meu desktop entra só nesta etapa. Passa se a barra aparece, o botão responde ao mouse e a notificação de teste não aparece no meu desktop.
- **Etapa 3, sem janela:** o mesmo Hyprland isolado em 1920x1080, com o labwc headless só como base. Passa se o `grim`, rodando dentro do isolamento, captura a barra e nada abre no meu desktop.
- **Etapa 4, PySide6:** mostrar essa imagem em uma janela Qt Quick, primeiro com `grim` em laço, depois com captura contínua por memória compartilhada.
- **Etapa 5, medições:** 30 ou mais quadros novos por segundo em 1080p; salvar o QML atualiza a imagem em menos de 1 s; erro no QML ou queda do shell não afeta o editor nem o desktop; fechar o editor não deixa processos sobrando.
- **Etapa 6, opcional:** enviar cliques da janela para o Hyprland isolado.
- **Entrega:** `RESULTADO.md` com metas x medido, falhas, pacotes necessários e conclusão.

## Referência

github.com/tclime-sketch/Shellcraft, arquivos `src/shellcraft/caelestia_preview.py`, `src/shellcraft/caelestia_scene.py` e `packaging/caelestia-capture.c`. Se copiar trecho, manter o aviso da licença MIT. Não copiar das pastas `upstream/` e `Caelestia/`.
