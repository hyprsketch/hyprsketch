# Progresso da prévia isolada

- [x] Etapa 0: diagnóstico (ver `DIAGNOSTICO.md`)
- [x] Etapa 1: shell de teste
- [x] Etapa 2: janela comum (aprovada em 2027-01-01)
- [ ] Etapa 3: sem janela
- [ ] Etapa 4: PySide6
- [ ] Etapa 5: medições
- [ ] Etapa 6: cliques (opcional)
- [ ] Entrega: `RESULTADO.md`

## Etapa 1 (2027-01-01)

`qmllint-qt6` saiu com 0. O aviso "PanelWindow is not creatable" é falso positivo: a barra abriu na etapa 2.

## Etapa 2 (2027-01-01)

Arquivos: `isolado.sh` (lançador), `hypr/hyprland.lua` (configuração) e `teste-interno.sh` (teste que roda dentro do isolamento).

- Abrir a janela: `./isolado.sh`
- Teste automático: `./isolado.sh --teste`

Resultados:

- **Barra:** aparece na captura feita dentro do isolamento.
- **Notificação:** chegou ao shell isolado. Um monitor no D-Bus do desktop não a viu, e viu a chamada de controle.
- **Clique:** com ponteiro virtual, 2 cliques enviados e 2 recebidos em 3 de 4 rodadas com o teste corrigido. Em uma rodada nenhum chegou: o cursor saiu do lugar durante o teste, provavelmente pelo mouse real sobre a janela. Com o mouse real, o contador subiu em todos os cliques (confirmado pelo usuário).
- **Workspaces:** o Quickshell percebeu a troca do workspace 1 para o 3.
- **Isolamento:** sem `/home`, só a interface de rede `lo`, só `renderD128` em `/dev/dri`, D-Bus próprio.
- **Desktop:** Hyprland e Quickshell continuaram com os mesmos PIDs, e nenhum processo do teste sobrou.

Observações:

- O Fedora desliga o `console.log` do QML por padrão. O lançador religa com `--log-rules qml.debug=true`.
- O socket Wayland do desktop entra no isolamento nesta etapa. Por ele, um shell malicioso poderia alcançar o desktop. Não usar este modo com conteúdo da comunidade.
- O Hyprland avisa que foi iniciado sem `start-hyprland`. Não atrapalhou o teste.
