# Prompt 02: atualizar uma máquina que já usa o kit

Substituído pelo **prompt 04** (`04-sincronizar-maquina.md`), que serve para os dois casos: aplica o kit na primeira vez e revisa uma máquina que já tem a configuração.

Numa máquina que já passou pelo prompt 04, não é preciso prompt nenhum. Toda sessão de orquestrador começa com `bash ~/.claude/bin/sincronizar-kit.sh`, que faz `git pull` e aplica as novidades. Para forçar à mão:

```bash
bash ~/.claude/bin/sincronizar-kit.sh          # verifica (git pull + resumo)
bash ~/.claude/bin/sincronizar-kit.sh aplicar  # aplica, com backup
```
