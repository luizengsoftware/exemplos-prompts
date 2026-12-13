# Prompt 01 — Instalar o kit numa máquina nova

Antes, faça à mão (o Claude não faz login por você):
1. Instale o Claude Code e entre na sua conta.
2. Clone este repositório: `git clone https://github.com/luizengsoftware/exemplos-prompts ~/exemplos-prompts`.
3. Instale e faça login nos executores que você usa. Nenhum é obrigatório, mas sem eles o trabalho vai para sessões filhas do próprio Claude:
   - Antigravity (`agy`);
   - Codex (`codex login`);
   - Cursor (`cursor-agent login`);
   - OpenCode (`opencode providers`).

Depois abra o Claude Code em qualquer pasta e cole:

```
Instale nesta máquina o kit de orquestração que está em ~/exemplos-prompts/setup-orquestracao-claude (leia o README.md dele primeiro). Fale comigo em português do Brasil.

1. Se já existir ~/.claude/CLAUDE.md, faça uma cópia ~/.claude/CLAUDE.md.bak-<data> e me mostre as seções que ele tem. Não apague nada. Se houver regras próprias desta máquina que o modelo não tem, junte-as no fim, numa seção "Regras locais".
2. Copie claude/CLAUDE.md para ~/.claude/CLAUDE.md e claude/bin/cotas-harness.sh para ~/.claude/bin/ (com permissão de execução).
3. Copie medicao/medir.py para ~/medicao/ (ou para a pasta de MEDICAO_DIR, se eu tiver definido). Não copie dados de medição de outra máquina.
4. Confira os executores sem ler credenciais: rode `command -v agy codex cursor-agent opencode` e a versão de cada um encontrado. Depois rode `bash ~/.claude/bin/cotas-harness.sh`.
5. Ajuste o ~/.claude/CLAUDE.md ao que existe aqui:
   - remova da lista os executores que não estão instalados, ou marque-os como "não instalado";
   - confira os comandos de modelos (`codex debug models`, `opencode models`, `cursor-agent --list-models` ou equivalente) e, se os IDs dos modelos citados não existirem, me mostre as opções em vez de inventar;
   - corrija o fuso dos horários, se eu não estiver em Brasília.
6. Rode `python3 ~/medicao/medir.py --help` para conferir a medição.
7. Me entregue um relatório curto: o que foi instalado, quais executores estão prontos, os que faltam login (eu faço) e as dúvidas.

Proibido: ler, imprimir ou copiar chaves, tokens ou senhas; fazer login por mim; alterar outras configurações do Claude (settings.json) sem me perguntar.
```

Depois disso, use o prompt 03 em cada projeto.
