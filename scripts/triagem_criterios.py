"""Etapa 2 do funil: aplica os critérios de inclusão (CI) e exclusão (EX) aos 331 candidatos.
Entradas: candidatos_etapa1.csv (saída da etapa 1), pagos_indisponiveis.txt, pretriagem_out2026.txt.
Saídas: triagem_final.csv e funil.txt."""
import csv, collections

PROPOSITO = {  # CI3 — etapa do ciclo comercial automatizada
 "PROS":"Prospecção de novos leads/contas", "CAPT":"Captura de leads para o CRM",
 "ENRI":"Enriquecimento/validação de dados de leads e empresas", "QUAL":"Qualificação e roteamento de leads",
 "FOLL":"Follow-up e nutrição de leads", "REUN":"Chamadas e reuniões de vendas",
 "PIPE":"Gestão do pipeline, negócios e propostas", "RETE":"Retenção, renovação e upsell",
 "RELA":"Relatórios comerciais", "ASSI":"Assistente de CRM em linguagem natural",
 "SYNC":"Sincronização de dados comerciais do CRM", "APOI":"Material de apoio à venda",
 "REGI":"Registro de interações comerciais no CRM", "POSV":"Relacionamento pós-venda (onboarding, CSM, feedback, NPS, fidelização)",
}
EXCLUSAO = {  # ordem do funil: cada workflow conta só no primeiro critério em que falha
 "EX1":"Pago ou indisponível na biblioteca oficial",
 "EX2":"Não representa processo real (exemplo de 1–2 nós, servidor MCP genérico ou demonstração técnica)",
 "EX3":"Fora do domínio: suporte/chamados",
 "EX4":"Fora do domínio: RH/gestão de funcionários",
 "EX5":"Fora do domínio: operação de serviço (agendamento, execução de pedido)",
 "EX6":"Fora do domínio: financeiro/e-commerce sem registro da venda no CRM",
 "EX7":"Fora do domínio: marketing sem ação comercial no CRM (inclui influenciadores)",
 "EX8":"Fora do domínio: outro (jurídico, monitoramento, administração, produtividade)",
}
X_MAP = {"X-TRIV":"EX2","X-MCP":"EX2","X-SUP":"EX3","X-RH":"EX4","X-SERV":"EX5","X-OUTRO":"EX8"}

# Regras de fronteira (decididas com o autor em 24/11/2026), aplicadas aos casos "dúvida" da pré-triagem:
# R1 pós-venda comercial ENTRA (POSV); R2 financeiro/e-commerce entra só se escreve negócio/oportunidade no CRM;
# R3 cotação/agendamento entra só se for a conversão comercial; R4 sinal de contratação entra (prospecção);
# R5 marketing entra só se cria/atualiza lead ou negócio; influenciadores saem (reserva, se faltar volume);
# R6 contrato entra se for etapa do fechamento (atualiza o negócio).
FRONTEIRA = {
 # id: (decisão, código, regra, justificativa)
 "16214":("incluir","PIPE","R2","pagamento atualiza o negócio (deal) no HubSpot"),
 "10029":("incluir","PIPE","R2","fatura gera oportunidade no Salesforce"),
 "15873":("excluir","EX6","R2","trata falha de pagamento; não registra venda"),
 "14289":("excluir","EX6","R2","emissão e cobrança de faturas"),
 "10818":("excluir","EX6","R2","carrinho abandonado de e-commerce; CRM só como registro de contato"),
 "9526":("excluir","EX6","R2","pedido de comércio e fatura; não registra negócio"),
 "1777":("excluir","EX6","R2","cadastro de produto no Stripe"),
 "1776":("excluir","EX6","R2","sincroniza pagamentos como notas; não registra negócio"),
 "1468":("excluir","EX6","R2","fatura do Stripe atualiza contato; não registra negócio"),
 "1206":("excluir","EX6","R2","pedido de loja virtual; CRM só recebe o contato"),
 "16710":("incluir","PIPE","R3","cotação de frete enviada ao prospect é a proposta comercial"),
 "16385":("incluir","PIPE","R3","cotação de frete enviada ao prospect é a proposta comercial"),
 "15103":("incluir","FOLL","R3","recupera chamada perdida e atualiza a oportunidade"),
 "14164":("excluir","EX5","R3","execução de pedido de serviço já vendido"),
 "16226":("incluir","PROS","R4","sinal de contratação usado para priorizar contas"),
 "14147":("excluir","EX7","R5","campanha de e-mail; só consulta contatos"),
 "12124":("excluir","EX7","R5","relatório de marketing (Ads/Analytics)"),
 "10149":("excluir","EX7","R5","desempenho de canais de marketing"),
 "6219":("excluir","EX7","R5","campanha multicanal; só consulta registros"),
 "12659":("incluir","PIPE","R6","aprovação de contrato atualiza o negócio"),
 "17686":("excluir","EX8","-","inteligência competitiva; CRM periférico"),
 "8088":("excluir","EX8","-","inscrição de participantes de evento (ONG)"),
 "4100":("excluir","EX8","-","administração da base (exclusão em massa)"),
 "7365":("incluir","ENRI","-","grava descrição estruturada na empresa do CRM"),
 "13536":("excluir","EX2","-","demonstração técnica de padrão de sincronização"),
 "1807":("excluir","EX3","-","encaminha chamado do Zendesk; objetivo é suporte"),
 "1806":("excluir","EX3","-","encaminha chamado do Zendesk; objetivo é suporte"),
}

