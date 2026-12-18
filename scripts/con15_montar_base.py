# ===== CON-15 — Montagem da base: grupos, divisão desenvolvimento × teste e sorteio dos estratos =====
# Rodar no Colab, na mesma sessão, depois de con15_medicao_ncm.py e con15_ncm_modal.py (usa `it` e PASTA_DRIVE).
# Precisa, em PASTA_DRIVE: conferencia-grupo-150-pares.xlsx (pares já vistos na conferência de 16/12)
#                          v0_codigos.txt (GTINs do piloto v0, separados por espaço)
#                          v0_pares.txt (pares de GTIN do piloto v0, um par por linha)
# Versão 2 (18/12): sorteio determinístico (independe de PYTHONHASHSEED), pares negativos do piloto
# excluídos, lista de reserva de 10% por estrato e conjunto.
# Grava em PASTA_DRIVE/montagem/. Não imprime descrições do teste nem CNPJ.
# Regras: guia de rotulação v1 (18/12/2026), seção 8, e decisões de 13/12 e 18/12 (CON-13, CON-15).
import hashlib, json, math, os, random
from collections import Counter, defaultdict
import pandas as pd

SEMENTE = 20261218
N_ALVO = {"positivo": 200, "negativo_dificil": 300, "negativo_aleatorio": 60}   # por conjunto
TETO_GRUPO = 0.05          # nenhum grupo passa de 5% dos pares de um estrato em cada conjunto
LIMITE_GTIN = 3            # pares por GTIN, por estrato e conjunto
RESERVA = 0.10            # pares de reserva, em ordem, para repor exclusões da rotulação
N_AVALIADOR = {"positivo": 75, "negativo_dificil": 75}   # 150 pares do desenvolvimento, às cegas
# Prefixos do mesmo fabricante unidos antes da divisão (guia, seção 8)
UNIOES = {"7509546": "7891024",   # Colgate México -> Colgate Brasil
          "7891528": "7891024",   # Sorriso/Prevent -> Colgate
          "7506195": "7500435",   # P&G (Downy) México -> P&G
          "7891037": "7891150",   # Unilever (Close Up) -> Unilever
          "7793940": "7896048"}   # La Serenísima Argentina -> La Serenísima Brasil
SAIDA = f"{PASTA_DRIVE}/montagem"
os.makedirs(SAIDA, exist_ok=True)

# ---------- 1. Grupo ----------
g = it.reset_index(drop=True).copy()
g["iid"] = g.index
tam = g["gtin"].str.len()
g["p7"] = g["gtin"].str.zfill(14).str[1:8]
g.loc[tam == 8, "p7"] = "G8:" + g["gtin"]
g.loc[g["p7"] == "7890000", "p7"] = "G0:" + g["gtin"]
g["p7"] = g["p7"].replace(UNIOES)
g["grupo"] = g["p7"] + "|" + g["cat4"]

c2 = lambda s: s * (s - 1) // 2
def n_neg(sub):   # pares mesmo grupo, redes diferentes, GTINs diferentes
    entre = c2(len(sub)) - c2(sub.groupby("raiz").size()).sum()
    mesmo_gtin = c2(sub.groupby("gtin").size()).sum() - c2(sub.groupby(["gtin", "raiz"]).size()).sum()
    return int(entre - mesmo_gtin)
def n_pos_gtin(sub):   # pares mesmo GTIN, redes diferentes
    return int(c2(len(sub)) - c2(sub.groupby("raiz").size()).sum())

pos_gtin = g.groupby("gtin").apply(n_pos_gtin)
grp = pd.DataFrame({"N_neg": g.groupby("grupo").apply(n_neg),
                    "N_pos": g.groupby("grupo")["gtin"].apply(lambda s: int(pos_gtin[s.unique()].sum())),
                    "itens": g.groupby("grupo").size()})

# ---------- 2. Exclusões: pares já vistos na conferência ----------
conf = pd.read_excel(f"{PASTA_DRIVE}/conferencia-grupo-150-pares.xlsx", dtype=str)
vistos = {frozenset([(r.descricao_A, r.gtin_A.strip()), (r.descricao_B, r.gtin_B.strip())]) for r in conf.itertuples()}
def chave(a, b):
    return frozenset([(a["desc"], a["gtin"]), (b["desc"], b["gtin"])])

