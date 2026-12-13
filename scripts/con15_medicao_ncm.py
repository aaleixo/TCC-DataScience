# ===== CON-15 — Medição: conferência dos arquivos e consistência de NCM/termo entre redes =====
# Rodar no Colab, depois das células de configuração e montagem do Drive (precisa de PASTA_DRIVE).
# Não imprime CNPJ nem nome de loja.
import glob, json, itertools, re
import pandas as pd
from collections import Counter, defaultdict

try:
    PASTA_DRIVE
except NameError:
    from google.colab import drive
    drive.mount("/content/drive")
    PASTA_DRIVE = "/content/drive/MyDrive/TCC/coleta_economiza_al"

CHAVE = ["cnpj", "codigo", "dataVenda", "valorVenda"]
FORA_DA_CONFIG = {"CAFE", "OLEO"}

# ---------- 1. Conferência dos arquivos ----------
arqs = sorted(glob.glob(f"{PASTA_DRIVE}/coleta_*.csv.gz"))
partes, conf = [], []
for a in arqs:
    d = pd.read_csv(a, dtype=str)
    conf.append({"arquivo": a.split("/")[-1], "linhas": len(d), "colunas_ok": list(d.columns) == list(pd.read_csv(arqs[-1], dtype=str, nrows=0).columns),
                 "execucoes": d["execucao"].nunique(), "termos": d["termo"].nunique(),
                 "termos_fora_da_config": sorted(set(d["termo"]) & FORA_DA_CONFIG)})
    partes.append(d)
print(pd.DataFrame(conf).to_string(index=False))
bruto = pd.concat(partes, ignore_index=True)

# Termos de cada venda em todas as execuções (a consolidação guarda só o primeiro termo)
bruto["k"] = bruto[CHAVE].astype(str).agg("|".join, axis=1)
termos_por_k = bruto.groupby("k")["termo"].agg(lambda s: frozenset(s))
so_fora = termos_por_k[termos_por_k.apply(lambda t: t <= FORA_DA_CONFIG)]
print(f"\nVendas que só vieram de CAFE/OLEO (execução de 29/11 15:40, truncada): {len(so_fora)} de {len(termos_por_k)}")

# ---------- 2. Itens (rede × descrição × GTIN) ----------
base = pd.read_csv(f"{PASTA_DRIVE}/base_bruta_consolidada.csv.gz", dtype=str)
base["k"] = base[CHAVE].astype(str).agg("|".join, axis=1)
base["termos"] = base["k"].map(termos_por_k)
base = base[~base["k"].isin(so_fora.index)]
base["raiz"] = base["cnpj"].str.replace(r"\D", "", regex=True).str[:8]
base["desc"] = base["descricao"].fillna("").str.strip().str.upper().str.replace(r"\s+", " ", regex=True)

def gtin_valido(g):
    g = re.sub(r"\D", "", str(g or ""))
    if len(g) not in (8, 12, 13, 14) or set(g) == {"0"}:
        return False
    s = sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(reversed(g[:-1])))
    return (10 - s % 10) % 10 == int(g[-1])

base["gtin_ok"] = base["gtin"].map(gtin_valido)
base["gtin_restrito"] = base["gtin"].fillna("").str.match(r"^2\d{12}$")   # prefixo 2: uso interno (balança, loja)
b = base[base["gtin_ok"] & ~base["gtin_restrito"]].copy()
b["ncm8"] = b["ncm"].fillna("").str.replace(r"\D", "", regex=True).str.zfill(8)
b["ncm4"] = b["ncm8"].str[:4]

itens = (b.groupby(["raiz", "desc", "gtin"])
           .agg(ncm8=("ncm8", lambda s: s.mode().iat[0]),
                ncms_no_item=("ncm8", "nunique"),
                termos=("termos", lambda s: frozenset().union(*s)),
                vendas=("k", "size"))
           .reset_index())
itens["ncm4"] = itens["ncm8"].str[:4]

# ---------- 3. Pares positivos (mesmo GTIN, redes diferentes) ----------
tot = mesmo8 = mesmo4 = mesmo_termo = 0
por_gtin = []
for g, grp in itens.groupby("gtin"):
    if grp["raiz"].nunique() < 2:
        continue
    r = grp[["raiz", "ncm8", "ncm4", "termos"]].to_dict("records")
    n = m8 = m4 = mt = 0
    for x, y in itertools.combinations(r, 2):
        if x["raiz"] == y["raiz"]:
            continue
        n += 1
        m8 += x["ncm8"] == y["ncm8"]
        m4 += x["ncm4"] == y["ncm4"]
        mt += bool(x["termos"] & y["termos"])
    tot, mesmo8, mesmo4, mesmo_termo = tot + n, mesmo8 + m8, mesmo4 + m4, mesmo_termo + mt
    por_gtin.append({"gtin": g, "pares": n, "ncms": grp["ncm8"].nunique(), "pct_mesmo_ncm8": m8 / n if n else None})
pg = pd.DataFrame(por_gtin)

# ---------- 4. Tamanho dos blocos (pares entre redes, sem gerar os pares) ----------
def pares_entre_redes(df, bloco):
    c2 = lambda s: s * (s - 1) // 2
    total = c2(df.groupby(bloco).size()).sum()
    mesma_rede = c2(df.groupby(bloco + ["raiz"]).size()).sum()
    return int(total - mesma_rede)

itens_termo = itens.explode("termos").rename(columns={"termos": "termo"})
res = {
    "vendas_excluidas_cafe_oleo": int(len(so_fora)),
    "linhas_base_apos_exclusao": int(len(base)),
    "linhas_com_gtin_valido": int(base["gtin_ok"].sum()),
    "linhas_gtin_prefixo_2": int(base["gtin_restrito"].sum()),
    "itens": int(len(itens)),
    "itens_com_mais_de_1_ncm_no_proprio_item": int((itens["ncms_no_item"] > 1).sum()),
    "gtins_em_2+_redes": int(len(pg)),
    "gtins_em_2+_redes_com_ncm8_unico": int((pg["ncms"] == 1).sum()),
    "pares_positivos": int(tot),
    "pct_positivos_mesmo_ncm8": round(mesmo8 / tot, 4),
    "pct_positivos_mesmo_ncm4": round(mesmo4 / tot, 4),
    "pct_positivos_termo_em_comum": round(mesmo_termo / tot, 4),
    "blocos": {
        "ncm8": {"n": int(itens["ncm8"].nunique()), "pares_entre_redes": pares_entre_redes(itens, ["ncm8"])},
        "ncm4": {"n": int(itens["ncm4"].nunique()), "pares_entre_redes": pares_entre_redes(itens, ["ncm4"])},
        "termo": {"n": int(itens_termo["termo"].nunique()), "pares_entre_redes": pares_entre_redes(itens_termo, ["termo"])},
    },
    "itens_por_ncm8_top10": itens["ncm8"].value_counts().head(10).to_dict(),
}
print(json.dumps(res, ensure_ascii=False, indent=1))

# Exemplos de GTIN com NCM divergente entre redes (só descrições; sem loja)
print("\nGTINs com mais pares e NCM divergente:")
for g in pg[pg["ncms"] > 1].sort_values("pares", ascending=False)["gtin"].head(8):
    grp = itens[itens["gtin"] == g]
    print(f"\n{g}: " + ", ".join(f"{k} ({v} itens)" for k, v in grp["ncm8"].value_counts().items()))
    for ncm, sub in grp.groupby("ncm8"):
        print(f"   {ncm}: " + " | ".join(sub["desc"].head(3)))
