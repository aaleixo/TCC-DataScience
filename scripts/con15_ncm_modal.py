# ===== CON-15 — Bloco pelo NCM modal do GTIN =====
# Rodar na mesma sessão do Colab, depois de con15_medicao_ncm.py (usa `b` e `itens`).
# Categoria de cada GTIN = NCM mais frequente entre TODAS as suas vendas (todas as lojas).
import json
import pandas as pd

def pares_entre_redes(df, bloco):
    c2 = lambda s: s * (s - 1) // 2
    return int(c2(df.groupby(bloco).size()).sum() - c2(df.groupby(bloco + ["raiz"]).size()).sum())

cont = b[b["ncm8"] != "00000000"].groupby(["gtin", "ncm8"]).size().rename("vendas").reset_index()
cont = cont.sort_values(["gtin", "vendas", "ncm8"], ascending=[True, False, True])   # desempate fixo: menor código
tot = cont.groupby("gtin")["vendas"].sum()
moda = cont.drop_duplicates("gtin").set_index("gtin")
moda["concordancia"] = moda["vendas"] / tot
moda["redes"] = b.groupby("gtin")["raiz"].nunique()
moda["cat8"] = moda["ncm8"]
moda["cat4"] = moda["ncm8"].str[:4]
cont["ncm4"] = cont["ncm8"].str[:4]
# Bloco = NCM de 4 dígitos mais frequente do GTIN (somando as vendas de cada NCM4), desempate pelo menor código.
# Corrigido em 18/12: antes era o NCM8 modal cortado em 4 dígitos (diferia em 10 GTINs).
c4tab = (cont.groupby(["gtin", "ncm4"])["vendas"].sum().reset_index()
           .sort_values(["gtin", "vendas", "ncm4"], ascending=[True, False, True]))
moda4 = c4tab.drop_duplicates("gtin").set_index("gtin")
moda["cat4"] = moda4["ncm4"]
moda["concordancia4"] = moda4["vendas"] / tot

it = itens.merge(moda[["cat8", "cat4"]], left_on="gtin", right_index=True, how="left")
sem_cat = it["cat8"].isna()
it = it[~sem_cat]

m2 = moda[moda["redes"] >= 2]
q = lambda s: {f"p{int(p*100)}": round(float(s.quantile(p)), 3) for p in (0.1, 0.25, 0.5)}
res = {
    "gtins_com_categoria": int(len(moda)),
    "itens_sem_categoria (GTIN só com NCM zerado)": int(sem_cat.sum()),
    "concordancia_ncm8_gtins_em_2+_redes": q(m2["concordancia"]),
    "concordancia_ncm4_gtins_em_2+_redes": q(m2["concordancia4"]),
    "gtins_em_2+_redes_com_concordancia8_abaixo_de_50%": int((m2["concordancia"] < 0.5).sum()),
    "blocos": {
        "cat4": {"n": int(it["cat4"].nunique()), "pares_entre_redes": pares_entre_redes(it, ["cat4"]),
                 "maior_bloco_itens": int(it["cat4"].value_counts().iat[0])},
        "cat8": {"n": int(it["cat8"].nunique()), "pares_entre_redes": pares_entre_redes(it, ["cat8"]),
                 "maior_bloco_itens": int(it["cat8"].value_counts().iat[0])},
    },
    "itens_por_cat4_top12": it["cat4"].value_counts().head(12).to_dict(),
    "blocos_cat4_com_menos_de_20_itens": int((it["cat4"].value_counts() < 20).sum()),
}
print(json.dumps(res, ensure_ascii=False, indent=1))

print("\nGTINs em 2+ redes com concordância de NCM8 abaixo de 50% (só descrições):")
for g, r in m2[m2["concordancia"] < 0.5].sort_values("redes", ascending=False).head(10).iterrows():
    descs = itens.loc[itens["gtin"] == g, "desc"].value_counts().index[:2]
    print(f"  {g}  moda {r['ncm8']} ({r['concordancia']:.0%}, NCM4 {r['concordancia4']:.0%})  redes {r['redes']}  | " + " | ".join(descs))

print("\nExemplos por bloco cat4 (3 descrições mais vendidas de cada um dos 12 maiores):")
for c in it["cat4"].value_counts().index[:12]:
    print(f"  {c}: " + " | ".join(it[it["cat4"] == c].sort_values("vendas", ascending=False)["desc"].head(3)))
