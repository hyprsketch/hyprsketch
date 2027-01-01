# Progresso da prévia isolada

- [x] Etapa 0: diagnóstico (ver `DIAGNOSTICO.md`)
- [x] Etapa 1: shell de teste
- [x] Etapa 2: janela comum (aprovada em 2027-01-01)
- [x] Etapa 3: sem janela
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

## Etapa 3 (2027-01-01)

O labwc headless só serve de base. O Hyprland cria a saída virtual `PREVIA`, de 1920x1080, e remove a saída que aparecia dentro do labwc.

- Rodar: `./isolado.sh --sem-janela`
- Repetir o teste: `./testar-etapa3.sh 5`
- Captura: `capturas/etapa3.png`

Resultados, em 5 rodadas do zero, todas aprovadas (cerca de 6 s cada, incluindo as esperas do teste):

- **Captura:** 1920x1080, com a cor da barra conferida na imagem.
- **Socket do desktop:** inacessível. Lá dentro só existem os sockets criados pelo próprio isolamento.
- **Pasta pessoal:** invisível. Um arquivo falso criado nela abria fora e não existia dentro, nem por `/proc/1/root`. Só `prototipos/previa` entra, em leitura; a tentativa de escrita foi recusada.
- **Desktop:** o número de janelas não mudou durante o teste, e a notificação não chegou ao D-Bus do desktop.

Limite: o clique virtual do `wlrctl` não chegou ao botão neste modo. Hipótese, não comprovada: sem mouse permanente, o ponteiro some antes de o shell se ligar a ele. Resolver na etapa 6.
