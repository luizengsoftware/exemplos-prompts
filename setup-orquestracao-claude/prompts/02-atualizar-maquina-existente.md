# Prompt 02 — Atualizar uma máquina que já usa o kit

Use este prompt numa máquina que já tem um `~/.claude/CLAUDE.md` com as seções "Planejar com o Claude, executar com CLIs externos" e "Economia de tokens do orquestrador", mas ainda sem a passagem automática, as sessões filhas e o OpenCode. Em máquina nova, use o prompt 01.

```
Atualize o arquivo ~/.claude/CLAUDE.md desta máquina (instruções globais) com base no modelo ~/exemplos-prompts/setup-orquestracao-claude/claude/CLAUDE.md (faça `git pull` nesse repositório antes). Faça uma cópia de segurança antes de editar. Não mexa no que for específico desta máquina (modelos, caminhos, regras locais). Depois mostre só os trechos alterados.

Traga do modelo:
A) Na lista de executores: o item "OpenCode CLI" (opcional) e o item "Sem executor externo disponível", com o bloco "Sessões filhas" logo abaixo.
B) Na seção "Economia de tokens do orquestrador": os itens "Uma sessão por fase ou entrega" e "Passagem automática para a sessão seguinte", no lugar das versões antigas ("Uma sessão por fase ou entrega" e "Prompt da sessão seguinte").
C) Na linha "Conferir as cotas": a menção ao `opencode stats`.
D) Se o script ~/.claude/bin/cotas-harness.sh desta máquina não tiver a seção do OpenCode, acrescente-a a partir do modelo (claude/bin/cotas-harness.sh).
```

As sessões que já estavam abertas continuam com as regras antigas: elas leem o arquivo só quando começam.
