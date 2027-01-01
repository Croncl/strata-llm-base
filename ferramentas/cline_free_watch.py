#!/usr/bin/env python3
"""Roda o cline-free no quadro do projeto atual so enquanto o OpenRouter tiver cota gratis.

Uso, na pasta do projeto: python3 cline_free_watch.py [--testar]
"""
import json
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

CHAVES = Path.home() / ".local/share/cognoia/cline-free/settings/providers.json"
ESPERA = 900  # sem cota: tentar de novo em 15 min
BANCO = ".cognoia/quests.db"


def chave():
    def procura(o):
        if isinstance(o, str):
            return o if o.startswith("sk-or-") else None
        for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else []):
            if achada := procura(v):
                return achada
    achada = procura(json.loads(CHAVES.read_text()))
    if not achada:
        sys.exit("chave do OpenRouter nao encontrada em " + str(CHAVES))
    return achada


def cota():
    """(tem cota, motivo). Gasta um pedido gratis por consulta."""
    pedido = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps({"model": "openrouter/free", "max_tokens": 16,
                         "messages": [{"role": "user", "content": "ok"}]}).encode(),
        headers={"Authorization": "Bearer " + chave(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(pedido, timeout=60) as r:
            corpo = json.load(r)
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.read()[:200].decode(errors='replace')}"
    except (OSError, ValueError) as e:
        return False, f"sem resposta: {e}"
    return ("error" not in corpo), str(corpo.get("error", "ok"))[:200]


def consulta(sql):
    with sqlite3.connect(f"file:{BANCO}?mode=ro", uri=True) as c:
        return c.execute(sql).fetchall()


def ha_missao():
    """Aberta para o cline-free, ou devolvida a ele pelo revisor."""
    return bool(consulta(
        "select 1 from quests q where (status='open' and ',' || to_who || ',' like '%,cline-free,%')"
        " or (status='claimed' and holder='cline-free' and 'reject' = (select event from quest_events"
        " where seq=q.seq order by at desc, rowid desc limit 1)) limit 1"))


def devolver_sem_cota():
    """Reabre as que bloquearam porque a cota acabou no meio."""
    for (seq,) in consulta("select seq from quests where status='blocked' and holder='cline-free'"):
        nota = consulta(f"select note from quest_events where seq={int(seq)} and event='block'"
                        " order by at desc limit 1")
        if nota and "Rate limit exceeded" in nota[0][0]:
            subprocess.run(["cognoia", "quest", "reopen", f"Q-{seq}", "--as", "cline-free",
                            "-n", "cota gratis acabou; reaberta pelo cline-free-watch"])


def main():
    if "--testar" in sys.argv:
        print(cota())
        return
    if not Path(BANCO).exists():
        sys.exit("rode na pasta do projeto (nao achei " + BANCO + ")")
    while True:
        devolver_sem_cota()
        espera = 60
        if ha_missao():
            tem, motivo = cota()
            if tem:
                if subprocess.run(["cognoia", "quest", "run", "--to", "cline-free", "--once"]).returncode:
                    sys.exit("o runner do Cognoia terminou com erro; parei para nao gastar cota")
            else:
                espera = ESPERA
                print(time.strftime("%H:%M"), "sem cota, nenhuma missao pega:", motivo, flush=True)
        time.sleep(espera)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