# ---------- 3. Divisão por grupo ----------
v0 = set(open(f"{PASTA_DRIVE}/v0_codigos.txt").read().split())
v0 = {x.lstrip("0").zfill(13) if len(x.lstrip("0")) <= 13 else x for x in v0} | v0
grupos_v0 = set(g.loc[g["gtin"].isin(v0), "grupo"])
gt_conf = set(conf["gtin_A"].str.strip()) | set(conf["gtin_B"].str.strip())
grupos_conf = set(g.loc[g["gtin"].isin(gt_conf), "grupo"])
# Só os grupos do piloto ficam fixos no desenvolvimento. Fixar também os 123 grupos da conferência levaria
# 85% da carga para o desenvolvimento (testado em 18/12); os pares conferidos são excluídos, e os grupos não.
grupos_fixos = sorted(grupos_v0)
v0_pares = {frozenset(l.split()) for l in open(f"{PASTA_DRIVE}/v0_pares.txt") if len(set(l.split())) == 2}
carga = grp["N_neg"] / grp["N_neg"].sum() + grp["N_pos"] / grp["N_pos"].sum()
rng = random.Random(SEMENTE)
lado, soma = {}, {"dev": 0.0, "teste": 0.0}
for k in grupos_fixos:
    lado[k] = "dev"; soma["dev"] += carga[k]
resto = sorted((k for k in grp.index if k not in lado), key=lambda k: (-carga[k], k))
for k in resto:   # cada grupo vai para o lado mais leve; empate decidido por sorteio
    if abs(soma["dev"] - soma["teste"]) < 1e-12:
        s = rng.choice(["dev", "teste"])
    else:
        s = min(soma, key=soma.get)
    lado[k] = s; soma[s] += carga[k]
g["conjunto"] = g["grupo"].map(lado)
grp["conjunto"] = pd.Series(lado)

# ---------- 4. Sorteio ----------
itens = g.to_dict("records")
por_grupo = defaultdict(list); por_gtin = defaultdict(list)
for x in itens:
    por_grupo[x["grupo"]].append(x); por_gtin[x["gtin"]].append(x)

def cotas(pesos, n, teto):
    """Proporcional aos pesos, com teto por grupo (preenchimento iterativo) e maiores restos."""
    pesos = {k: v for k, v in pesos.items() if v > 0}
    alvo = {}; livres = dict(pesos); resta = n
    while livres:
        tot = sum(livres.values())
        q = {k: resta * v / tot for k, v in livres.items()}
        estourou = {k for k, v in q.items() if v > teto}
        if not estourou:
            alvo.update(q); break
        for k in estourou:
            alvo[k] = teto; resta -= teto; del livres[k]
    base = {k: int(math.floor(v)) for k, v in alvo.items()}
    falta = n - sum(base.values())
    for k in sorted(alvo, key=lambda k: (-(alvo[k] - base[k]), k))[:falta]:
        base[k] += 1
    return base

def n_total(estrato):
    return N_ALVO[estrato] + int(round(RESERVA * N_ALVO[estrato]))

def sortear(estrato, conjunto, ja, uso_gtin, sorteador, pesos, rng):
    n, teto = n_total(estrato), int(TETO_GRUPO * n_total(estrato))
    out, cheio = [], set()
    while len(out) < n:
        cand = {k: v for k, v in pesos.items() if k not in cheio}
        if not cand: break
        conta = Counter(p["grupo"] for p in out)
        livre = {k: v for k, v in cand.items() if conta[k] < teto}
        q = cotas(livre, n - len(out), teto)
        q = {k: min(v, teto - conta[k]) for k, v in q.items()}
        ganhou = 0
        for k in sorted(q):
            for _ in range(q[k]):
                par = sorteador(k, ja, uso_gtin, rng)
                if par is None:
                    cheio.add(k); break
                out.append(par); ganhou += 1
        if ganhou == 0: break
    return out

def registra(a, b, estrato, grupo, ja, uso_gtin):
    ja.add(chave(a, b))
    for t in {a["gtin"], b["gtin"]}:
        uso_gtin[(estrato, t)] += 1
    return {"estrato": estrato, "grupo": grupo, "a": a, "b": b}

def ok_gtin(estrato, uso_gtin, *gt):
    return all(uso_gtin[(estrato, t)] < LIMITE_GTIN for t in set(gt))

