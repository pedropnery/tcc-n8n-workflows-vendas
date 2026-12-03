"""Sorteia 21 workflows novos para codificação manual, excluindo os 60 já sorteados.
Estratificação por propósito: a amostra combinada (59 + 21 = 80) fica proporcional ao corpus.
Semente fixa: 20261203."""
import random, collections, csv

# Entradas: caracterizacao.csv (corpus de 244, saída de caracterizacao.py) e amostra_codificacao.csv (1ª etapa, 60)
corpus = list(csv.DictReader(open("caracterizacao.csv", encoding="utf-8")))
ja = {int(r["ID"]) for r in csv.DictReader(open("amostra_codificacao.csv", encoding="utf-8"))}

prop_n = collections.Counter(r['proposito'] for r in corpus)
ja_n = collections.Counter(r['proposito'] for r in corpus if int(r['id']) in ja)
resto = [r for r in corpus if int(r['id']) not in ja]
N_TOTAL, N_NOVO = len(ja & {int(r['id']) for r in corpus}) + 21, 21

# alvo de cada estrato na amostra combinada (maiores restos), menos o que já foi sorteado
quota = {p: N_TOTAL * n / len(corpus) for p, n in prop_n.items()}
alvo = {p: int(q) for p, q in quota.items()}
for p in sorted(quota, key=lambda p: quota[p] - int(quota[p]), reverse=True)[:N_TOTAL - sum(alvo.values())]:
    alvo[p] += 1
falta = {p: max(0, alvo[p] - ja_n[p]) for p in prop_n}
# ajusta para somar exatamente 21 (prioriza estratos mais sub-representados)
disp = collections.Counter(r['proposito'] for r in resto)
falta = {p: min(v, disp[p]) for p, v in falta.items()}
while sum(falta.values()) > N_NOVO:
    p = max(falta, key=lambda p: (falta[p] > 0, ja_n[p] + falta[p] - quota[p])); falta[p] -= 1
while sum(falta.values()) < N_NOVO:
    p = min((p for p in prop_n if disp[p] > falta[p]), key=lambda p: ja_n[p] + falta[p] - quota[p]); falta[p] += 1

rng = random.Random(20261203)
sorteados = []
for p in sorted(falta):
    cand = sorted((r for r in resto if r['proposito'] == p), key=lambda r: int(r['id']))
    sorteados += rng.sample(cand, falta[p])
rng.shuffle(sorteados)

print('já sorteados no corpus:', len(ja & {int(r['id']) for r in corpus}), '| restantes:', len(resto))
print('estrato  corpus  já  novos  total80  proporcional')
for p in sorted(prop_n, key=lambda p: -prop_n[p]):
    print(f'{p:6} {prop_n[p]:6} {ja_n[p]:4} {falta[p]:5} {ja_n[p]+falta[p]:7} {quota[p]:12.1f}')
cols = ['id', 'titulo', 'proposito', 'usa_ia', 'n_nos', 'gatilho', 'nos_crm', 'I1_sem_tratamento_erro',
        'I2_sem_retentativa', 'I3_escrita_crm_sem_validacao', 'I4_ia_sem_supervisao', 'I5_segredo_embutido',
        'erro_silenciado', 'agente_com_ferramenta_crm', 'autor', 'url']
with open('amostra_codificacao_21.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['ordem'] + cols)
    for i, r in enumerate(sorteados, 1):
        w.writerow([i] + [int(r[c]) if c in ('id', 'n_nos') else r[c] for c in cols])
assert not ({int(r['id']) for r in sorteados} & ja) and len(sorteados) == 21
print([int(r['id']) for r in sorteados])
