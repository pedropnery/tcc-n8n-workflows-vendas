"""Etapa 1 da codificação manual: sorteia 60 workflows, estratificados pelo propósito comercial (alocação proporcional).
Semente fixa: 20261125.
O sorteio foi feito sobre o corpus de 245 workflows então vigente. O 12659 foi excluído depois, na própria
codificação manual (fluxo incompleto; ver triagem_criterios.py), e o corpus final ficou com 244. Para reproduzir
o sorteio exatamente, a base do sorteio é o corpus final mais o 12659 (propósito PIPE), na ordem de triagem_final.csv.
Entradas: triagem_final.csv, caracterizacao.csv. Saída: amostra_codificacao.csv (indicadores da versão 2 do script)."""
import csv, random, collections
SEMENTE, N = 20261125, 60
EXCLUIDO_NA_CODIFICACAO = {"12659": "PIPE"}

tri = list(csv.DictReader(open("triagem_final.csv", encoding="utf-8")))
base = [(r["id"], r["codigo"] if r["decisao"] == "incluir" else EXCLUIDO_NA_CODIFICACAO[r["id"]])
        for r in tri if r["decisao"] == "incluir" or r["id"] in EXCLUIDO_NA_CODIFICACAO]
car = {r["id"]: r for r in csv.DictReader(open("caracterizacao.csv", encoding="utf-8"))}
titulo = {r["id"]: (r["titulo"], r["url"]) for r in tri}

rnd = random.Random(SEMENTE); grupos = collections.defaultdict(list)
for i, p in base: grupos[p].append(i)
cota = {k: max(1, round(N * len(v) / len(base))) for k, v in grupos.items()}
while sum(cota.values()) > N: cota[max(cota, key=lambda k: cota[k])] -= 1
while sum(cota.values()) < N: cota[max(grupos, key=lambda k: len(grupos[k]) / cota[k])] += 1
amostra = [(i, k) for k in sorted(grupos) for i in rnd.sample(grupos[k], cota[k])]

IND = ["I1_sem_tratamento_erro", "I2_sem_retentativa", "I3_escrita_crm_sem_validacao", "I4_ia_sem_supervisao",
       "I5_segredo_embutido", "erro_silenciado", "usa_ia", "n_nos"]
with open("amostra_codificacao.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["ID", "Título", "Propósito"] + IND + ["Observação", "Link"])
    for i, p in amostra:
        c = car.get(i)
        w.writerow([i, titulo[i][0], p] + ([c[k] for k in IND] if c else [""] * len(IND))
                   + ["" if c else "excluído do corpus na codificação manual (fluxo incompleto)", titulo[i][1]])
print(len(amostra), "sorteados;", sum(i in car for i, _ in amostra), "permanecem no corpus final")
