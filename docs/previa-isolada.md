# Resultado: prévia isolada (2027-01-01)

> Os scripts e as capturas citados aqui não estão na `main`. Eles ficam em `prototipos/previa/`, na branch `teste/previa-isolada`.

## Conclusão

**Funciona.** Um editor em PySide6 consegue mostrar, na própria janela, um shell Quickshell real rodando em um Hyprland isolado. Todas as metas foram atingidas nesta máquina, inclusive a etapa opcional de cliques.

Isto é um protótipo descartável. Ele mostra que o caminho é viável, mas não escolhe a tecnologia do Hyprsketch.

## Como funciona

1. O `bwrap` cria um ambiente sem rede, sem a pasta pessoal e sem o socket Wayland do desktop.
2. Dentro dele, o labwc roda sem tela e serve só de base para o Hyprland.
3. O Hyprland desenha em uma saída virtual de 1920x1080, e o Quickshell roda nele.
4. Um capturador copia cada quadro novo para memória compartilhada, e a janela mostra.
5. Os cliques na imagem voltam por um mouse virtual preso a essa saída.
6. Um vigia pergunta ao shell, uma vez por segundo, se ele ainda responde.

## Metas x medido

| Meta | Medido | Situação |
|---|---|---|
| 30 ou mais quadros novos por segundo em 1080p | 60 (mediana em 5 min; menor valor 57) | Passou |
| Salvar QML muda a imagem em menos de 1 s (mediana) | 49 ms em 10 de 10; pior caso 52 ms | Passou |
| Erro de sintaxe: imagem boa continua e o erro aparece | Sim, com arquivo, linha e coluna | Passou |
| Laço infinito: editor responde e percebe | Percebido em 6 s; maior pausa do editor 5 ms | Passou |
| Laço infinito: consegue reiniciar | Volta em 1,5 s depois de salvar a correção | Passou |
| Queda do shell | Volta sozinho em 2,0 s | Passou |
| Queda do Hyprland isolado | Volta sozinho em 0,5 s | Passou |
| Desktop intacto | Hyprland e Quickshell do usuário com os mesmos processos | Passou |
| Nenhum processo sobra ao fechar | Nenhum, nem com `kill -9` no editor | Passou |
| Memória não cresce em 5 min | Estável (abaixo) | Passou |
| Limpar sobras de uma queda | Apaga só as deste programa e fora de uso | Passou |
| Cliques na imagem (opcional) | 13 de 13 rodadas, 7 pontos cada, desvio de 0 px | Passou |

O tempo de recarga vai do salvamento até o editor receber o quadro novo. A exibição na tela soma até um quadro do monitor.

### Consumo em 5 minutos, com animação contínua

| | CPU (de um núcleo) | GPU | Memória no início e no fim | VRAM |
|---|---|---|---|---|
| Editor | 19,9% | 2,9% | 104 e 103 MB | 73 MB |
| Isolamento | 15,5% | 5,4% | 228 e 225 MB | cerca de 160 MB |

- Máquina: Ryzen 5 5600GT, Radeon Navi 44 (RX 9050 / 9060 XT), 32 GB de memória.
- A captura só copia quando a tela muda. Um shell parado deve gastar menos, mas isso não foi medido.
- Em pelo menos um segundo da medição, a janela não desenhou nenhum quadro, embora a captura seguisse normal. Provavelmente ela estava fora da vista, mas isso não foi confirmado.

## Isolamento

Conferido em 5 de 5 rodadas do zero:

- A pasta pessoal não existe lá dentro. O teste usou um arquivo falso, sem abrir arquivos reais.
- O socket Wayland e o D-Bus do desktop são inacessíveis, e não há rede.
- As pastas do protótipo e do shell entram só para leitura.
- Da GPU entra só o nó de renderização.

Limites conhecidos:

- **Não há limite de CPU, memória ou disco.** Um shell malicioso pode consumir a máquina ou encher `/tmp` com o log.
- **O shell usa o driver da GPU e o kernel reais.** Uma falha neles pode permitir escapar ou travar a placa.
- **O modo com janela comum (etapa 2) expõe o socket do desktop.** Ele serve só para teste e não deve receber conteúdo da comunidade.
- **O isolamento vale para a prévia, não para o tema instalado.** Depois de aplicado, o shell roda com acesso total. A validação do conteúdo da comunidade continua necessária.

## Falhas encontradas e lições

- **Desenhar quadros com Python na thread do Qt travava a janela.** O `VideoOutput` do QtMultimedia resolveu.
- **Ler a memória do isolamento com `mmap` é perigoso.** Se o arquivo for encurtado lá dentro, o editor cai. A leitura é por cópia, com tamanho e formato conferidos.
- **O primeiro clique se perdia.** O Hyprland só anuncia o mouse no primeiro evento, e o shell perdia a posição. Um movimento inicial resolveu, na terceira tentativa.
- **Duas saídas na mesma posição geram um aviso do Hyprland por cima do shell.** A saída provisória agora fica ao lado.
- **Reiniciar sem limite viraria um laço.** Após 3 reinícios seguidos, a prévia espera uma correção no arquivo ou o botão Reiniciar.
- **O Fedora esconde o `console.log` do QML.** Uma regra de log do Quickshell o religa.

## Pacotes para o usuário final

Hyprland e Quickshell já são requisito do produto. Nomes conferidos só no Fedora:

| Pacote | Para quê |
|---|---|
| `bubblewrap` | isolamento |
| `dbus-daemon` | D-Bus separado |
| `labwc` | base sem tela |
| `python3-pyside6` | janela do editor |
| `qt6-qtmultimedia` | mostrar os quadros |
| `grim` | captura simples; o lançador ainda o exige |

`sudo dnf install bubblewrap dbus-daemon labwc python3-pyside6 qt6-qtmultimedia grim`

O protótipo também compila dois programas pequenos em C, o que exige `gcc`, `pkgconf-pkg-config`, `wayland-devel` e `wlr-protocols-devel`. No produto, eles podem ir prontos no pacote, e o usuário não precisaria disso.

Só para os testes: `wlrctl`, `libnotify` e `qt6-qtdeclarative-devel`.

## O que não foi testado

- Outras placas de vídeo: NVIDIA, Intel e AMD mais antigas. Com mais de uma GPU, a escolha é manual, por `PREVIA_GPU`.
- Outras distros, e sistemas que bloqueiam o isolamento sem root usado pelo `bwrap`.
- Outras versões do Hyprland e do Quickshell. Só 0.57.2 e 0.3.2.
- Shells reais e complexos, com imagens, fontes próprias, áudio, rede, bandeja, bateria ou bloqueio de tela. Sem acesso ao sistema, parte deles precisará de dados simulados.
- Teclado e arrastar na prévia. Os cliques foram testados com eventos enviados à janela, não com a mão.
- Outras resoluções, escala diferente de 1 e mais de um monitor virtual.
- Consumo com shell parado e uso por mais de 5 minutos.
- Shell malicioso de verdade tentando escapar ou esgotar a máquina.

## Como repetir

- Abrir a janela: `./janela.py`
- Etapa 3: `./testar-etapa3.sh 5`
- Etapas 5 e 6: `./testar-etapas56.py recarga`, trocando `recarga` por `falhas`, `ponteiro`, `sobras` ou `medir`

Imagens: `capturas/etapa3.png` e `capturas/etapa4.png`.

O Shellcraft serviu de referência para a saída virtual sobre uma base sem tela e para a captura em memória compartilhada. Nenhum arquivo dele foi copiado.
