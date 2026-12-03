"""Sorteia a amostra de verificação humana: 15 incluídos claros, 15 excluídos claros, 15 casos de fronteira.
EX1 (pago) fica de fora: é verificação factual, não julgamento."""
import csv, random
SEMENTE = 20261124
rows = list(csv.DictReader(open("triagem_final.csv", encoding="utf-8")))
rnd = random.Random(SEMENTE)
inc = [r for r in rows if r["decisao"]=="incluir" and r["caso_fronteira"]=="False"]
exc = [r for r in rows if r["decisao"]=="excluir" and r["caso_fronteira"]=="False" and r["codigo"]!="EX1"]
fro = [r for r in rows if r["caso_fronteira"]=="True"]
print("populações:", len(inc), len(exc), len(fro))
amostra = [("incluído claro", r) for r in rnd.sample(inc,15)] + [("excluído claro", r) for r in rnd.sample(exc,min(15,len(exc)))] + [("fronteira", r) for r in rnd.sample(fro,15)]
with open("amostra_verificacao.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["grupo","id","titulo","link","categorias","decisao_claude","codigo","motivo","regra","concorda (sim/não)","se não, sua decisão e motivo"])
    for g,r in amostra: w.writerow([g,r["id"],r["titulo"],r["url"],r["categorias"],r["decisao"],r["codigo"],r["motivo"],r["regra"],"",""])
print("amostra:", len(amostra))
