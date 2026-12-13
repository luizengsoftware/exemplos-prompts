# Setup de orquestração: planejar com o Claude, executar com CLIs externos

Kit para montar, em qualquer máquina, a forma de trabalho em que **o Claude Code planeja, confere e entrega**, e **CLIs externos escrevem o código**. O objetivo é gastar menos tokens do modelo mais caro sem perder qualidade.

## Por que

Numa medição real de um projeto, o orquestrador (Claude) gastava cerca de **83% do custo** e os executores só **3%**. Quase todo o custo vinha de cada resposta reler um contexto longo (uns 215 mil tokens). O kit ataca isso de três formas:

- **O Claude não implementa.** Ele quebra o trabalho em tarefas pequenas, escreve o pedido e confere o resultado. Quem implementa é um CLI externo, numa cota que renova por janela de tempo e se perde se não for usada.
- **Uma sessão por fase.** Ao fechar uma entrega, o Claude escreve uma nota de passagem, abre a sessão seguinte com um prompt curto e se arquiva. O contexto volta a ficar pequeno.
- **Leitura econômica.** Conferência por script, que devolve só um resumo; logs em arquivo; diffs grandes lidos por um subagente, que devolve só a conclusão.

## O fluxo

```mermaid
flowchart TD
    D([Dono]) -->|pedido ou fase do plano| O[Claude orquestrador<br/>sessão da fase]
    O -->|1. quebra em tarefas pequenas<br/>e escreve o pedido completo| E{Escolhe o executor<br/>pelas cotas}
    E -->|1º| A[Antigravity agy]
    E -->|2º| C[Codex]
    E -->|3º| CU[Cursor]
    E -->|opcional| OC[OpenCode]
    E -->|nenhum disponível| SF[Sessão filha do Claude<br/>Sonnet ou Opus]
    A & C & CU & OC & SF -->|implementa e testa numa worktree<br/>sem commit e sem push| R[Relatório da tarefa]
    R --> V[Orquestrador confere<br/>script de conferência + diff]
    V -->|com erro: lista do que corrigir| E
    V -->|dinheiro ou mais de 300 linhas| REV[Revisor: subagente Opus]
    REV --> M
    V -->|ok| M[Commit, merge e deploy<br/>quando o projeto permitir]
    M -->|fase concluída| P[Nota de passagem no plano<br/>+ medição]
    P --> N[Abre a sessão seguinte<br/>create_session com prompt curto]
    N --> AR[Avisa o dono e se arquiva]
    AR -.-> O2[Próxima sessão de orquestrador]
```

**Quando a sessão não se arquiva:** se houver uma pergunta do dono sem resposta, uma sessão filha ainda trabalhando, uma sessão nova que não iniciou ou um pedido do dono para mantê-la aberta. Nesses casos ela só sugere a sessão seguinte.

## Papéis

| Quem | Faz | Não faz |
|---|---|---|
| **Claude orquestrador** | Planeja, escreve os pedidos, confere, devolve para corrigir, faz commit, merge e deploy, escreve a nota de passagem, abre a próxima sessão | Implementar a tarefa ele mesmo |
| **Executor** (CLI externo ou sessão filha) | Implementa e testa uma tarefa por vez, numa worktree isolada, e entrega um relatório | Commit, push, produção, credenciais |
| **Revisor** (subagente Opus) | Revisa o diff de tarefa com dinheiro ou com mais de ~300 linhas | Implementar |
| **Dono** | Decide as regras de negócio, faz os logins, responde às pendências | — |

## Executores e ordem de uso

A ordem segue o tipo de cota: primeiro as que renovam por janela, que se perdem se não forem usadas; depois os saldos mensais.

| Ordem | Executor | Cota | Comando (dentro da worktree) |
|---|---|---|---|
| 1 | **Antigravity CLI** (`agy`) | Janela de 5 h e semanal; duas cotas: Gemini, e Claude/GPT | `agy -p "<pedido>" --model <id> --dangerously-skip-permissions` |
| 2 | **Codex CLI** (`codex`) | Janela de 5 h e semanal (todos os modelos dividem a cota) | `codex exec -C <worktree> -s workspace-write "<pedido>"` |
| 3 | **Cursor CLI** (`cursor-agent`) | Saldo mensal; usar só os modelos que a assinatura cobre | `cursor-agent -p "<pedido>" --model <id> --trust --output-format text` |
| opcional | **OpenCode** (`opencode`) | Depende do provedor; há modelos gratuitos (`opencode models \| grep -- -free`) | `opencode run --dir <worktree> -m <provedor/modelo> "<pedido>"` |
| último | **Sessão filha do Claude** | Plano do Claude | `create_session`, uma por tarefa; Sonnet para rotina, Opus para dinheiro |

Os modelos de cada executor e o que cada plano cobre estão em `claude/CLAUDE.md`. Ajuste à sua conta.