def sorteador_neg(k, ja, uso, rng, tentativas=3000):
    L = por_grupo[k]
    for _ in range(tentativas):
        a, b = rng.sample(L, 2)
        if a["raiz"] != b["raiz"] and a["gtin"] != b["gtin"] and chave(a, b) not in ja \
           and chave(a, b) not in vistos and frozenset([a["gtin"], b["gtin"]]) not in v0_pares \
           and ok_gtin("negativo_dificil", uso, a["gtin"], b["gtin"]):
            return registra(a, b, "negativo_dificil", k, ja, uso)
    return None

def sorteador_pos(k, ja, uso, rng, tentativas=3000):
    gts = sorted(t for t in {x["gtin"] for x in por_grupo[k]} if pos_gtin[t] > 0)
    w = [pos_gtin[t] for t in gts]
    for _ in range(tentativas):
        t = rng.choices(gts, weights=w)[0]
        if not ok_gtin("positivo", uso, t):
            continue
        a, b = rng.sample(por_gtin[t], 2)
        if a["raiz"] != b["raiz"] and chave(a, b) not in ja and chave(a, b) not in vistos:
            return registra(a, b, "positivo", k, ja, uso)
    return None

def sortear_aleatorios(conjunto, ja, uso, rng):
    n, teto = n_total("negativo_aleatorio"), int(TETO_GRUPO * n_total("negativo_aleatorio"))
    sub = g[g["conjunto"] == conjunto]
    blocos = {c: s.to_dict("records") for c, s in sub.groupby("cat4")}
    pesos = {c: int(c2(len(s)) - c2(s.groupby("raiz").size()).sum()
                    - (c2(s.groupby("gtin").size()).sum() - c2(s.groupby(["gtin", "raiz"]).size()).sum()))
             for c, s in sub.groupby("cat4")}
    pesos = {c: v for c, v in pesos.items() if v > 0}
    ks, ws = list(pesos), [pesos[c] for c in pesos]
    out, conta, tent = [], Counter(), 0
    while len(out) < n and tent < 200000:
        tent += 1
        c = rng.choices(ks, weights=ws)[0]
        a, b = rng.sample(blocos[c], 2)
        k = min(a["grupo"], b["grupo"])
        if a["raiz"] != b["raiz"] and a["gtin"] != b["gtin"] and chave(a, b) not in ja and chave(a, b) not in vistos \
           and frozenset([a["gtin"], b["gtin"]]) not in v0_pares \
           and conta[k] < teto and ok_gtin("negativo_aleatorio", uso, a["gtin"], b["gtin"]):
            out.append(registra(a, b, "negativo_aleatorio", k, ja, uso)); conta[k] += 1
    N = sum(pesos.values())
    for p in out:
        p["n_grupo"], p["N_grupo"] = n, N   # amostra uniforme dentro do conjunto
    return out

linhas = []
for conjunto in ("dev", "teste"):
    rng = random.Random(f"{SEMENTE}-{conjunto}")
    ja, uso = set(), Counter()
    sel = grp[grp["conjunto"] == conjunto]
    pares = []
    for estrato, sorteador, col in (("positivo", sorteador_pos, "N_pos"), ("negativo_dificil", sorteador_neg, "N_neg")):
        ps = sortear(estrato, conjunto, ja, uso, sorteador, sel[col].to_dict(), rng)
        cont = Counter(p["grupo"] for p in ps)
        for p in ps:
            p["n_grupo"], p["N_grupo"] = cont[p["grupo"]], int(sel.at[p["grupo"], col])
        pares += ps
    pares += sortear_aleatorios(conjunto, ja, uso, rng)
    # Reserva: em cada estrato, 10% dos pares sorteados, escolhidos ao acaso, ficam numerados como reserva
    for estrato in N_ALVO:
        idx = [i for i, p in enumerate(pares) if p["estrato"] == estrato]
        res = rng.sample(idx, len(idx) - N_ALVO[estrato]) if len(idx) > N_ALVO[estrato] else []
        for ordem, i in enumerate(res, 1):
            pares[i]["reserva"] = ordem
    for i, p in enumerate(pares, 1):
        a, b = (p["a"], p["b"]) if rng.random() < 0.5 else (p["b"], p["a"])
        linhas.append({"par_id": f"{conjunto}-{i:04d}", "conjunto": conjunto, "estrato": p["estrato"],
                       "grupo": p["grupo"], "cat4": a["cat4"], "descricao_a": a["desc"], "descricao_b": b["desc"],
                       "gtin_a": a["gtin"], "gtin_b": b["gtin"], "raiz_a": a["raiz"], "raiz_b": b["raiz"],
                       "n_grupo": p["n_grupo"], "N_grupo": p["N_grupo"], "pi": p["n_grupo"] / p["N_grupo"],
                       "reserva": p.get("reserva", 0)})
