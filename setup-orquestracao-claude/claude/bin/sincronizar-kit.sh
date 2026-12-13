#!/usr/bin/env bash
# Sincroniza esta máquina com o kit de orquestração do repositório.
# Uso: bash ~/.claude/bin/sincronizar-kit.sh [verificar|aplicar]
#   verificar (padrão): faz git pull e diz, em poucas linhas, se algo mudou.
#   aplicar: faz backup e grava ~/.claude/CLAUDE.md = modelo do kit + seção "Regras locais desta máquina",
#            e copia os scripts (cotas, sincronização) e a ferramenta de medição (nunca os dados).
# Repositório: $KIT_REPO (padrão ~/exemplos-prompts). Não lê credenciais.
set -euo pipefail
MODO=${1:-verificar}
REPO=${KIT_REPO:-$HOME/exemplos-prompts}
K="$REPO/setup-orquestracao-claude"
ALVO="$HOME/.claude/CLAUDE.md"
ESTADO="$HOME/.claude/.kit-aplicado"
MED="${MEDICAO_DIR:-$HOME/medicao}"
MARCA="## Regras locais desta máquina"

[ -d "$REPO/.git" ] || { echo "Repositório do kit não encontrado em $REPO (defina KIT_REPO ou clone-o)."; exit 1; }
git -C "$REPO" pull -q --ff-only 2>/dev/null || echo "Aviso: git pull falhou (sem rede ou com alterações locais no clone)."
COMMIT=$(git -C "$REPO" rev-parse --short HEAD)

corpo_local() { [ -f "$ALVO" ] && awk -v m="$MARCA" '$0==m{exit} {print}' "$ALVO" || true; }
secao_local() { [ -f "$ALVO" ] && awk -v m="$MARCA" '$0==m{f=1} f{print}' "$ALVO" || true; }
md5() { md5sum | cut -c1-32; }

KIT_MD5=$(md5 < "$K/claude/CLAUDE.md")
LOCAL_MD5=$(corpo_local | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}' | md5)
KIT_TRIM_MD5=$(sed -e :a -e '/^\n*$/{$d;N;ba' -e '}' "$K/claude/CLAUDE.md" | md5)
APLICADO_MD5=$(sed -n 2p "$ESTADO" 2>/dev/null || true)

echo "Kit: commit $COMMIT em $REPO"
if [ ! -f "$ALVO" ]; then
  echo "- ~/.claude/CLAUDE.md não existe: rode com 'aplicar'."
elif [ "$LOCAL_MD5" = "$KIT_TRIM_MD5" ]; then
  echo "- CLAUDE.md: igual ao kit (regras locais à parte: $(secao_local | grep -c . || true) linhas)."
else
  if [ -n "$APLICADO_MD5" ] && [ "$LOCAL_MD5" != "$APLICADO_MD5" ]; then
    echo "- ATENÇÃO: há edições no CLAUDE.md fora da seção local. Leve-as para o repositório (regra geral) ou para \"$MARCA\" (regra só desta máquina) antes de aplicar."
  fi
  if [ -z "$APLICADO_MD5" ] || [ "$KIT_MD5" != "$(sed -n 3p "$ESTADO" 2>/dev/null)" ]; then
    echo "- CLAUDE.md: o kit tem mudanças ainda não aplicadas aqui."
  fi
  echo "- Diferença: $(diff <(corpo_local) "$K/claude/CLAUDE.md" | grep -c '^[<>]' || true) linhas."
fi
for par in "claude/bin/cotas-harness.sh:$HOME/.claude/bin/cotas-harness.sh" "claude/bin/sincronizar-kit.sh:$HOME/.claude/bin/sincronizar-kit.sh" "medicao/medir.py:$MED/medir.py"; do
  o="$K/${par%%:*}"; d="${par#*:}"
  cmp -s "$o" "$d" 2>/dev/null && echo "- $(basename "$d"): igual" || echo "- $(basename "$d"): diferente ou ausente"
done

[ "$MODO" = "aplicar" ] || exit 0

mkdir -p "$HOME/.claude/bin" "$MED"
if [ -f "$ALVO" ]; then cp "$ALVO" "$ALVO.bak-$(date +%Y%m%d-%H%M%S)"; fi
LOCAL=$(secao_local)
{ cat "$K/claude/CLAUDE.md"
  echo
  if [ -n "$LOCAL" ]; then echo "$LOCAL"; else
    echo "$MARCA"; echo; echo "(Regras que valem só nesta máquina: contas, modelos, caminhos, projetos. Não vão para o repositório.)"; fi
} > "$ALVO.tmp" && mv "$ALVO.tmp" "$ALVO"
install -m 755 "$K/claude/bin/cotas-harness.sh" "$HOME/.claude/bin/cotas-harness.sh"
install -m 755 "$K/claude/bin/sincronizar-kit.sh" "$HOME/.claude/bin/sincronizar-kit.sh"
install -m 644 "$K/medicao/medir.py" "$MED/medir.py"
NOVO_MD5=$(corpo_local | sed -e :a -e '/^\n*$/{$d;N;ba' -e '}' | md5)
printf '%s\n%s\n%s\n' "$COMMIT" "$NOVO_MD5" "$KIT_MD5" > "$ESTADO"
echo "Aplicado: kit $COMMIT (backup do CLAUDE.md anterior ao lado dele)."
