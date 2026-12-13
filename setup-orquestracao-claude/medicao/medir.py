#!/usr/bin/env python3
"""Medição de custo por tarefa no fluxo "Claude planeja, CLIs externos executam".

Fontes (todas locais, só leitura):
- Codex: ~/.codex/sessions/**/*.jsonl (eventos token_count: tokens acumulados e % das cotas).
- Claude (orquestrador): transcrições em ~/.claude/projects/*/**.jsonl (message.usage).
- Subagentes do Claude (revisor, análise): ~/.claude/projects/*/<sessão>/subagents/agent-<id>.jsonl.
- Antigravity: não registra tokens; usa-se o % de cota antes/depois (agy usage).

Dados: $MEDICAO_DIR/tarefas.jsonl (padrão ~/medicao) (uma linha por execução).

Uso:
  medir.py codex-turnos [--desde ISO]            lista cada rodada do Codex (pasta, início, fim, tokens, cota)
  medir.py registrar --fase F --etapa E --executor X --modelo M --inicio ISO --fim ISO \
                     --resultado R [--causa C] [--pasta P] [--agente ID] [--cota-antes N --cota-depois N] [--obs T]
  medir.py relatorio [--desde AAAA-MM-DD]        resumo em Markdown
Etapas: implementacao, correcao, gravacao, revisao, analise.
Resultados: aprovado, correcao (voltou para corrigir), falhou.
Causas: nenhuma, executor, especificacao, roteiro, ambiente, bug-real.
"""
import argparse, glob, json, os, sys
from datetime import datetime, timezone
from collections import defaultdict

BASE = os.path.expanduser(os.environ.get('MEDICAO_DIR', '~/medicao'))
DADOS = os.path.join(BASE, 'tarefas.jsonl')
CODEX = os.path.expanduser('~/.codex/sessions')
CLAUDE = os.path.expanduser('~/.claude/projects')


def ts(s):
    if s is None:
        return None
    d = datetime.fromisoformat(s.replace('Z', '+00:00'))
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def ler_jsonl(caminho):
    with open(caminho, encoding='utf-8', errors='replace') as f:
        for linha in f:
            try:
                yield json.loads(linha)
            except ValueError:
                continue


# ---------- Codex ----------
def codex_eventos():
    """Por arquivo de sessão: pasta e a sequência de (hora, tipo, dados)."""
    for arq in sorted(glob.glob(os.path.join(CODEX, '**', '*.jsonl'), recursive=True)):
        pasta, evs = None, []
        for d in ler_jsonl(arq):
            p = d.get('payload') or {}
            if d.get('type') == 'session_meta':
                pasta = p.get('cwd')
            t = ts(d.get('timestamp'))
            if p.get('type') == 'token_count' and p.get('info'):
                rl = p.get('rate_limits') or {}
                evs.append((t, 'tok', p['info']['total_token_usage'],
                            (rl.get('primary') or {}).get('used_percent'),
                            (rl.get('secondary') or {}).get('used_percent')))
            elif p.get('type') in ('user_message', 'task_started', 'turn_started'):
                evs.append((t, 'turno', None, None, None))
        yield arq, pasta, evs


