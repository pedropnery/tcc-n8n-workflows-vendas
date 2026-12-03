"""Gera um resumo legível do fluxo (nós em ordem de execução) para cada workflow de uma amostra de codificação.
Uso: python3 resumo_fluxo.py <pasta_do_repo> [amostra.csv] [saida.csv]   (padrão: amostra_codificacao.csv → resumo_fluxo.csv)
Marca os nós de IA, de escrita no CRM, de condição e de aprovação, para apoiar a codificação manual."""
import csv, glob, json, collections, re, sys, os
CRM = re.compile(r"^(hubspot|salesforce|highLevel|pipedrive|zohoCrm|freshworksCrm|copper|agileCrm|keap|attio|vtigerNode|streak|sinergiaCrm)(Tool)?$")
def rotulo(n):
    t = n["type"].split(".")[-1]; p = n.get("parameters", {}); op = p.get("operation"); res = p.get("resource")
    nome = n["name"]
    if CRM.match(t):
        acao = op or "create/upsert (padrão)"
        return f"[CRM {t}{':'+res if res else ''} {acao}] \"{nome}\""
    if "langchain" in n["type"] or re.search(r"openAi|gemini|groq", t, re.I): return f"[IA {t}] \"{nome}\""
    if t in ("if", "filter", "switch"): return f"[{t.upper()}] \"{nome}\""
    if op == "sendAndWait": return f"[APROVAÇÃO {t}] \"{nome}\""
    if n.get("onError") == "continueErrorOutput": return f"[{t} c/ saída de erro] \"{nome}\""
    return f"[{t}] \"{nome}\""
def resumo(j):
    nodes = {n["name"]: n for n in j["nodes"] if n["type"].split(".")[-1] != "stickyNote" and not n.get("disabled")}
    nxt = collections.defaultdict(list); indeg = collections.Counter(); sub = collections.defaultdict(list)
    for s, outs in (j.get("connections") or {}).items():
        for ct, lists in (outs or {}).items():
            for lst in lists or []:
                for e in lst or []:
                    if s not in nodes or e["node"] not in nodes: continue
                    if ct == "main": nxt[s].append(e["node"]); indeg[e["node"]] += 1
                    else: sub[e["node"]].append(s)
    subnodes = {s for v in sub.values() for s in v}
    fila = [n for n in nodes if indeg[n] == 0 and n not in subnodes]; vistos = []; seen = set()
    while fila:
        n = fila.pop(0)
        if n in seen: continue
        seen.add(n); vistos.append(n)
        for m in nxt[n]:
            indeg[m] -= 1
            if indeg[m] <= 0: fila.append(m)
    vistos += [n for n in nodes if n not in seen and n not in subnodes]
    partes = []
    for n in vistos:
        r = rotulo(nodes[n])
        if sub[n]: r += " {usa: " + ", ".join(rotulo(nodes[s]) for s in sub[n]) + "}"
        partes.append(r)
    return " → ".join(partes)
if __name__ == "__main__":
    repo = sys.argv[1]; amostra = sys.argv[2] if len(sys.argv) > 2 else "amostra_codificacao.csv"
    saida = sys.argv[3] if len(sys.argv) > 3 else "resumo_fluxo.csv"
    ids = [r.get("ID") or r.get("id") for r in csv.DictReader(open(amostra, encoding="utf-8"))]
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["ID", "Resumo do fluxo"])
        for i in ids:
            pastas = glob.glob(os.path.join(repo, "workflows", f"*-{i}"))
            if not pastas: print(f"aviso: workflow {i} não encontrado no repositório"); continue
            j = json.load(open([x for x in glob.glob(pastas[0] + "/*.json") if "metada-" not in os.path.basename(x)][0], encoding="utf-8"))
            w.writerow([i, resumo(j)])
