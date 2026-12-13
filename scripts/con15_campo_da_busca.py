# ===== CON-15 — Por qual campo a API busca? =====
# Rodar no Colab depois de con15_medicao_ncm.py (usa a variável `bruto`).
# Para cada venda: o termo da consulta aparece na descrição da loja? E na descrição da Sefaz?
import unicodedata, json
import pandas as pd

def norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().upper()
    return " ".join("".join(c if c.isalnum() else " " for c in s).split())

x = bruto[~bruto["termo"].isin(["CAFE", "OLEO"])].drop_duplicates(["k", "termo"]).copy()
x["t"] = x["termo"].map(norm)
x["na_loja"] = [t in norm(d) for t, d in zip(x["t"], x["descricao"])]
x["na_sefaz"] = [t in norm(d) for t, d in zip(x["t"], x["descricaoSefaz"])]
x["sefaz_vazia"] = x["descricaoSefaz"].isna() | (x["descricaoSefaz"].fillna("").str.strip() == "")

tab = x.groupby(["na_loja", "na_sefaz", "sefaz_vazia"]).size().rename("vendas").reset_index()
tab["pct"] = (tab["vendas"] / tab["vendas"].sum()).round(4)
print(tab.to_string(index=False))
print("\nPor termo, % de vendas cujo termo NÃO aparece na descrição da loja:")
print((1 - x.groupby("termo")["na_loja"].mean()).round(3).sort_values(ascending=False).to_string())
print("\nExemplos sem o termo na loja nem na Sefaz (só descrições):")
print(x[~x["na_loja"] & ~x["na_sefaz"]][["termo", "descricao", "descricaoSefaz"]].drop_duplicates().sample(
    min(15, (~x["na_loja"] & ~x["na_sefaz"]).sum()), random_state=1).to_string(index=False))