def codex_turnos(desde=None):
    out = []
    for arq, pasta, evs in codex_eventos():
        inicio_turno, ini_tot, ini_rl, ult = None, None, None, None
        prev_tot = {'input_tokens': 0, 'cached_input_tokens': 0, 'output_tokens': 0}
        prev_rl = None
        turnos = []
        for t, tipo, tot, p5, psem in evs:
            if tipo == 'turno':
                if inicio_turno and ult:
                    turnos.append((inicio_turno, ult, ini_tot, ult_tot, ini_rl, ult_rl))
                inicio_turno, ini_tot, ini_rl, ult = t, prev_tot, prev_rl, None
            else:
                if inicio_turno is None:
                    inicio_turno, ini_tot, ini_rl = t, prev_tot, prev_rl
                ult, ult_tot, ult_rl = t, tot, (p5, psem)
                prev_tot, prev_rl = tot, (p5, psem)
        if inicio_turno and ult:
            turnos.append((inicio_turno, ult, ini_tot, ult_tot, ini_rl, ult_rl))
        for a, b, t0, t1, r0, r1 in turnos:
            if desde and b < desde:
                continue
            out.append({
                'arquivo': os.path.basename(arq), 'pasta': pasta, 'inicio': a.isoformat(), 'fim': b.isoformat(),
                'entrada': t1['input_tokens'] - t0['input_tokens'],
                'entrada_cache': t1.get('cached_input_tokens', 0) - t0.get('cached_input_tokens', 0),
                'saida': t1['output_tokens'] - t0['output_tokens'],
                'cota5h_antes': r0[0] if r0 else None, 'cota5h_depois': r1[0] if r1 else None,
                'cotasem_antes': r0[1] if r0 else None, 'cotasem_depois': r1[1] if r1 else None,
            })
    # Sessão nova não tem leitura de cota "antes": usa a última leitura anterior de qualquer sessão.
    out.sort(key=lambda t: t['inicio'])
    ultimo = (None, None)
    for t in out:
        if t['cota5h_antes'] is None:
            t['cota5h_antes'], t['cotasem_antes'] = ultimo
        ultimo = (t['cota5h_depois'], t['cotasem_depois'])
    return out


def codex_na_janela(pasta, inicio, fim):
    tot = {'entrada': 0, 'entrada_cache': 0, 'saida': 0}
    cotas = []
    for t in codex_turnos():
        if pasta and t['pasta'] != pasta:
            continue
        if ts(t['fim']) < inicio or ts(t['inicio']) > fim:
            continue
        for k in tot:
            tot[k] += t[k]
        cotas.append(t)
    if cotas:
        tot.update(cota5h_antes=cotas[0]['cota5h_antes'], cota5h_depois=cotas[-1]['cota5h_depois'],
                   cotasem_antes=cotas[0]['cotasem_antes'], cotasem_depois=cotas[-1]['cotasem_depois'])
    return tot


# ---------- Claude ----------
def somar_uso_claude(arquivos, inicio=None, fim=None):
    tot = {'entrada': 0, 'cache_escrita': 0, 'cache_leitura': 0, 'saida': 0, 'mensagens': 0}
    vistos = set()
    for arq in arquivos:
        for d in ler_jsonl(arq):
            m = d.get('message') or {}
            u = m.get('usage')
            if d.get('type') != 'assistant' or not u:
                continue
            chave = m.get('id') or d.get('uuid')
            if chave in vistos:  # a mesma resposta aparece em várias linhas (blocos)
                continue
            vistos.add(chave)
            t = ts(d.get('timestamp'))
            if (inicio and t < inicio) or (fim and t > fim):
                continue
            tot['entrada'] += u.get('input_tokens', 0)
            tot['cache_escrita'] += u.get('cache_creation_input_tokens', 0)
            tot['cache_leitura'] += u.get('cache_read_input_tokens', 0)
            tot['saida'] += u.get('output_tokens', 0)
            tot['mensagens'] += 1
    return tot


def arquivo_subagente(agente):
    achados = glob.glob(os.path.join(CLAUDE, '*', '*', 'subagents', f'agent-{agente}.jsonl'))
    return achados[0] if achados else None


def transcricoes_orquestrador():
    arqs = glob.glob(os.path.join(CLAUDE, '*', '*.jsonl'))
    arqs += glob.glob(os.path.join(CLAUDE, '*', '*', 'remote-control', '*.jsonl'))
    return arqs


# ---------- comandos ----------
def cmd_codex_turnos(a):
    for t in codex_turnos(ts(a.desde) if a.desde else None):
        print(json.dumps(t, ensure_ascii=False))


