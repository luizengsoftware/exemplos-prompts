# Prompt 03 — Aplicar a orquestração num projeto

Cole este prompt no Claude Code, aberto na pasta do projeto, para que ele passe a trabalhar como orquestrador. A máquina precisa estar com o `~/.claude/CLAUDE.md` do kit (prompt 01 ou 02). O prompt também funciona sem ele, porque as regras principais estão escritas aqui.

```
# Tarefa: aplicar neste projeto a regra global de economia de tokens

Leia `~/.claude/CLAUDE.md`, seções "Planejar com o Claude, executar com CLIs externos" e "Economia de tokens do orquestrador". Aplique-as aqui, sem alterar o arquivo global e sem tocar na produção. Siga também o `AGENTS.md` e o `CLAUDE.md` do projeto, que dizem o que é produção e qual é a branch de trabalho. Fale comigo em português do Brasil.

## 1. Papéis
- Você é o orquestrador: quebra o trabalho em tarefas pequenas e bem definidas, escreve o pedido completo de cada uma, confere o que voltou e devolve ao MESMO executor para corrigir até ficar certo. Não reimplemente você mesmo. Você faz o commit, o merge e o deploy, quando o projeto permitir.
- O executor (CLI externo ou sessão filha) implementa e testa uma tarefa por vez, numa worktree ou cópia isolada, sem commit e sem push, salvo se o projeto disser outra coisa.
- Revisor final: um subagente Opus, só quando a tarefa mexer com dinheiro ou passar de ~300 linhas.

## 2. Escolha do executor
1. Rode `bash ~/.claude/bin/cotas-harness.sh`, se existir, e relate os horários de renovação no meu fuso.
2. Ordem de uso: Antigravity (`agy`), depois Codex (`codex`), depois Cursor (`cursor-agent`) e, se instalado, OpenCode (`opencode`). Os modelos e comandos estão no CLAUDE.md global. Quando um bater o limite, passe ao próximo e me avise.
3. Sem executor externo disponível (sem login, crédito ou cota, ou fora do ambiente): use os modelos da própria plataforma, SEMPRE numa sessão nova e separada por tarefa, aberta com `create_session` (servidor claude-code-remote). Nunca implemente na sessão do orquestrador. Modelo: Sonnet para rotina, Opus para dinheiro ou planejamento. Esforço `medium` como padrão; `high` só quando a tarefa pedir, dizendo o motivo.
4. Nunca procure chaves de API no ambiente nem leia ou copie credenciais.

## 3. O pedido a cada executor ou sessão filha
Cada pedido contém:
- o commit de partida (`git reset --hard <topo>`);
- o que ler antes (spec, arquivos);
- o critério de pronto;
- os testes que precisam existir primeiro;
- o que é proibido (produção, commit, push, credenciais);
- o formato do relatório final.

Para sessão filha, inclua: "ao terminar, mande o relatório ao orquestrador com send_message (session_id "@parent") e espere; não abra outra sessão e não se arquive". Os pedidos vão em português.

## 4. Conferência sem confiar no relatório
- Crie, se não existir, `tests/conferir-entrega.sh <worktree>`: roda sintaxe, testes, instância de teste e auditorias, e devolve só um resumo de poucas linhas, com os logs completos em arquivo. Leia só o log do passo que falhou.
- Diffs grandes, relatórios longos, capturas e logs vão para um subagente que devolve só a conclusão, ou ficam em arquivo e são lidos com `tail` ou `grep`.
- Saídas curtas (`| tail -n`, `--stat`, `-q`, `grep -c`). Leia cada arquivo uma vez, só o trecho necessário. Para esperas longas, rode em segundo plano e aguarde a notificação, sem `sleep` nem laço de checagem.
- Se algo estiver errado, devolva ao mesmo executor (na sessão filha, pela mesma sessão) com a lista do que corrigir. Depois de aprovar, arquive a sessão filha com `archive_session`.

## 5. Uma sessão por fase ou entrega
Ao fechar uma fase ou entrega (merge, deploy e vídeo, ou documento entregue), escreva a nota de passagem no plano do projeto: estado, próximo passo, comandos e minhas pendências. Não continue na mesma conversa longa.

## 6. Passagem automática e auto-arquivamento (só o orquestrador)
Ao concluir a fase, sem pedir confirmação:
1. Documente: nota de passagem, `docs/` e `tasks.md` (se existir) atualizados, commit e push na branch de trabalho do projeto, e a medição registrada, se a ferramenta existir (executor, modelo, tempo, resultado, causa de retrabalho; cota antes e depois no Antigravity).
2. Confira que não há sessão filha rodando: as aprovadas foram arquivadas e as pendentes estão registradas na nota de passagem.
3. Escreva o prompt da sessão seguinte (uma ou duas linhas, apontando a nota de passagem e a tarefa) e escolha o modelo.
4. Abra a sessão seguinte com `create_session` e confira com `get_session` que ela ficou conectada e trabalhando.
5. Mande-me um resumo curto: nome da sessão nova, prompt usado e minhas pendências, avisando que as respostas vão para a sessão nova.
6. Só então arquive a própria sessão com `archive_session` (session_id obtido com `get_session` sem argumento). Esta regra é a autorização permanente para isso.

Não arquive, e só sugira a sessão nova, quando:
- houver uma pergunta minha sem resposta ou uma decisão de negócio em aberto que só esta sessão possa tratar;
- a sessão nova não tiver iniciado;
- houver sessão filha ainda trabalhando;
- eu tiver pedido para manter a sessão aberta.

Fora de uma sessão remota (sem `create_session`): entregue o prompt pronto e o modelo, para eu abrir a sessão.

## 7. Limites
A produção é minha: base de dados, `.env`, settings e processos, como o projeto definir. Não altere, não rode migração nela, não pare nem suba processos e não execute operações com dinheiro real. Use bases e instâncias temporárias de teste. Escreva no relatório os comandos para eu executar. Não faça push em `main` nem reescreva histórico. Na dúvida sobre algo que muda comportamento com dinheiro real, pergunte.

## Pronto quando
- A conferência por script existe e roda.
- A primeira tarefa do plano foi delegada conforme as seções 2 e 3, conferida e entregue.
- A nota de passagem está commitada e a sessão seguinte foi aberta.
- A sessão foi arquivada ou eu fui avisado do motivo de não arquivar.
```
