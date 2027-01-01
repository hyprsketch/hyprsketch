# Progresso da prévia isolada

- [x] Etapa 0: diagnóstico (ver `DIAGNOSTICO.md`)
- [x] Etapa 1: shell de teste
- [x] Etapa 2: janela comum (aprovada em 2027-01-01)
- [x] Etapa 3: sem janela (aprovada em 2027-01-01)
- [x] Etapa 4: PySide6 (aprovada em 2027-01-01)
- [x] Etapa 5: medições (testes passaram, falta o ok do usuário)
- [x] Etapa 6: cliques (testes passaram, falta o ok do usuário)
- [x] Entrega: `RESULTADO.md` (falta o ok do usuário)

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

Limite: o clique virtual do `wlrctl` não chegou ao botão neste modo. Hipótese, não comprovada: sem mouse permanente, o ponteiro some antes de o shell se ligar a ele. Resolvido na etapa 6: o Hyprland só anuncia o mouse no primeiro evento.

## Etapa 4 (2027-01-01)

Arquivos: `janela.py` e `janela.qml` (janela), `captura.c` (captura contínua, compilada por `construir.sh`).

- Abrir: `./janela.py` (memória compartilhada) ou `./janela.py --captura grim`
- Print: `capturas/etapa4.png`

Resultados em 1920x1080, com a animação do shell rodando:

- **grim em laço:** cerca de 30 quadros novos por segundo.
- **Memória compartilhada:** 60 quadros por segundo, lidos e desenhados. É o limite da saída virtual, que roda a 60 Hz.
- **Carga:** 2 lotes de 6 janelas ao mesmo tempo, 12 de 12 sem erro nem travamento. Com essa carga, a taxa desenhada caiu para entre 31 e 60 depois do primeiro segundo.
- **Encerramento:** nenhum processo sobrou ao fechar a janela nem ao matar o editor com `kill -9`. Neste último caso sobra a pasta temporária, com cerca de 24 MB em /tmp.

Lições para o editor:

- **Não desenhar com Python na thread do Qt.** A primeira versão usava `QQuickItem.updatePaintNode` em Python. Ela travou em `grabWindow()` (4 de 6 rodadas sob carga) e dava erro de textura apagada. O `VideoOutput` do QtMultimedia resolveu os dois.
- **Não usar `mmap` no editor para ler a memória do isolamento.** Se o shell encurtasse o arquivo, o editor cairia. A leitura é por cópia, com tamanho e formato conferidos.

Não testado: outra GPU ou driver, mais de um monitor, erro no QML ou queda do shell com a janela aberta (etapa 5) e cliques (etapa 6).

## Etapas 5 e 6 (2027-01-01)

Metas, medições e limites estão em `RESULTADO.md`. Arquivos novos: `previa.py` (motor), `ponteiro.c` (mouse virtual) e `testar-etapas56.py` (testes). Os testes das etapas 2 e 3 foram repetidos depois das mudanças e passaram.
