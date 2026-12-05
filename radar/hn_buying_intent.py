#!/usr/bin/env python3
"""Radar determinístico (sem LLM, sem chave): busca no Hacker News (API pública Algolia) posts
dos últimos 7 dias com frases de intenção de compra. Saída: radar/out/hn-AAAA-MM-DD.json.
É só sinal bruto: o Pesquisador precisa validar antes de virar oportunidade."""
import datetime as dt
import json
import os
import time
import urllib.parse
import urllib.request

FRASES = ["I would pay for", "willing to pay", "looking for a tool", "is there a SaaS",
          "anyone know a service", "we pay for", "recommend a tool"]
desde = int(time.time()) - 7 * 86400
achados = {}
for f in FRASES:
    q = urllib.parse.urlencode({"query": f'"{f}"', "tags": "(story,comment)",
                                "numericFilters": f"created_at_i>{desde}", "hitsPerPage": 50})
    with urllib.request.urlopen(f"https://hn.algolia.com/api/v1/search_by_date?{q}", timeout=30) as r:
        for h in json.load(r)["hits"]:
            texto = (h.get("comment_text") or h.get("story_text") or h.get("title") or "")[:600]
            achados[h["objectID"]] = {"frase": f, "data": h["created_at"], "texto": texto,
                                      "url": f"https://news.ycombinator.com/item?id={h['objectID']}"}
    time.sleep(1)  # educado com a API
os.makedirs("radar/out", exist_ok=True)
saida = f"radar/out/hn-{dt.date.today()}.json"
with open(saida, "w", encoding="utf-8") as f:
    json.dump(sorted(achados.values(), key=lambda x: x["data"], reverse=True), f, ensure_ascii=False, indent=1)
print(saida, len(achados), "sinais")
