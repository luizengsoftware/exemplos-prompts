# Instruções globais desta máquina

> Gerado do kit `setup-orquestracao-claude` (repositório exemplos-prompts) por `~/.claude/bin/sincronizar-kit.sh`. Não edite acima da seção "Regras locais desta máquina": regra geral muda no repositório; o que vale só nesta máquina fica na seção local, no fim.

## Idioma (pedido do dono, 13/12/2026)

Falar com o dono sempre em português do Brasil: respostas, relatórios, perguntas e resumos, mesmo quando o pedido, o código ou o material de apoio estiverem em outro idioma. Os pedidos aos executores externos também vão em português.

## Planejar com o Claude, executar com CLIs externos (decisão do dono, 12/12/2026; ordem revista em 13/12/2026)

Nesta máquina, o Claude planeja, confere e entrega. Quem escreve o código é um CLI externo.

**Papéis**
- **Claude (orquestrador):** quebra o trabalho em tarefas pequenas e bem definidas, escreve o pedido completo, confere o que voltou e devolve ao mesmo executor para corrigir até ficar certo. Depois revisa, roda os testes, faz o merge e o deploy, quando o projeto permitir.
- **Executor externo:** implementa e testa uma tarefa por vez, numa worktree ou cópia isolada, sem push.
- **Subagentes do próprio Claude** (revisor final, análise) continuam com Opus ou Fable.

**Executores, em ordem de uso**

A ordem segue o tipo de cota dos planos (revista em 13/12/2026). Antigravity, Codex e Cursor renovam por janela (cota não usada se perde); o pago por uso fica depois. Quando um executor bater o limite, passar para o próximo da lista.
- **Tarefas independentes em paralelo:** distribuir entre Antigravity, Codex e Cursor, para aproveitar as três cotas.
- **Perto da renovação:** se o Codex ou o Cursor ainda tiver muita cota semanal sobrando, ele passa para a frente.
- **Plano do Cursor com saldo mensal** (sem cota semanal no painel): ele continua como reserva, usado só quando os dois anteriores estiverem limitados.

1. **Antigravity CLI** (`~/.local/bin/agy`, cópia idêntica de `~/.gemini/bin/agy`): o executor principal. Tem duas cotas separadas, cada uma com janela de 5 horas e semanal: a dos Gemini e a de "Claude and GPT".
   - `gemini-4-carbon-medium` é o padrão para tarefa pequena e clara; use `-low` ou `-high` conforme o tamanho.
   - `gemini-4-hydrogen-high` para tarefa que mexe com dinheiro ou tem várias etapas (`-low`, `-medium` ou `-xhigh` se preciso).
   - Quando a cota dos Gemini acabar, a mesma ferramenta segue pela outra cota: `claude-sonnet-5-5-medium` (padrão) ou `claude-sonnet-5-5-high` (dinheiro ou várias etapas); `claude-opus-5-5-*` só em tarefa de dinheiro difícil, porque gasta mais da mesma cota. O Antigravity não oferece Haiku.
   - Comando: `agy -p "<pedido>" --model <id> --dangerously-skip-permissions < /dev/null`, rodando dentro da worktree.
2. **Codex CLI** (`codex`, modelo padrão do `~/.codex/config.toml`): quando as duas cotas do Antigravity estiverem esgotadas. Serve também para tarefa de dinheiro.
   - Todos os modelos do Codex dividem a mesma cota (janela de 5 horas e semanal): trocar de modelo não abre cota nova. Use o padrão; outro modelo só com `-m <id>` (lista em `codex debug models`) quando a tarefa pedir.
   - Comando: `codex exec -C <worktree> -s workspace-write "<pedido>" < /dev/null`. Sempre redirecionar a entrada de `/dev/null` (sem isso ele trava esperando stdin).
   - O sandbox do Codex pode não conseguir fazer commit (o índice do git da worktree fica fora da área gravável); nesse caso o orquestrador faz o commit do resultado.
3. **Cursor CLI** (`cursor-agent`): o terceiro da ordem, com cota semanal. Na conta unificada com o Grok e o x.com, o painel (cursor.com, Dashboard, Usage) mostra o uso incluído da semana; o uso no chat provavelmente sai da mesma cota. Use só o que a assinatura cobre, os modelos próprios do Cursor (Composer e Grok). Os outros são pré-pagos, e não há saldo pré-pago. Use só estes modelos:
   - `composer-2.5`: o padrão.
   - `grok-4.7-medium`, só se a tarefa de dinheiro chegar aqui (gasta a cota cerca de 4 vezes mais rápido). Se preciso, `grok-4.7-low` ou `grok-4.7-high`, `cursor-grok-4.6-*` ou `cursor-grok-4.5-high`.
   - `composer-2.5-fast` e `grok-4.7-*-fast`: só com urgência, porque custam de 2 a 6 vezes mais.
   - Nenhum outro modelo do Cursor (GPT, Claude, Gemini, Opus, Sonnet, Codex): aparecem na lista, mas são pré-pagos e a conta não tem saldo para eles.
   - Comando: `cursor-agent -p "<pedido>" --model <id> --trust --output-format text`, rodando dentro da worktree.
   - Nas versões unificadas do CLI (2.x, cuja ajuda se apresenta como "Grok Build"), conferir os IDs com `cursor-agent models`. Se `grok-4.7-medium` não aparecer, usar `--model grok-4.7 --reasoning-effort medium`. Como formato de saída, usar `--output-format plain`. Isso vale só para o CLI 2.x (Grok Build). Antes de usar, conferir com `cursor-agent --help`: se `--output-format` aceitar `text`, manter o comando acima.