def cmd_registrar(a):
    inicio, fim = ts(a.inicio), ts(a.fim)
    reg = {
        'fase': a.fase, 'etapa': a.etapa, 'executor': a.executor, 'modelo': a.modelo,
        'inicio': inicio.isoformat(), 'fim': fim.isoformat(),
        'minutos': round((fim - inicio).total_seconds() / 60, 1),
        'resultado': a.resultado, 'causa': a.causa, 'obs': a.obs,
    }
    if a.executor == 'codex':
        reg['codex'] = codex_na_janela(a.pasta, inicio, fim)
    if a.agente:
        arq = arquivo_subagente(a.agente)
        reg['claude_subagente'] = somar_uso_claude([arq]) if arq else None
        reg['agente'] = a.agente
    if a.cota_antes is not None:
        reg['cota_antes'], reg['cota_depois'] = a.cota_antes, a.cota_depois
    os.makedirs(BASE, exist_ok=True)
    with open(DADOS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(reg, ensure_ascii=False) + '\n')
    print(json.dumps(reg, ensure_ascii=False, indent=1))


def fmt(n):
    return f'{n/1000:.0f} mil' if n >= 1000 else str(n)


def cmd_relatorio(a):
    regs = [r for r in ler_jsonl(DADOS)] if os.path.exists(DADOS) else []
    if a.desde:
        regs = [r for r in regs if r['inicio'][:10] >= a.desde]
    por_fase = defaultdict(list)
    for r in regs:
        por_fase[r['fase']].append(r)
    print('# Medição por entrega\n')
    print('| Entrega | Execuções | Impl. + correções | Gravações | Revisões | Não aprovadas (causa) | Minutos | Codex: novos / cache / saída | Subagente Claude: novos / cache / saída | Cota Antigravity |')
    print('|---|---|---|---|---|---|---|---|---|---|')
    causas_tot = defaultdict(int)
    for fase, rs in por_fase.items():
        imp = sum(1 for r in rs if r['etapa'] in ('implementacao', 'correcao'))
        grav = sum(1 for r in rs if r['etapa'] == 'gravacao')
        rev = sum(1 for r in rs if r['etapa'] in ('revisao', 'analise'))
        falhas = defaultdict(int)
        for r in rs:
            if r['resultado'] != 'aprovado':
                falhas[r.get('causa') or '?'] += 1
                causas_tot[r.get('causa') or '?'] += 1
        minutos = sum(r['minutos'] for r in rs)
        cx_novos = sum((r.get('codex') or {}).get('entrada', 0) - (r.get('codex') or {}).get('entrada_cache', 0) for r in rs)
        cx_saida = sum((r.get('codex') or {}).get('saida', 0) for r in rs)
        cx_cache = sum((r.get('codex') or {}).get('entrada_cache', 0) for r in rs)
        sa = [r.get('claude_subagente') or {} for r in rs]
        sa_novos = sum(s.get('entrada', 0) + s.get('cache_escrita', 0) for s in sa)
        sa_saida = sum(s.get('saida', 0) for s in sa)
        sa_cache = sum(s.get('cache_leitura', 0) for s in sa)
        agy = [f"{r['cota_antes']}→{r['cota_depois']}%" for r in rs if r.get('cota_antes') is not None]
        print(f"| {fase} | {len(rs)} | {imp} | {grav} | {rev} | {', '.join(f'{k}: {v}' for k, v in falhas.items()) or '—'} | {minutos:.0f} | "
              f"{fmt(cx_novos)} / {fmt(cx_cache)} / {fmt(cx_saida)} | {fmt(sa_novos)} / {fmt(sa_cache)} / {fmt(sa_saida)} | {', '.join(agy) or '—'} |")
    print('\n## Origem das execuções que não foram aprovadas de primeira\n')
    for k, v in sorted(causas_tot.items(), key=lambda x: -x[1]):
        print(f'- {k}: {v}')
    if regs:
        ini = min(ts(r['inicio']) for r in regs)
        fim = max(ts(r['fim']) for r in regs)
        o = somar_uso_claude(transcricoes_orquestrador(), ini, fim)
        print(f"\n## Orquestrador (Claude) no mesmo período ({ini:%d/%m %H:%M}–{fim:%d/%m %H:%M} UTC)\n")
        print(f"- {o['mensagens']} respostas; entrada nova {fmt(o['entrada'] + o['cache_escrita'])}, "
              f"leitura de cache {fmt(o['cache_leitura'])}, saída {fmt(o['saida'])}.")
        print('- O período inclui também conversas com o dono, especificação, conferências e entregas que não estão '
              'na tabela; o orquestrador atende várias entregas ao mesmo tempo. Por isso o consumo dele aparece só '
              'no total do período, sem rateio por entrega.')
        print('- "Cache" é a releitura do contexto já enviado (bem mais barata por token que a entrada nova); '
              '"novos" é a entrada nova; "saída" é o que o modelo escreve.')


