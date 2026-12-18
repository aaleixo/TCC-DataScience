# ===== CON-15 / CON-13 — Grupo ("marca") pelo prefixo do GTIN =====
# Rodar na mesma sessão do Colab, depois de con15_medicao_ncm.py e con15_ncm_modal.py (usa `it`).
# Grupo = prefixo de 7 dígitos do GTIN (aproximação do prefixo de empresa GS1) × categoria (NCM4 modal do GTIN).
# Não usa texto. Não imprime CNPJ nem nome de loja.
import json
import pandas as pd

def c2(s):
    return s * (s - 1) // 2

def pares_entre_redes(df, chave):
    return int(c2(df.groupby(chave).size()).sum() - c2(df.groupby(chave + ["raiz"]).size()).sum())

g = it.copy()
g["p7"] = g["gtin"].str.zfill(14).str[1:8]   # corrigido em 18/12 (CON-13): vale para 12, 13 e 14 dígitos
g["grupo"] = g["p7"] + "|" + g["cat4"]

# Negativos difíceis candidatos: mesmo grupo, redes diferentes, GTINs diferentes
neg_dif = pares_entre_redes(g, ["grupo"]) - pares_entre_redes(g, ["grupo", "gtin"])
pos = pares_entre_redes(g, ["gtin"])

por_grupo = g.groupby("grupo").agg(itens=("gtin", "size"), gtins=("gtin", "nunique"), redes=("raiz", "nunique"))
por_grupo["neg_dif"] = [pares_entre_redes(sub, ["grupo"]) - pares_entre_redes(sub, ["grupo", "gtin"])
                        for _, sub in g.groupby("grupo")]
por_grupo = por_grupo.sort_values("neg_dif", ascending=False)
so_p7 = g.groupby("p7")["gtin"].nunique().sort_values(ascending=False)

res = {
    "grupos": int(len(por_grupo)),
    "grupos_com_2+_gtins_e_2+_redes": int(((por_grupo["gtins"] >= 2) & (por_grupo["redes"] >= 2)).sum()),
    "pares_positivos": pos,
    "pares_negativos_dificeis_candidatos": int(neg_dif),
    "maior_grupo_pct_dos_neg_dificeis": round(float(por_grupo["neg_dif"].iat[0] / neg_dif), 3),
    "top5_grupos_pct_dos_neg_dificeis": round(float(por_grupo["neg_dif"].head(5).sum() / neg_dif), 3),
    "maior_grupo_pct_dos_gtins": round(float(por_grupo["gtins"].max() / g["gtin"].nunique()), 3),
    "comparacao_so_prefixo_maior_pct_dos_gtins": round(float(so_p7.iat[0] / g["gtin"].nunique()), 3),
    "gtins_fora_de_789_790": int((~g.drop_duplicates("gtin")["p7"].str[:3].isin(["789", "790"])).sum()),
    "gtins_prefixo_7890000": int((g.drop_duplicates("gtin")["p7"] == "7890000").sum()),
}
print(json.dumps(res, ensure_ascii=False, indent=1))

# Para julgar se o prefixo junta marcas diferentes: os 20 grupos com mais negativos difíceis,
# com a descrição mais frequente de até 5 GTINs de cada um (só descrições).
print("\nGrupos com mais negativos difíceis candidatos:")
for grp, r in por_grupo.head(20).iterrows():
    sub = g[g["grupo"] == grp]
    top = (sub.sort_values("vendas", ascending=False).drop_duplicates("gtin")["desc"].head(5))
    print(f"\n{grp}  gtins {r['gtins']}  redes {r['redes']}  neg_dif {r['neg_dif']}")
    print("   " + " || ".join(top))