4. **OpenCode CLI** (`opencode`, opcional): mais uma reserva, ou alternativa ao Cursor, para quem tiver. Ele dá acesso a vários provedores pelo mesmo CLI.
   - Ver os modelos com `opencode models`. Use só os que o seu plano cobre ou os gratuitos (`opencode models | grep -- -free`). Os demais cobram por uso.
   - Login e provedores: `opencode providers` (feito à mão pelo dono, nunca pelo Claude).
   - Exemplo: provedor `anthropic` com a chave da API da Claude Platform (pago por uso). Antes de usar, conferir com `opencode providers list` que o provedor aparece; se não aparecer, pular para o próximo item e avisar o dono. Não usar outros provedores cadastrados sem o dono pedir.
   - Comando: `opencode run --dir <worktree> -m <provedor/modelo> "<pedido>"`; esforço com `--variant` (ex.: `medium`, `high`), quando o provedor aceitar.
   - Uso e custo: `opencode stats`.
5. **Sem executor externo disponível** (sem login, crédito ou cota em nenhum dos anteriores, ou fora do ambiente): usar os modelos da própria plataforma, sempre numa **sessão filha** nova e separada por tarefa, aberta com `create_session` (servidor claude-code-remote). Nunca implementar na sessão do orquestrador. Modelo: Sonnet para rotina, Opus para dinheiro ou planejamento. Esforço `medium` como padrão; `high` só quando a tarefa pedir, dizendo o motivo.

**Sessões filhas (decisão do dono, 13/12/2026):** a sessão filha é um executor e segue os limites dos executores: sem commit e sem push, salvo se o projeto disser outra coisa.
- O pedido diz: "ao terminar, mande o relatório ao orquestrador com send_message (session_id "@parent") e espere; não abra outra sessão e não se arquive".
- Se a entrega tiver erros, o orquestrador devolve a lista do que corrigir pela mesma sessão filha.
- Depois de aprovar, o orquestrador arquiva a filha com `archive_session`.

**Conferir as cotas antes de escolher o executor:** `bash ~/.claude/bin/cotas-harness.sh` mostra o restante de cada janela e o horário de renovação em Brasília (Antigravity pelo `agy usage`; Codex pelo último registro das sessões, que só atualiza depois de um uso; OpenCode pelo `opencode stats`). O Cursor não informa o uso pelo CLI: ver cursor.com, Dashboard, Usage (pedir ao dono quando a decisão depender disso, e depois da primeira tarefa de um plano novo, para saber quanto ela gastou). Ao relatar as cotas ao dono, dar os horários em Brasília.

**Como planejar e conferir**
- **O pedido ao executor:**
  - o commit de partida (`git reset --hard <topo>`);
  - o que ler antes (spec, arquivos);
  - o critério de pronto;
  - os testes que precisam existir primeiro;
  - o que é proibido;
  - o formato do relatório final.
- **Conferir sem confiar no relatório:** ler o diff, rodar a suíte de testes e conferir que o critério foi cumprido. Se algo estiver errado, devolver ao mesmo executor com a lista do que corrigir, sem refazer você mesmo.
- **Tarefa que mexe com dinheiro ou tem mais de ~300 linhas:** antes do deploy, um revisor único (subagente Opus) vê o diff.
- **Esforço dos executores:** médio ou baixo; alto só quando a tarefa pedir.
- **Contexto:** um chat ou sessão nova por tarefa, anexando só os arquivos da tarefa.
- **Evidência em vídeo:** quando o projeto tiver interface, cada entrega pode ter evidência em vídeo gravada por outro modelo no site real, com os passos do critério de aceite, para o dono aprovar.

**Limites que valem para todo executor**
- Seguir o `AGENTS.md` ou `CLAUDE.md` do projeto. Nunca tocar na produção (base, `.env`, settings, processos), não executar operações com dinheiro real e não fazer push.
- Não ler nem copiar credenciais para arquivos, testes ou relatórios.
- Se um executor não responder, por falta de login ou de crédito, passar para o próximo da lista e avisar o dono. Nunca procurar chaves de API no ambiente.

## Economia de tokens do orquestrador (decisão do dono, 13/12/2026)

A medição de 13/12/2026 mostrou que o orquestrador gastava cerca de 83% do custo simulado e os executores só 3%. Quase todo esse custo vinha de cada resposta reler um contexto de uns 215 mil tokens. Por isso:

- **Uma sessão por fase ou entrega.** Ao fechar uma fase ou entrega (merge, deploy e vídeo, ou o documento entregue), escrever uma nota de passagem no plano do projeto: o estado, o próximo passo, os comandos e as pendências do dono. Não continuar na mesma conversa longa.
- **Passagem automática para a sessão seguinte (decisão do dono, 13/12/2026; só o orquestrador, nunca a sessão filha):** ao concluir a tarefa da sessão, sem pedir confirmação:
  1. Fazer commit e push da nota de passagem e registrar a medição.
  2. Escrever o prompt da sessão seguinte: uma ou duas linhas, apontando a nota de passagem e a tarefa.
  3. Escolher o modelo: Sonnet para rotina, Opus para dinheiro ou planejamento.
  4. Conferir que não há sessão filha rodando: as aprovadas foram arquivadas e as pendentes estão registradas na nota de passagem.
  5. Abrir a sessão seguinte com `create_session` (servidor claude-code-remote) e conferir com `get_session` que ela ficou conectada e trabalhando.
  6. Mandar ao dono um resumo curto, com o nome da sessão nova, o prompt usado e as pendências dele, avisando que as respostas às pendências vão para a sessão nova.
  7. Arquivar a própria sessão com `archive_session` (session_id da própria sessão, obtido com `get_session` sem argumento). Esta regra é a autorização permanente do dono para isso.
  - **Não arquivar, e só sugerir a sessão nova, quando:**
    - houver uma pergunta do dono sem resposta ou uma decisão de negócio em aberto que só esta sessão possa tratar;
    - a sessão nova não tiver iniciado;
    - houver sessão filha ainda trabalhando;
    - o dono tiver pedido para manter a sessão aberta.
  - **Fora de uma sessão remota** (sem a ferramenta `create_session`): entregar o prompt pronto e o modelo, para o dono abrir a sessão.
- **Conferência por script.** Se o projeto tiver um script de conferência que devolve só o resumo (ex.: `tests/conferir-entrega.sh <worktree>`), usá-lo numa única chamada. Os logs completos ficam em arquivo, e só se lê o log do passo que falhou. Se o projeto não tiver, criar um na primeira oportunidade.
- **Leituras grandes fora do contexto principal.** Diffs grandes, relatórios longos de executor, capturas de tela e logs vão para um subagente, que devolve só a conclusão, ou ficam em arquivo e são lidos com `tail` ou `grep`. O próprio orquestrador lê só o que decide: a migration, o trecho em dúvida, o resumo.
- **Saídas curtas.** Comandos com `| tail -n`, `--stat`, `-q`, `grep -c`. Não despejar arquivos inteiros nem saídas de build.
- **Uma ação, uma chamada.** Juntar passos independentes numa chamada só e não reconferir o que um script já conferiu.
- **Fase de rotina** (tarefa clara, sem dinheiro e sem decisão de negócio): pode ser orquestrada por uma sessão em Sonnet. Opus fica para planejamento, fases de dinheiro e revisão.
- **Medir.** Se existir a ferramenta de medição (`~/medicao/medir.py`, pasta configurável por `MEDICAO_DIR`), registrar cada execução (executor, tempo, resultado, causa de retrabalho) e comparar o custo das sessões antes e depois destas regras.

## Sincronização do kit entre máquinas (decisão do dono, 13/12/2026)

O repositório do kit (`~/exemplos-prompts`, pasta `setup-orquestracao-claude/`, ramo `main`) é a fonte das regras gerais. Este arquivo é o modelo do kit seguido da seção "Regras locais desta máquina".

- **No início de cada sessão de orquestrador:** rodar `bash ~/.claude/bin/sincronizar-kit.sh` (faz `git pull` e responde em poucas linhas).
  - Se o kit tiver mudanças ainda não aplicadas e não houver edições locais fora da seção local, rodar `bash ~/.claude/bin/sincronizar-kit.sh aplicar` sem pedir confirmação (ele faz backup) e avisar o dono numa linha.
  - Se o script apontar edições fora da seção local, não aplicar: levar cada edição para o lugar certo (abaixo) e só então aplicar.
  - As regras novas valem a partir da próxima sessão; nesta, reler os trechos alterados.
- **Mudou uma regra geral** (vale para qualquer máquina): editar no repositório (`setup-orquestracao-claude/claude/CLAUDE.md`, scripts ou prompts), conferir que não há dado pessoal (o repositório é público: sem e-mail, IP, chaves, nomes de projetos, caminhos com usuário), fazer commit e push no `main` e rodar `sincronizar-kit.sh aplicar` aqui. As outras máquinas recebem no próximo início de sessão.
- **Mudou algo só desta máquina** (contas, modelos que o plano cobre, caminhos, projetos): editar só a seção "Regras locais desta máquina", que nunca vai para o repositório. Ela vale por cima do modelo onde houver conflito.
- Sem acesso de escrita ao repositório nesta máquina: anotar a mudança geral na seção local, marcada "levar ao kit", e avisar o dono.
