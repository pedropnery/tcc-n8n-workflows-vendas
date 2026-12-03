"""Caracterização estrutural e pré-codificação (indicadores automáticos) dos workflows do corpus.
Uso: python3 caracterizacao.py <pasta_do_repo>   (lê triagem_final.csv; escreve caracterizacao.csv e caracterizacao_resumo.txt)
Os indicadores I1–I5 são candidatos a antipadrão detectáveis no JSON; a confirmação é feita na codificação manual.
Versão 2: inclui as sete correções de regra descritas na Seção 3.6.4 da monografia (marcadas "correção N" no código)."""
import csv, glob, json, os, re, sys, collections, statistics

CRM = re.compile(r"^(hubspot|salesforce|highLevel|pipedrive|zohoCrm|freshworksCrm|copper|agileCrm|keap|affinity|salesmate|"
                 r"sugarCrm|attio|folk|twenty|microsoftDynamicsCrm|bitrix24|insightly|capsule|vtigerNode|vtiger|streak|sinergiaCrm|close)(Trigger|Tool)?$")
WRITE_OP = re.compile(r"create|update|upsert|delete|add|move|set|insert|log", re.I)
FILTERS = {"if", "filter", "switch", "removeDuplicates"}
HITL_TYPES = {"form"}  # formulário intermediário; Wait só conta se retomado por webhook/formulário
TRIGGER = re.compile(r"(Trigger|^webhook|^cron|^interval)$")
SEGREDO = re.compile(r"(sk-[A-Za-z0-9_-]{20,}|xox[bp]-[A-Za-z0-9-]{10,}|pat-[a-z0-9]{2,}-[A-Za-z0-9-]{20,}|"
                     r"Bearer\s+[A-Za-z0-9._-]{24,}|AIza[0-9A-Za-z_-]{30,}|"
                     r"(api[_-]?key|token|secret)[\"']?\s*[:=]\s*[\"'][A-Za-z0-9._-]{20,}[\"'])", re.I)
PLACEHOLDER = re.compile(r"your|xxxx|example|placeholder|<|\{\{", re.I)

CRM_API = re.compile(r"api\.hubapi\.com|salesforce\.com|pipedrive\.com|zohoapis|leadconnectorhq|gohighlevel|attio\.com|freshsales|keap", re.I)
AI_API = re.compile(r"api\.openai\.com|generativelanguage\.googleapis|api\.anthropic\.com|api\.groq\.com|openrouter\.ai|api\.mistral\.ai|api\.deepseek", re.I)
def short(t): return t.split(".")[-1]
def url_of(n): return str(n.get("parameters", {}).get("url", ""))
def is_ai(t, n=None):
    if n is not None and short(t) == "httpRequest": return bool(AI_API.search(url_of(n)))  # IA chamada por HTTP (correção 3)
    return "langchain" in t or re.search(r"openAi|gemini|anthropic|mistral|groq|deepSeek|ollama", t, re.I) is not None
# Nós internos: não chamam serviço externo, então retentativa neles não protege nenhuma chamada (correção 6)
INTERNOS = {"wait", "splitInBatches", "set", "if", "switch", "filter", "merge", "code", "function", "functionItem", "noOp",
            "stickyNote", "itemLists", "removeDuplicates", "aggregate", "splitOut", "sort", "limit", "summarize", "dateTime",
            "renameKeys", "compareDatasets", "crypto", "html", "markdown", "xml", "stopAndError", "respondToWebhook",
            "executeWorkflow", "executionData", "form", "start", "outputParserStructured", "outputParserAutofixing",
            "outputParserItemList", "memoryBufferWindow", "toolThink", "toolCode", "toolWorkflow"}
def chama_servico_externo(n):
    s = short(n["type"])
    return not (s in INTERNOS or s.lower().endswith("trigger") or s in ("webhook", "cron", "interval"))
def is_placeholder(valor):  # texto de exemplo no lugar da credencial (correção 7: inclui letra única repetida, ex. "ZZZZ...")
    return bool(PLACEHOLDER.search(valor)) or len(set(re.sub(r"[^A-Za-z0-9]", "", valor.split("=")[-1].split(":")[-1]))) <= 1
def is_filter(n):  # validação/deduplicação antes da escrita (correção 1)
    s = short(n["type"]); p = n.get("parameters", {})
    return (s in FILTERS or (s == "itemLists" and p.get("operation") == "removeDuplicates")
            or (s == "merge" and (p.get("mode") == "removeKeyMatches" or p.get("joinMode") == "keepNonMatches")))