# ---------- simulação de custo em preço de API (US$ por milhão de tokens) ----------
PRECOS = {
    # Anthropic, tabela oficial de API (skill claude-api, 2026-11). Escrita de cache: 1,25x (5 min) ou 2x (1 h).
    'opus':   {'entrada': 4.00, 'saida': 20.00, 'cache_leitura': 0.20, 'escrita_5m': 5.00, 'escrita_1h': 8.00},
    'sonnet': {'entrada': 2.00, 'saida': 10.00, 'cache_leitura': 0.10, 'escrita_5m': 2.50, 'escrita_1h': 4.00},
    'haiku':  {'entrada': 0.10, 'saida': 0.50, 'cache_leitura': 0.01, 'escrita_5m': 0.125, 'escrita_1h': 0.20},
    # OpenAI gpt-6.1-terra (Codex): sites de preço de terceiros; página oficial não consultada.
    'terra':  {'entrada': 1.00, 'saida': 5.00, 'cache_leitura': 0.05},
}


def familia(modelo):
    m = (modelo or '').lower()
    for f in ('opus', 'sonnet', 'haiku'):
        if f in m:
            return f
    return 'opus'


def custo_claude(arquivos, inicio=None, fim=None):
    """Custo em US$ lendo cada resposta, com o modelo e o tipo de escrita de cache dela."""
    total, vistos = 0.0, set()
    tok = defaultdict(int)
    for arq in arquivos:
        for d in ler_jsonl(arq):
            m = d.get('message') or {}
            u = m.get('usage')
            if d.get('type') != 'assistant' or not u:
                continue
            chave = m.get('id') or d.get('uuid')
            if chave in vistos:
                continue
            vistos.add(chave)
            t = ts(d.get('timestamp'))
            if (inicio and t < inicio) or (fim and t > fim):
                continue
            p = PRECOS[familia(m.get('model'))]
            cc = u.get('cache_creation') or {}
            w1h = cc.get('ephemeral_1h_input_tokens', 0)
            w5m = cc.get('ephemeral_5m_input_tokens', u.get('cache_creation_input_tokens', 0) - w1h)
            total += (u.get('input_tokens', 0) * p['entrada'] + u.get('output_tokens', 0) * p['saida']
                      + u.get('cache_read_input_tokens', 0) * p['cache_leitura']
                      + w5m * p['escrita_5m'] + w1h * p['escrita_1h']) / 1e6
            for k, v in (('entrada', u.get('input_tokens', 0)), ('saida', u.get('output_tokens', 0)),
                         ('cache_leitura', u.get('cache_read_input_tokens', 0)), ('escrita', w5m + w1h)):
                tok[k] += v
    return total, dict(tok)


def custo_codex(cx, precos):
    novos = cx.get('entrada', 0) - cx.get('entrada_cache', 0)
    return (novos * precos['entrada'] + cx.get('entrada_cache', 0) * precos['cache_leitura']
            + cx.get('saida', 0) * precos['saida']) / 1e6


