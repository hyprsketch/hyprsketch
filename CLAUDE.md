# Hyprsketch

Editor visual open source, no estilo do Canva, para criar o shell do Hyprland sem programar. O usuário desenha ou arrasta elementos, e o programa gera o QML do Quickshell, as configurações e os scripts.

O público principal é o novato em Linux que nunca abriu um QML. O avançado pode editar o código gerado.

## Estado atual

A ideia está fechada e ainda não existe código. A tecnologia do editor **já foi escolhida** (veja a Decisão 1). Não crie a estrutura do projeto nem instale dependências antes de eu aprovar um plano.

Primeira tarefa:
1. Analisar o Shellcraft (github.com/tclime-sketch/Shellcraft), que tem proposta parecida.
2. Conferir na documentação atual do Quickshell como carregar e recarregar QML e como mostrar uma prévia dentro de outro programa.
3. Propor tecnologia, arquitetura e escopo da primeira versão, com prós, contras e uma recomendação.
4. Esperar minha aprovação.

**Andamento (2027-01-01):** a proposta está sendo feita em outro chat, e a análise do Shellcraft já foi feita lá. Nenhum código do editor começa antes de eu trazer o formato do projeto.

Sugestões para avaliar, ainda não decididas: SVG como formato padrão dos elementos e primeira versão só com a barra.

## Requisitos do produto

- **Plataforma:** qualquer distro Linux com Hyprland. Outros compositores estão fora do escopo. Hyprland e Quickshell já vêm instalados pelo usuário.
- **Início:** importar o shell atual ou começar em tela branca.
- **Estágios:** área de trabalho, launcher, central de notificações, menu de desligar, ociosidade e bloqueio.
- **Rascunho livre:** mouse ou caneta, com correção automática de retas e círculos.
- **Elementos prontos:** biblioteca com busca do lado esquerdo.
- **Mecânicas:** comportamentos que se arrastam para cima de um objeto. Aparência e comportamento ficam separados.
- **Reconhecimento:** compara o rabisco com a biblioteca e pergunta quando não souber. Tem modo 100% local e modo com Gemini.
- **Efeitos:** sugerir somente quando o usuário pedir.
- **Prévia:** o shell roda de verdade dentro do programa.
- **Mão dupla:** editar o código atualiza o desenho, mesmo com a prévia aberta.
- **Saída:** aplicar direto no sistema ou gerar um script de instalação com os arquivos.
- **Comunidade:** qualquer pessoa publica temas, elementos e mecânicas, com filtro de conteúdo.

## Regras que não podem ser quebradas

1. **Backup antes de alterar.** Nenhum arquivo do usuário é sobrescrito sem um `.bak` antes. Um backup existente nunca é apagado nem sobrescrito. Restaurar precisa funcionar sempre.
2. **Não mexa no meu desktop durante o desenvolvimento.** Eu uso Hyprland e Quickshell nesta máquina. Testes usam pastas temporárias, nunca meu `~/.config` real, a menos que eu peça.
3. **Nenhum segredo no repositório.** Chaves, tokens e credenciais ficam fora do código e do histórico do Git.
4. **Conteúdo da comunidade não é confiável.** Mecânicas são código de terceiros. Nada baixado roda sem validação, e o usuário precisa saber o que a mecânica acessa.
5. **O modo local não envia dados.** Sem conta Google, nenhum desenho sai da máquina.
6. **Scripts gerados são legíveis e seguros.** Não usam `sudo` sem necessidade explicada, param no primeiro erro e podem rodar duas vezes sem estragar nada.

## Partes difíceis

Planeje estas antes de escrever código que dependa delas:

- **Sincronia entre desenho e código.** Avalie um modelo intermediário do projeto como fonte da verdade, e o que acontece com o QML editado que o editor visual não entende. Código do usuário nunca pode ser perdido em silêncio.
- **Importar QML existente.** Defina o que é suportado e avise com clareza o que não for.
- **Prévia isolada.** Um erro no shell desenhado não pode derrubar o editor nem o desktop.

## Como trabalhar

- Fale comigo em português do Brasil, direto e curto. Comandos de terminal em uma linha só.
- Meu ambiente é Fedora, com terminal Kitty e shell Fish. Comandos para eu rodar precisam funcionar no Fish.
- Quickshell e Hyprland mudam rápido. Confira a versão instalada e a documentação dela antes de usar uma API ou formato de configuração.
- Para mudanças grandes, apresente o plano antes. Para mudanças pequenas, faça direto.
- Entregue em fatias que funcionam de ponta a ponta.
- Teste o que fizer, principalmente geração de QML, backup e restauração. Diga claramente o que não foi testado.
- Faça commits pequenos. Só dê push quando eu pedir.
- Avise se um pedido meu quebrar uma regra ou aumentar muito o escopo.

## Git

**Branches**
- Todo módulo novo começa em uma branch criada a partir da `main` atualizada.

**Commit a cada resposta**
- Ao fim de toda resposta que alterou arquivos, faça um commit. Se nada mudou, não crie commit vazio.
- Inclua só os arquivos que você alterou nesta tarefa. Não use `git add -A` nem `git add .`.
- Mensagem em português, curta, dizendo o que mudou. Se ainda não funciona ou não foi testado, comece com `wip:`.
- Termine a resposta com o hash e a mensagem do commit.

**Push a cada tópico fechado**
- Um tópico só fecha quando eu confirmar. Quando achar que fechou, pergunte: "Posso fechar este tópico e enviar para o GitHub?"
- Depois do meu sim, atualize o PROGRESSO.md, faça o commit final e o push da branch atual.
- Nunca faça push direto na main, merge ou push forçado sem eu pedir.

**Antes de cada commit**
- O repositório é público. Confira se não há senha, token, chave de API, arquivo `.env` ou dado pessoal. Se houver, pare e me avise.

## Decisões técnicas

Registre aqui cada decisão aprovada, com data e motivo em uma linha. Quando houver código, acrescente também os comandos de instalar, rodar e testar.

### Decisão 1: tecnologia do editor (2027-01-01)
- Python com PySide6 e interface em Qt Quick (QML). C só em peças pequenas que precisem de desempenho.
- A prévia roda em processo separado: bwrap > labwc sem tela > Hyprland isolado > Quickshell. A imagem chega por memória compartilhada, e os cliques voltam por mouse virtual.
- Tudo que vem do isolamento é não confiável: ler por cópia, sem mmap, conferindo tamanho e formato.
- Mostrar quadros com VideoOutput, nunca desenhar em Python.
- Conteúdo da comunidade nunca roda no modo com janela comum, que expõe o socket do desktop.
- Detalhes e limites: docs/previa-isolada.md