def analisa(j):
    nodes = [n for n in j.get("nodes", []) if short(n["type"]) != "stickyNote" and not n.get("disabled")]
    by = {n["name"]: n for n in nodes}
    conn = j.get("connections", {}) or {}
    parents = collections.defaultdict(set); tools_of = collections.defaultdict(set)
    for src, outs in conn.items():
        for ctype, lists in (outs or {}).items():
            for lst in lists or []:
                for e in lst or []:
                    if ctype == "main": parents[e["node"]].add(src)
                    elif ctype == "ai_tool": tools_of[e["node"]].add(src)
    def ancestors(name):
        seen, stack = set(), [name]
        while stack:
            for p in parents[stack.pop()]:
                if p not in seen: seen.add(p); stack.append(p)
        return seen
    def crm_write(n):
        s = short(n["type"]); p = n.get("parameters", {})
        if s == "httpRequest":  # escrita no CRM chamando a API direto (correção 2)
            return bool(CRM_API.search(url_of(n))) and str(p.get("method", "GET")).upper() in ("POST", "PUT", "PATCH", "DELETE")
        m = CRM.match(s)
        if not m or m.group(2): return False
        op = p.get("operation")
        if str(p.get("resource", "")) in ("search", "query", "user") or "query" in p or "query_field" in p: return False  # leitura (correção 4)
        return op is None or bool(WRITE_OP.search(str(op)))  # operação omitida = padrão do nó (create/upsert)
    def hitl(n):
        s = short(n["type"]); op = str(n.get("parameters", {}).get("operation", ""))
        resume = str(n.get("parameters", {}).get("resume", ""))
        if s == "form" and op == "completion": return False  # tela final, não aprovação (correção 5)
        return s in HITL_TYPES or op == "sendAndWait" or (s == "wait" and resume in ("webhook", "form"))
    types = [short(n["type"]) for n in nodes]
    triggers = [s for s in types if TRIGGER.search(s) or s in ("manualTrigger", "scheduleTrigger", "chatTrigger")]
    writes = [n for n in nodes if crm_write(n)]
    ai_nodes = {n["name"] for n in nodes if is_ai(n["type"], n)}
    agents_with_crm_tool = [a for a, ts in tools_of.items() if any(CRM.match(short(by[t]["type"])) for t in ts if t in by)]
    has_hitl = any(hitl(n) for n in nodes)
    # I1 tratamento de erro
    err = (bool((j.get("settings") or {}).get("errorWorkflow")) or "errorTrigger" in types
           or any(n.get("onError") in ("continueErrorOutput",) for n in nodes))
    err_silencioso = any(n.get("onError") == "continueRegularOutput" or n.get("continueOnFail") for n in nodes)
    # I2 retentativa
    externos = [n for n in nodes if short(n["type"]) in ("httpRequest",) or (CRM.match(short(n["type"])) and not CRM.match(short(n["type"])).group(2))]
    retry = any(n.get("retryOnFail") and chama_servico_externo(n) for n in nodes)  # correção 6
    # I3 escrita no CRM sem filtro/condição antes
    w_sem_val = [w["name"] for w in writes if "upsert" not in str(w.get("parameters", {}).get("operation", ""))
                 and not any(is_filter(by[a]) for a in ancestors(w["name"]) if a in by)]  # upsert por chave = conferência
    # I4 IA com efeito no CRM sem supervisão humana
    ia_escreve = bool(agents_with_crm_tool) or any(ai_nodes & ancestors(w["name"]) for w in writes)
    # I5 segredo embutido
    segredos = [m.group(0)[:12] + "…" for n in nodes for m in SEGREDO.finditer(json.dumps(n.get("parameters", {})))
                if not is_placeholder(m.group(0))]  # correção 7
    return dict(
        n_nos=len(nodes), n_tipos=len(set(types)), gatilho="; ".join(sorted(set(triggers))) or "nenhum",
        usa_ia="sim" if ai_nodes else "não", agente_com_ferramenta_crm="sim" if agents_with_crm_tool else "não",
        escritas_crm=len(writes), ramificacoes=sum(1 for s in types if s in FILTERS),
        I1_sem_tratamento_erro="sim" if not err else "não", erro_silenciado="sim" if err_silencioso else "não",
        I2_sem_retentativa="sim" if (externos and not retry) else ("não" if retry else "n/a"),
        I3_escrita_crm_sem_validacao="sim" if w_sem_val else ("não" if writes else "n/a"),
        I4_ia_sem_supervisao="sim" if (ia_escreve and not has_hitl) else ("não" if ia_escreve else "n/a"),
        I5_segredo_embutido="sim" if segredos else "não", tem_supervisao_humana="sim" if has_hitl else "não")

def main(repo):
    corpus = [r for r in csv.DictReader(open("triagem_final.csv", encoding="utf-8")) if r["decisao"] == "incluir"]
    out = []
    for r in corpus:
        d = glob.glob(os.path.join(repo, "workflows", f"*-{r['id']}"))[0]
        j = json.load(open([f for f in glob.glob(d + "/*.json") if "metada-" not in os.path.basename(f)][0], encoding="utf-8"))
        out.append({"id": r["id"], "titulo": r["titulo"], "url": r["url"], "autor": r["autor"], "proposito": r["codigo"],
                    "nos_crm": r["nos_crm"], **analisa(j)})
    with open("caracterizacao.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    N = len(out); L = [f"Workflows caracterizados: {N}"]
    nn = [o["n_nos"] for o in out]
    L.append(f"Nós funcionais: mediana {statistics.median(nn)}, média {statistics.mean(nn):.1f}, mín {min(nn)}, máx {max(nn)}")
    for k in ("usa_ia", "agente_com_ferramenta_crm", "tem_supervisao_humana", "erro_silenciado"):
        L.append(f"{k}: {sum(o[k]=='sim' for o in out)} ({sum(o[k]=='sim' for o in out)/N:.0%})")
    g = collections.Counter(x for o in out for x in o["gatilho"].split("; "))
    L.append("Gatilhos: " + ", ".join(f"{k} {v}" for k, v in g.most_common(8)))
    for k in [c for c in out[0] if c.startswith("I")]:
        c = collections.Counter(o[k] for o in out); base = c["sim"] + c["não"]
        L.append(f"{k}: sim {c['sim']} de {base} aplicáveis ({c['sim']/base:.0%})" + (f"; n/a {c['n/a']}" if c["n/a"] else ""))
    open("caracterizacao_resumo.txt", "w", encoding="utf-8").write("\n".join(L)); print("\n".join(L))
if __name__ == "__main__": main(sys.argv[1])