# Correções da verificação humana (30/11/2026) e da codificação manual (12659, 02/12/2026):
# prevalecem sobre a pré-triagem e as regras acima.
VERIFICACAO = {
 "5936":("excluir","EX7","R5","campanha de fidelização: só lê o CRM e envia oferta por e-mail (corrigido na verificação humana)"),
 "4648":("excluir","EX5","-","ordem de serviço de campo/frota; sem etapa de venda (recodificado na verificação humana)"),
 "12659":("excluir","EX2","CI4","fluxo incompleto: sem gatilho e atualização do negócio vazia (excluído na codificação manual)"),
}

def main():
    cand = list(csv.DictReader(open("candidatos_etapa1.csv", encoding="utf-8")))
    pagos = set(" ".join(l for l in open("pagos_indisponiveis.txt") if not l.startswith("#")).split())
    pt = {l.split()[0]: l.split()[1] for l in open("pretriagem_out2026.txt") if l[0].isdigit()}
    out = []
    for r in cand:
        i = r["id"]; c = pt.get(i)
        fronteira = bool(c and c.startswith("D-"))
        if i in pagos: dec, cod, regra, mot = "excluir", "EX1", "-", EXCLUSAO["EX1"]
        elif i in VERIFICACAO: dec, cod, regra, mot = VERIFICACAO[i]
        elif int(r["n_nos"]) < 3: dec, cod, regra, mot = "excluir", "EX2", "CI4", "menos de 3 nós funcionais"
        elif c in X_MAP: dec, cod, regra, mot = "excluir", X_MAP[c], "-", EXCLUSAO[X_MAP[c]]
        elif c == "D-POS": dec, cod, regra, mot = "incluir", "POSV", "R1", PROPOSITO["POSV"]
        elif c == "D-INFL": dec, cod, regra, mot = "excluir", "EX7", "R5", "descoberta/gestão de influenciadores (reserva)"
        elif i in FRONTEIRA: dec, cod, regra, mot = FRONTEIRA[i]
        elif c in PROPOSITO: dec, cod, regra, mot = "incluir", c, "-", PROPOSITO[c]
        else: raise SystemExit(f"sem regra para {i} ({c})")
        out.append({**r, "decisao": dec, "codigo": cod, "regra": regra, "motivo": mot,
                    "caso_fronteira": fronteira, "codigo_pretriagem": c or "PAGO"})
    with open("triagem_final.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    # funil
    cnt = collections.Counter(r["codigo"] for r in out if r["decisao"] == "excluir")
    n = len(out); lines = [f"Candidatos (etapa 1): {n}"]
    for k in EXCLUSAO:
        if cnt[k]: n -= cnt[k]; lines.append(f"  − {cnt[k]:>3}  {k}  {EXCLUSAO[k]}  → restam {n}")
    lines.append(f"Corpus final: {n}")
    inc = [r for r in out if r["decisao"] == "incluir"]
    lines.append("\nPropósito comercial (CI3) no corpus:")
    for k, v in collections.Counter(r["codigo"] for r in inc).most_common(): lines.append(f"  {v:>3}  {PROPOSITO[k]}")
    a = collections.Counter(r["autor"] for r in inc)
    lines.append(f"\nAutores distintos no corpus: {len(a)}; top 3: {a.most_common(3)} "
                 f"(= {sum(v for _,v in a.most_common(3))/len(inc):.0%} do corpus)")
    lines.append(f"Casos de fronteira resolvidos por regra: {sum(r['caso_fronteira'] for r in out)} "
                 f"({sum(r['caso_fronteira'] and r['decisao']=='incluir' for r in out)} incluídos)")
    open("funil.txt", "w", encoding="utf-8").write("\n".join(lines)); print("\n".join(lines))
if __name__ == "__main__": main()