**OpenCode como opção:** é um CLI aberto que fala com vários provedores (OpenCode Zen, OpenAI, Anthropic, Google, GitHub Copilot, modelos locais e outros). Serve de reserva quando os outros esgotam, ou de alternativa ao Cursor. Instalação: `curl -fsSL https://opencode.ai/install | bash`; login com `opencode providers`; uso e custo com `opencode stats`.

## Conteúdo da pasta

```
setup-orquestracao-claude/
├── README.md                          este guia
├── claude/
│   ├── CLAUDE.md                      modelo das instruções globais (vai para ~/.claude/CLAUDE.md)
│   └── bin/cotas-harness.sh           mostra a cota de cada executor e quando renova
├── medicao/
│   └── medir.py                       registra cada execução e gera o relatório de custo
└── prompts/
    ├── 01-instalar-maquina-nova.md    instala o kit numa máquina do zero
    ├── 02-atualizar-maquina-existente.md  traz as novidades para uma máquina que já usa o kit
    └── 03-aplicar-no-projeto.md       faz o Claude trabalhar como orquestrador num projeto
```

## Como montar numa máquina nova

1. **Instale o Claude Code** e entre na sua conta.
2. **Clone este repositório:** `git clone https://github.com/luizengsoftware/exemplos-prompts ~/exemplos-prompts`.
3. **Instale e faça login nos executores que você usa.** Os logins são sempre feitos à mão, nunca pelo Claude.
   - Antigravity: instale o CLI `agy` e entre na conta.
   - Codex: `npm i -g @openai/codex` e `codex login`.
   - Cursor: instale o `cursor-agent` e rode `cursor-agent login`.
   - OpenCode (opcional): `curl -fsSL https://opencode.ai/install | bash` e `opencode providers`.
4. **Cole no Claude Code o prompt 01** (`prompts/01-instalar-maquina-nova.md`). Ele copia o `CLAUDE.md`, o script de cotas e a medição, confere os executores e ajusta a lista ao que existe na máquina.
5. **Confira:** `bash ~/.claude/bin/cotas-harness.sh` mostra a cota de cada executor, e `python3 ~/medicao/medir.py --help` mostra a medição.
6. **Em cada projeto, cole o prompt 03** (`prompts/03-aplicar-no-projeto.md`).

Instalação manual, sem o prompt 01:

```bash
K=~/exemplos-prompts/setup-orquestracao-claude
[ -f ~/.claude/CLAUDE.md ] && cp ~/.claude/CLAUDE.md ~/.claude/CLAUDE.md.bak-$(date +%F)
mkdir -p ~/.claude/bin ~/medicao
cp $K/claude/CLAUDE.md ~/.claude/CLAUDE.md
cp $K/claude/bin/cotas-harness.sh ~/.claude/bin/ && chmod +x ~/.claude/bin/cotas-harness.sh
cp $K/medicao/medir.py ~/medicao/
```

Depois edite o `~/.claude/CLAUDE.md`: tire os executores que você não tem e confira os IDs dos modelos.

## Uso no dia a dia

- **Começar uma fase:** abra uma sessão nova com uma ou duas linhas apontando a nota de passagem e a tarefa. Use Sonnet para rotina e Opus para planejamento e tarefas com dinheiro.
- **Pedido a cada executor:**
  - o commit de partida;
  - o que ler;
  - o critério de pronto;
  - os testes que vêm primeiro;
  - o que é proibido;
  - o formato do relatório.
- **Conferência:** um `tests/conferir-entrega.sh <worktree>` por projeto, que devolve só o resumo. Os logs ficam em arquivo.
- **Fim da fase:** o Claude escreve a nota de passagem, registra a medição, abre a próxima sessão, avisa você e se arquiva.
- **Medição** (opcional): `python3 ~/medicao/medir.py registrar --fase ... --etapa ... --executor ... --modelo ... --inicio ... --fim ... --resultado ...` e `medir.py relatorio`. Para a simulação de custo em US$: `medir.py simular --cambio <R$/US$>`.

## Segurança

- Nenhum arquivo do kit contém chave, token ou senha. Os scripts não leem credenciais.
- Os executores nunca tocam na produção (base, `.env`, settings, processos) e não fazem push.
- O Claude nunca procura chaves de API no ambiente. Se um executor ficar sem login ou sem crédito, ele passa para o próximo e avisa.
- A sessão só se arquiva sozinha porque o `CLAUDE.md` dá essa autorização por escrito. Se você não quiser isso, apague o item "Passagem automática" e mantenha só a nota de passagem.

## Perguntas frequentes

**Preciso de todos os executores?** Não. Com nenhum deles, o Claude usa sessões filhas, uma por tarefa, e o orquestrador continua só conferindo.

**Funciona fora do Claude Code na web?** Sim. Sem a ferramenta `create_session`, o Claude entrega o prompt da próxima sessão e o modelo, e você a abre.

**E a memória do Claude?** Ela é por projeto (`~/.claude/projects/.../memory/`) e não faz parte do kit. Leve-a só se a máquina nova for trabalhar nos mesmos projetos.
