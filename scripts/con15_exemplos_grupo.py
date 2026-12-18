# ===== CON-13 / CON-15 — Exemplos para decidir a regra do grupo e do negativo difícil =====
# Rodar na mesma sessão do Colab, depois de con15_medicao_ncm.py e con15_ncm_modal.py (usa `it`).
# Mostra só descrições (sem CNPJ nem loja). Semente fixa: os exemplos se repetem a cada execução.
import random
import pandas as pd

SEMENTE = 20261213
N_PARES = 40
N_GRUPOS = 15

g = it.copy()
N_PARES_MAX_TENTATIVAS = 20000
g["p7"] = g["gtin"].str.zfill(13).str[:7]
g["grupo"] = g["p7"] + "|" + g["cat4"]
itens_por_grupo = {k: sub[["raiz", "gtin", "cat8", "desc"]].to_dict("records") for k, sub in g.groupby("grupo")}

def elegivel(itens, mesmo_ncm8):
    """O grupo tem pelo menos um par de redes diferentes e GTINs diferentes (e mesmo NCM8, se exigido)?"""
    if len({x["gtin"] for x in itens}) < 2 or len({x["raiz"] for x in itens}) < 2:
        return False
    if not mesmo_ncm8:
        return True
    por_cat8 = pd.DataFrame(itens).groupby("cat8").agg(g=("gtin", "nunique"), r=("raiz", "nunique"))
    return bool(((por_cat8["g"] >= 2) & (por_cat8["r"] >= 2)).any())

def sortear_par(itens, mesmo_ncm8, rng, tentativas=200):
    for _ in range(tentativas):
        a, b = rng.sample(itens, 2)
        if a["raiz"] != b["raiz"] and a["gtin"] != b["gtin"] and (not mesmo_ncm8 or a["cat8"] == b["cat8"]):
            return a, b
    return None

def amostra(mesmo_ncm8, n, rng):
    # Um grupo sorteado por vez (todos os grupos com a mesma chance) e um par aleatório dentro dele:
    # imita a amostragem com limite por grupo, em que grupos grandes não dominam.
    grupos = [k for k, v in itens_por_grupo.items() if elegivel(v, mesmo_ncm8)]
    linhas, tent = [], 0
    while len(linhas) < n and grupos and tent < N_PARES_MAX_TENTATIVAS:
        tent += 1
        k = rng.choice(grupos)
        par = sortear_par(itens_por_grupo[k], mesmo_ncm8, rng)
        if par:
            a, b = par
            linhas.append({"grupo": k, "ncm8_A": a["cat8"], "ncm8_B": b["cat8"], "descricao_A": a["desc"], "descricao_B": b["desc"]})
    return len(grupos), pd.DataFrame(linhas)

pd.set_option("display.max_colwidth", 48, "display.width", 250)

# Pergunta 1: o prefixo junta marcas ou empresas diferentes? Grupos sorteados (não só os grandes).
rng = random.Random(SEMENTE)
candidatos = [k for k, v in itens_por_grupo.items() if len({x["gtin"] for x in v}) >= 2]
print(f"PERGUNTA 1 — {N_GRUPOS} grupos sorteados entre {len(candidatos)} com 2+ GTINs (até 6 GTINs de cada)\n")
for k in rng.sample(candidatos, min(N_GRUPOS, len(candidatos))):
    sub = g[g["grupo"] == k].sort_values("vendas", ascending=False).drop_duplicates("gtin")
    print(f"{k}  ({sub['gtin'].nunique()} GTINs)\n   " + " || ".join(sub["desc"].head(6)) + "\n")

# Pergunta 2: negativos difíceis com e sem a exigência de mesmo NCM8
for mesmo in (False, True):
    rng = random.Random(SEMENTE)
    n_grupos, df = amostra(mesmo, N_PARES, rng)
    titulo = "B — mesmo grupo E mesmo NCM8" if mesmo else "A — só mesmo grupo (prefixo × NCM4)"
    print(f"\nPERGUNTA 2, regra {titulo}: {N_PARES} pares sorteados; grupos elegíveis = {n_grupos}")
    print(df.to_string(index=False))

# O que a regra B tira da regra A: pares de mesmo grupo com NCM8 diferente
rng = random.Random(SEMENTE)
linhas = []
grupos_a = [k for k, v in itens_por_grupo.items() if elegivel(v, False) and len({x["cat8"] for x in v}) >= 2]
tent = 0
while len(linhas) < 25 and grupos_a and tent < N_PARES_MAX_TENTATIVAS:
    tent += 1
    k = rng.choice(grupos_a)
    itens = itens_por_grupo[k]
    for _ in range(200):
        a, b = rng.sample(itens, 2)
        if a["raiz"] != b["raiz"] and a["gtin"] != b["gtin"] and a["cat8"] != b["cat8"]:
            linhas.append({"grupo": k, "ncm8_A": a["cat8"], "ncm8_B": b["cat8"], "descricao_A": a["desc"], "descricao_B": b["desc"]})
            break
print(f"\nPARES QUE A REGRA B EXCLUI (mesmo grupo, NCM8 diferente): 25 sorteados entre {len(grupos_a)} grupos com 2+ NCM8")
print(pd.DataFrame(linhas).to_string(index=False))
