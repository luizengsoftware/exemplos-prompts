# Prompt 04: sincronizar uma máquina com o kit (primeira vez ou revisão)

Serve para qualquer máquina, tenha ela ou não a configuração. O prompt clona ou atualiza o repositório e compara o `~/.claude/CLAUDE.md` com o kit. Se faltar, aplica; se já existir, revisa e alinha. Deixa a sincronização ligada: daí em diante, toda sessão de orquestrador começa com `git pull` e aplica as novidades. E o caminho de volta também funciona: uma regra geral criada em qualquer máquina vai para o repositório e chega às outras.

Antes, faça à mão o que exige login: entre no Claude Code e, se quiser, nos executores (`agy`, `codex login`, `cursor-agent login`, `opencode providers`).

```
Sincronize esta máquina com o kit de orquestração do repositório público https://github.com/luizengsoftware/exemplos-prompts (pasta setup-orquestracao-claude). Fale comigo em português do Brasil. Não leia, não imprima e não copie chaves, tokens ou senhas, e não faça login por mim.

1. Repositório: se ~/exemplos-prompts não existir, rode `git clone https://github.com/luizengsoftware/exemplos-prompts ~/exemplos-prompts`; se existir, `git -C ~/exemplos-prompts pull --ff-only`. Leia setup-orquestracao-claude/README.md.

2. Situação atual: se ~/.claude/CLAUDE.md existir, faça uma cópia ~/.claude/CLAUDE.md.bak-<data-hora> e compare com setup-orquestracao-claude/claude/CLAUDE.md. Classifique cada diferença em:
   a) regra do kit que falta aqui → será aplicada;
   b) regra daqui que é específica desta máquina (contas, modelos que o plano cobre, caminhos, projetos, executores instalados) → vai para a seção "## Regras locais desta máquina", no fim do arquivo;
   c) regra daqui que é geral (vale para qualquer máquina) e não está no kit → proponha levar ao repositório: escreva o texto sem dados pessoais (o repositório é público: sem e-mail, IP, chaves, nomes de projetos, caminhos com usuário) e me mostre antes de fazer commit;
   d) regra daqui que contradiz o kit → me pergunte qual vale, com as duas versões lado a lado.
   Não descarte nada sem me mostrar.

3. Monte a seção local: crie (ou mantenha) no fim do ~/.claude/CLAUDE.md a seção exatamente com o título "## Regras locais desta máquina", com os itens do tipo (b). Confira os executores sem ler credenciais (`command -v agy codex cursor-agent opencode`, a versão de cada um e `opencode providers list`, se houver) e registre lá os que estão instalados, os que faltam e os modelos que esta conta cobre, quando forem diferentes do kit. O fuso dos horários também vai na seção local, se não for o de Brasília.

4. Aplique: rode `bash ~/exemplos-prompts/setup-orquestracao-claude/claude/bin/sincronizar-kit.sh aplicar`. Ele grava o modelo do kit seguido da seção local, instala ~/.claude/bin/cotas-harness.sh, ~/.claude/bin/sincronizar-kit.sh e ~/medicao/medir.py (nunca dados de medição) e guarda o estado em ~/.claude/.kit-aplicado. Depois rode `bash ~/.claude/bin/sincronizar-kit.sh` e confira que ele diz "igual ao kit".

5. Itens do tipo (c), depois da minha aprovação: edite no repositório, faça commit e push no main (se esta máquina tiver acesso de escrita; senão, deixe na seção local marcados "levar ao kit" e me avise) e rode `sincronizar-kit.sh aplicar` de novo.

6. Confira: `bash ~/.claude/bin/cotas-harness.sh` e `python3 ~/medicao/medir.py --help`.

7. Relatório curto: o que foi aplicado, o que ficou na seção local, o que propus levar ao kit, as perguntas do tipo (d), os executores prontos e os que faltam login.

Daí em diante vale a seção "Sincronização do kit entre máquinas" do CLAUDE.md: toda sessão de orquestrador começa com `sincronizar-kit.sh`. Regra geral nova vai para o repositório (commit e push) e chega às outras máquinas no próximo início de sessão; regra só desta máquina fica na seção local.
```