def cmd_simular(a):
    regs = [r for r in ler_jsonl(DADOS)] if os.path.exists(DADOS) else []
    if a.desde:
        regs = [r for r in regs if r['inicio'][:10] >= a.desde]
    por_fase = defaultdict(lambda: {'exec': 0.0, 'exec_se_opus': 0.0, 'rev': 0.0, 'falhas': 0.0, 'n': 0})
    for r in regs:
        f = por_fase[r['fase']]
        f['n'] += 1
        c = 0.0
        if r.get('codex'):
            c = custo_codex(r['codex'], PRECOS['terra'])
            f['exec'] += c
            o = PRECOS['opus']
            f['exec_se_opus'] += custo_codex(r['codex'], {'entrada': o['entrada'], 'cache_leitura': o['cache_leitura'], 'saida': o['saida']})
        if r.get('agente'):
            arq = arquivo_subagente(r['agente'])
            if arq:
                c, _ = custo_claude([arq])
                f['rev'] += c
        if r['resultado'] != 'aprovado':
            f['falhas'] += c
    print('# Simulação de custo em preço de API (US$)\n')
    print('> **Simulação.** Os planos usados são assinaturas (cota por janela), não cobrança por token. '
          'Os valores abaixo aplicam o preço de tabela das APIs aos tokens medidos, para comparar os papéis.\n')
    print('| Entrega | Execuções | Executor (Codex) | Mesmo volume de tokens a preço de Opus | Revisor/análise (Opus) | Gasto em execuções não aprovadas | Total medido |')
    print('|---|---|---|---|---|---|---|')
    te = to = tr = tf = 0.0
    for fase, f in por_fase.items():
        tot = f['exec'] + f['rev']
        te += f['exec']; to += f['exec_se_opus']; tr += f['rev']; tf += f['falhas']
        print(f"| {fase} | {f['n']} | {f['exec']:.2f} | {f['exec_se_opus']:.2f} | {f['rev']:.2f} | {f['falhas']:.2f} | {tot:.2f} |")
    print(f"| **Total** | {len(regs)} | **{te:.2f}** | {to:.2f} | **{tr:.2f}** | {tf:.2f} | **{te + tr:.2f}** |")
    if regs:
        ini = min(ts(r['inicio']) for r in regs)
        fim = max(ts(r['fim']) for r in regs)
        oc, otok = custo_claude(transcricoes_orquestrador(), ini, fim)
        print(f"\n**Orquestrador (Claude Opus 5.5) no mesmo período** ({ini:%d/%m %H:%M}–{fim:%d/%m %H:%M} UTC): US$ {oc:.2f} "
              f"(saída {fmt(otok.get('saida', 0))}, leitura de cache {fmt(otok.get('cache_leitura', 0))}, escrita de cache {fmt(otok.get('escrita', 0))}, entrada {fmt(otok.get('entrada', 0))}).")
        print('O período inclui conversas, especificação e conferências de entregas fora da tabela.')
        geral = te + tr + oc
        print(f"\n**Soma do período:** US$ {geral:.2f} — executor {100*te/geral:.0f}%, revisor/análise {100*tr/geral:.0f}%, orquestrador {100*oc/geral:.0f}%.")
        if a.cambio:
            print(f"Em reais, com câmbio de R$ {a.cambio:.2f} por dólar (hipótese; ajuste para o do dia): R$ {geral * a.cambio:.2f}.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('codex-turnos'); c.add_argument('--desde'); c.set_defaults(f=cmd_codex_turnos)
    r = sub.add_parser('registrar')
    for k in ('fase', 'etapa', 'executor', 'modelo', 'inicio', 'fim', 'resultado'):
        r.add_argument('--' + k, required=True)
    r.add_argument('--causa', default='nenhuma'); r.add_argument('--pasta'); r.add_argument('--agente')
    r.add_argument('--cota-antes', type=float); r.add_argument('--cota-depois', type=float); r.add_argument('--obs', default='')
    r.set_defaults(f=cmd_registrar)
    s = sub.add_parser('relatorio'); s.add_argument('--desde'); s.set_defaults(f=cmd_relatorio)
    m = sub.add_parser('simular'); m.add_argument('--desde'); m.add_argument('--cambio', type=float); m.set_defaults(f=cmd_simular)
    a = ap.parse_args(); a.f(a)


if __name__ == '__main__':
    main()
