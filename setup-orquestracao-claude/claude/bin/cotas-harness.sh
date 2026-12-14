#!/usr/bin/env bash
# Cotas dos executores externos, com os horários de renovação em Brasília.
# Uso: bash ~/.claude/bin/cotas-harness.sh
# Não lê credenciais: só o "agy usage" e o último registro de limite das sessões do Codex.
TZ_BR=America/Sao_Paulo
br() { TZ=$TZ_BR date -d "$1" '+%d/%m %H:%M' 2>/dev/null || echo "$1"; }

echo "Agora (Brasília): $(TZ=$TZ_BR date '+%d/%m %H:%M')"
echo
echo "== Antigravity (agy usage) =="
if command -v agy >/dev/null 2>&1; then
  agy usage 2>/dev/null | while IFS=$'\t' read -r grupo janela resto quando; do
    [ -z "$quando" ] && continue
    printf '  %-22s %-28s restante %-5s renova %s\n' "$grupo" "$janela" "$resto" "$(br "$quando")"
  done
else
  echo "  agy não encontrado"
fi
echo
echo "== Codex (último registro de limite; atualiza a cada uso) =="
f=$(find ~/.codex/sessions -name '*.jsonl' -printf '%T@ %p\n' 2>/dev/null | sort -n | tail -1 | cut -d' ' -f2)
if [ -n "$f" ]; then
  linha=$(grep -o '"rate_limits":{[^}]*}[^}]*}[^}]*}' "$f" | tail -1)
  quando=$(stat -c %Y "$f")
  echo "  registro de $(TZ=$TZ_BR date -d @"$quando" '+%d/%m %H:%M')"
  for jan in primary secondary; do
    usado=$(sed -n "s/.*\"$jan\":{\"used_percent\":\([0-9.]*\),\"window_minutes\":\([0-9]*\),\"resets_at\":\([0-9]*\).*/\1 \2 \3/p" <<<"$linha")
    [ -z "$usado" ] && continue
    read -r pct min reset <<<"$usado"
    nome=$([ "$min" = 300 ] && echo "janela de 5 horas" || echo "janela semanal")
    agora=$(date +%s)
    if [ "$reset" -le "$agora" ]; then estado="já renovou (cheia)"; else estado="usado ${pct}%"; fi
    printf '  %-18s %-22s renova %s\n' "$nome" "$estado" "$(TZ=$TZ_BR date -d @"$reset" '+%d/%m %H:%M')"
  done
else
  echo "  nenhuma sessão do Codex registrada"
fi
echo
echo "== Cursor =="
echo "  o CLI não mostra o uso; ver cursor.com > Dashboard > Usage (uso semanal incluído ou saldo mensal, conforme o plano)"
echo
echo "== OpenCode (opcional) =="
if command -v opencode >/dev/null 2>&1; then
  prov=$(opencode providers list 2>/dev/null | sed -n 's/.*●  *\([A-Za-z][A-Za-z ]*[A-Za-z]\).*/\1/p' | paste -sd, -)
  echo "  provedores conectados: ${prov:-nenhum} (login: opencode providers)"
  opencode stats 2>/dev/null | head -n 12 | sed 's/^/  /' || echo "  sem estatísticas"
else
  echo "  opencode não instalado (opcional)"
fi
