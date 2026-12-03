"""Etapa 1 do funil: repositório espelho -> workflows legíveis -> candidatos com nó nativo de CRM.
Uso: python3 etapa1_candidatos.py <pasta_do_repo> <saida.csv>
Snapshot usado: nusquama/n8nworkflows.xyz @ 8f99a69 (01/10/2026)."""
import json, glob, os, re, sys, csv, collections

CRM_BASE = ["hubspot","salesforce","highLevel","pipedrive","zohoCrm","freshworksCrm","copper",
            "agileCrm","keap","affinity","salesmate","sugarCrm",
            "close","attio","folk","twenty","microsoftDynamicsCrm","bitrix24","insightly","capsule",
            "vtigerNode","vtiger","streak","sinergiaCrm"]  # odoo fica de fora: é ERP, não CRM
def crm_nodes(types):
    out=set()
    for t in types:
        short=t.split(".")[-1]
        base=re.sub(r"(Trigger|Tool)$","",short)
        if base in CRM_BASE: out.add(short)
    return sorted(out)

def main(repo, out):
    rows=[]; stats=collections.Counter()
    for d in sorted(glob.glob(os.path.join(repo,"workflows","*"))):
        stats["pastas"]+=1
        meta=glob.glob(os.path.join(d,"metada-*.json"))
        wf=[f for f in glob.glob(os.path.join(d,"*.json")) if not os.path.basename(f).startswith("metada-")]
        if not meta: stats["sem_metadados"]+=1; continue
        try: m=json.load(open(meta[0],encoding="utf-8"))
        except Exception: stats["metadados_invalidos"]+=1; continue
        wid=re.search(r"metada-(\d+)",meta[0]).group(1)
        nodes=None
        if wf:
            try:
                j=json.load(open(wf[0],encoding="utf-8")); nodes=j.get("nodes")
            except Exception: nodes=None
        legivel = bool(nodes)
        if legivel: stats["legiveis"]+=1
        types=[n.get("type","") for n in (nodes or [])] or list((m.get("nodeTypes") or {}).keys())
        crm=crm_nodes(types)
        func=[n for n in (nodes or []) if n.get("type")!="n8n-nodes-base.stickyNote"]
        rows.append(dict(id=wid, titulo=os.path.basename(d).rsplit("-",1)[0].strip(),
            autor=m.get("user_username",""), url=m.get("url_n8n","").strip(),
            categorias="; ".join(c["name"] for c in m.get("categories",[])),
            nos_crm="; ".join(crm), json_disponivel=legivel, n_nos=len(func),
            n_tipos=len(set(n.get("type") for n in func))))
    cand=[r for r in rows if r["nos_crm"] and r["json_disponivel"]]  # CI2: JSON legível
    stats["com_no_crm_qualquer"]=sum(1 for r in rows if r["nos_crm"]); stats["candidatos_crm_com_json"]=len(cand)
    with open(out,"w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(cand[0].keys())); w.writeheader(); w.writerows(cand)
    for k,v in stats.items(): print(f"{k}: {v}")
if __name__=="__main__": main(sys.argv[1], sys.argv[2])