pares = pd.DataFrame(linhas)

# ---------- 5. Os 150 pares às cegas (desenvolvimento) ----------
rng = random.Random(f"{SEMENTE}-150")
dev = pares[(pares["conjunto"] == "dev") & (pares["reserva"] == 0)]
escolha = []
for estrato, n in N_AVALIADOR.items():
    escolha += rng.sample(sorted(dev.loc[dev["estrato"] == estrato, "par_id"]), n)
pares["nos_150"] = pares["par_id"].isin(escolha)
ordem_f = rng.sample(escolha, len(escolha)); ordem_a = rng.sample(escolha, len(escolha))
chave150 = pd.DataFrame({"par_id": escolha})
chave150["id_avaliador"] = chave150["par_id"].map({p: f"P{i:03d}" for i, p in enumerate(ordem_f, 1)})
chave150["id_autora"] = chave150["par_id"].map({p: f"P{i:03d}" for i, p in enumerate(ordem_a, 1)})

# ---------- 6. Gravação e resumo ----------
def grava(df, nome):
    caminho = f"{SAIDA}/{nome}"
    df.to_csv(caminho, index=False)
    return hashlib.sha256(open(caminho, "rb").read()).hexdigest()
h = {"pares_desenvolvimento.csv": grava(pares[pares["conjunto"] == "dev"], "pares_desenvolvimento.csv"),
     "pares_teste.csv": grava(pares[pares["conjunto"] == "teste"].drop(columns="nos_150"), "pares_teste.csv"),
     "chave_150.csv": grava(chave150, "chave_150.csv"),
     "grupos.csv": grava(grp.reset_index(names="grupo"), "grupos.csv")}
resumo = {
    "semente": SEMENTE, "teto_grupo": TETO_GRUPO, "limite_gtin": LIMITE_GTIN, "unioes": UNIOES,
    "versao": 2, "grupos": int(len(grp)), "grupos_do_v0_no_desenvolvimento": len(grupos_v0),
    "grupos_da_conferencia": len(grupos_conf), "grupos_da_conferencia_no_teste": int(sum(lado[k] == "teste" for k in grupos_conf)),
    "carga_por_conjunto": {k: round(v, 3) for k, v in soma.items()},
    "pares_por_conjunto_e_estrato": pares[pares["reserva"] == 0].groupby(["conjunto", "estrato"]).size().to_dict(),
    "reserva_por_conjunto_e_estrato": pares[pares["reserva"] > 0].groupby(["conjunto", "estrato"]).size().to_dict(),
    "grupos_no_teto_neg_dificil": pares[(pares["estrato"] == "negativo_dificil")].groupby("conjunto")["grupo"].agg(lambda s: int((s.value_counts() >= int(TETO_GRUPO * n_total("negativo_dificil"))).sum())).to_dict(),
    "positivos_com_descricoes_identicas": pares[(pares["estrato"] == "positivo") & (pares["reserva"] == 0)].assign(i=lambda d: d["descricao_a"] == d["descricao_b"]).groupby("conjunto")["i"].sum().astype(int).to_dict(),
    "grupos_distintos_por_conjunto_e_estrato": pares.groupby(["conjunto", "estrato"])["grupo"].nunique().to_dict(),
    "maior_grupo_por_conjunto_e_estrato": pares.groupby(["conjunto", "estrato"])["grupo"].agg(lambda s: int(s.value_counts().iat[0])).to_dict(),
    "pares_excluidos_da_conferencia": len(vistos), "sha256": h}
resumo = json.loads(json.dumps({k: ({"/".join(map(str, kk)) if isinstance(kk, tuple) else kk: vv for kk, vv in v.items()}
                                     if isinstance(v, dict) else v) for k, v in resumo.items()}, default=str))
json.dump(resumo, open(f"{SAIDA}/resumo_montagem.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(resumo, ensure_ascii=False, indent=1))
