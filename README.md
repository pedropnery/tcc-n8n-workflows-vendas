# Como automações de vendas são construídas na prática: mineração de workflows públicos do n8n

Dados e código do Trabalho de Conclusão de Curso de **Pedro Paulo Nery de Oliveira**
(Engenharia de Software, Instituto de Computação, Universidade Federal do Amazonas, 2026).
Orientador: Prof. Dr. Moisés Gomes de Carvalho.

O estudo seleciona workflows públicos de vendas e CRM da biblioteca de templates do n8n, caracteriza a estrutura
de cada um por análise estática do JSON e verifica, com codificação manual, os indicadores de antipadrão usados
para montar o catálogo da monografia.

## Estrutura

```
scripts/   código (Python 3, só biblioteca padrão)
dados/     entradas manuais, saídas dos scripts e planilha de codificação
```

## Fonte dos workflows

Espelho público da biblioteca de templates do n8n, fixado no snapshot de 01/10/2026:

```
git clone https://github.com/nusquama/n8nworkflows.xyz repo
cd repo && git checkout 8f99a696815c9a3e16903c5e4ff22755cbe5ee7c && cd ..
```

Os JSONs dos workflows não são copiados para este repositório; todos os scripts os leem do espelho.

## Reprodução, na ordem

Rodar de dentro de `dados/`, com o espelho em `../repo`:

| # | Comando | Saída | Seção da monografia |
|---|---------|-------|---------------------|
| 1 | `python3 ../scripts/etapa1_candidatos.py ../repo candidatos_etapa1.csv` | 331 candidatos com nó nativo de CRM | 3.4.1 |
| 2 | `python3 ../scripts/triagem_criterios.py` | `triagem_final.csv`, `funil.txt` (corpus de **244**) | 3.4.2 a 3.4.5 |
| 3 | `python3 ../scripts/amostra_verificacao.py` | `amostra_verificacao.csv` (45, semente 20261124) | 3.4.4 |
| 4 | `python3 ../scripts/caracterizacao.py ../repo` | `caracterizacao.csv`, `caracterizacao_resumo.txt` (indicadores I1–I5) | 3.5 e Cap. 4 |
| 5 | `python3 ../scripts/amostra_codificacao.py` | `amostra_codificacao.csv` (1ª etapa, 60, semente 20261125) | 3.6.1 |
| 6 | `python3 ../scripts/amostra_codificacao_21.py` | `amostra_codificacao_21.csv` (2ª etapa, 21, semente 20261203) | 3.6.1 |
| 7 | `python3 ../scripts/resumo_fluxo.py ../repo amostra_codificacao.csv resumo_fluxo_etapa1.csv` (e o mesmo com `amostra_codificacao_21.csv`) | resumo legível de cada fluxo, usado na codificação manual | 3.6.2 |

Valores esperados em `caracterizacao_resumo.txt`: I1 224/244, I2 223/234, I3 48/186, I4 95/95, I5 0/244 e erro silenciado em 33.

## Entradas manuais

Estas entradas não podem ser derivadas do espelho e acompanham os scripts:

- `pagos_indisponiveis.txt`: os 34 templates pagos ou indisponíveis, verificados em n8n.io em 03/10/2026.
- `pretriagem_out2026.txt`: o código de propósito atribuído na pré-triagem assistida por LLM (03/10/2026).
- As regras de fronteira R1–R6 e as correções da verificação humana, no topo de `triagem_criterios.py`.

## Versão 2 do script de caracterização

A codificação manual da 1ª etapa revelou erros de regra no script. As sete correções, descritas na Seção 3.6.4, estão
marcadas como `correção N` no código de `caracterizacao.py`:

1. Remoção de duplicados (Remove Duplicates, Item Lists, Merge) e *upsert* por chave contam como conferência antes da escrita (I3).
2. Escrita no CRM feita por chamada HTTP direta à API conta como escrita (I3/I4).
3. Chamada HTTP a uma API de IA conta como uso de IA.
4. Operações de leitura (busca, consulta) não contam como escrita no CRM.
5. A tela final de formulário (*Form completion*) não é aprovação humana.
6. Retentativa só conta em nós que chamam serviço externo (I2).
7. Um valor de uma única letra repetida é texto de exemplo, não credencial (I5).

## Observações sobre reprodutibilidade

- **Workflow 12659.** O sorteio da 1ª etapa foi feito sobre o corpus então vigente, de 245 workflows. O 12659 foi
  excluído depois, na própria codificação manual, por ser um fluxo incompleto. `amostra_codificacao.py` refaz o
  sorteio sobre o corpus final mais o 12659 e reproduz exatamente os mesmos 60. Desses, 59 permanecem no corpus.
- **Amostra de verificação.** `amostra_verificacao.csv` é o arquivo usado na verificação humana, com as decisões
  da triagem antes das correções (4648 e 5936). Rodar o script de novo sorteia os mesmos 45, mas já mostra as decisões
  corrigidas.
- **Scripts com assistente de IA.** Os scripts foram escritos com o apoio de um assistente de IA (Claude), como
  declarado na Seção 3.5. Os resultados foram conferidos pela codificação manual descrita na monografia.

## Planilha

`dados/planilha_tcc_n8n.xlsx` reúne a triagem completa, a verificação, a caracterização dos 244 workflows e a
codificação manual das duas etapas (59 + 21).
