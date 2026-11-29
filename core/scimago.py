"""Consulta de percentis na base do Scimago (scimago.db feita no revistas.py).

O banco tem uma tabela por área e ano (ex.: mathematics_25) com as colunas
Sourceid, Title e SJR (e, se o colega incluir, Issn). O percentil NÃO vem pronto:
é calculado aqui, dentro de cada tabela (área + ano), assim:

    percentil = 1 - (posição - 1) / N

em que posição é a colocação do periódico por SJR (1 = maior SJR) e N é o número
de periódicos daquela tabela que têm SJR. O melhor periódico da área tem 1,00.
Periódicos sem SJR ficam sem percentil.

Pelo Artigo X, o percentil de um periódico é o MAIOR valor entre todas as áreas
e todos os anos do período.
"""
from __future__ import annotations

import re
import sqlite3
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import pandas as pd

# Onde procurar o scimago.db (usa o primeiro que existir).
_RAIZ_CORE = Path(__file__).resolve().parent  # pasta core
_POSSIVEIS = [
    _RAIZ_CORE / "tratamento_revistas" / "dados_scimago" / "scimago.db",  # core/tratamento_revistas/dados_scimago
    _RAIZ_CORE.parent / "dados_scimago" / "scimago.db",  # <raiz do projeto>/dados_scimago (lugar antigo)
]
CAMINHO_DB = next((c for c in _POSSIVEIS if c.exists()), _POSSIVEIS[0])


def normalizar_issn(valor) -> str:
    return re.sub(r"[^0-9Xx]", "", str(valor)).upper()


def normalizar_titulo(titulo) -> str:
    t = unicodedata.normalize("NFKD", str(titulo)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"\((print|online|impresso|eletronico|electronic|cd-rom)\)", " ", t)
    t = t.replace("&", " and ")
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return re.sub(r"^the ", "", t)


def carregar_base(caminho: Path = CAMINHO_DB) -> Optional[pd.DataFrame]:
    """Lê todas as tabelas do banco e devolve uma tabela única com o percentil.

    Colunas: area, ano, sourceid, titulo, issn (lista de ISSNs, pode ser vazia),
    sjr, percentil, titulo_norm. Devolve None se o banco não existir.
    """
    caminho = Path(caminho)
    if not caminho.exists():
        return None
    conn = sqlite3.connect(caminho)
    try:
        tabelas = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        ]
        pedacos = []
        for tabela in tabelas:
            m = re.match(r"^(.*)_(\d{2})$", tabela)
            if not m:
                continue
            colunas = {r[1].lower() for r in conn.execute(f'PRAGMA table_info("{tabela}")')}
            extra = ", Issn" if "issn" in colunas else ""
            df = pd.read_sql_query(f'SELECT Sourceid, Title, SJR{extra} FROM "{tabela}"', conn)
            df["area"] = m.group(1)
            df["ano"] = 2000 + int(m.group(2))
            pedacos.append(df)
    finally:
        conn.close()
    if not pedacos:
        return None

    base = pd.concat(pedacos, ignore_index=True)
    base = base.rename(columns={"Sourceid": "sourceid", "Title": "titulo", "SJR": "sjr", "Issn": "issn"})
    base["sjr"] = pd.to_numeric(base["sjr"].astype(str).str.replace(",", ".", regex=False), errors="coerce")
    if "issn" not in base.columns:
        base["issn"] = ""
    base["issn"] = base["issn"].fillna("").astype(str).map(
        lambda s: [normalizar_issn(x) for x in s.split(",") if normalizar_issn(x)]
    )

    grupos = base.groupby(["area", "ano"])["sjr"]
    posicao = grupos.rank(method="min", ascending=False)
    total = grupos.transform("count")
    base["percentil"] = 1 - (posicao - 1) / total
    base["titulo_norm"] = base["titulo"].map(normalizar_titulo)
    return base


@dataclass(frozen=True)
class Resultado:
    percentil: float
    titulo_base: str
    area: str
    ano: int


def _linhas_do_periodico(base: pd.DataFrame, issn: str, titulo: str) -> pd.DataFrame:
    issn = normalizar_issn(issn)
    if issn and base["issn"].map(len).sum() > 0:
        achou = base[base["issn"].map(lambda lista: issn in lista)]
        if not achou.empty:
            return achou
    # Só aceita o nome inteiro (sem aproximações): um falso positivo inflaria a nota.
    achou = base[base["titulo_norm"] == normalizar_titulo(titulo)]
    return achou if not achou.empty else base.iloc[0:0]


def percentil_maximo(
    base: Optional[pd.DataFrame],
    issn: str,
    titulo: str,
    ano_inicial: int,
    ano_final: int,
) -> Optional[Resultado]:
    """Maior percentil do periódico entre todas as áreas e anos do período (ou None)."""
    if base is None:
        return None
    linhas = _linhas_do_periodico(base, issn, titulo)
    linhas = linhas[(linhas["ano"] >= ano_inicial) & (linhas["ano"] <= ano_final)]
    linhas = linhas.dropna(subset=["percentil"])
    if linhas.empty:
        return None
    melhor = linhas.loc[linhas["percentil"].idxmax()]
    return Resultado(float(melhor["percentil"]), str(melhor["titulo"]), str(melhor["area"]), int(melhor["ano"]))


def detalhar_periodico(
    base: pd.DataFrame, issn: str, titulo: str, ano_inicial: int, ano_final: int
) -> pd.DataFrame:
    """Tabela área x ano com o percentil, para conferência."""
    linhas = _linhas_do_periodico(base, issn, titulo)
    linhas = linhas[(linhas["ano"] >= ano_inicial) & (linhas["ano"] <= ano_final)]
    return (
        linhas[["area", "ano", "percentil"]]
        .sort_values(["percentil", "ano"], ascending=[False, False])
        .reset_index(drop=True)
    )


def buscar_periodicos(base: pd.DataFrame, termo: str, limite: int = 20) -> list[tuple[str, str]]:
    """Busca por pedaço do nome. Devolve [(titulo, titulo_norm)] sem repetição."""
    t = normalizar_titulo(termo)
    if len(t) < 3:
        return []
    achou = base[base["titulo_norm"].str.contains(re.escape(t), na=False)]
    unicos = achou.drop_duplicates("titulo_norm")[["titulo", "titulo_norm"]]
    # nomes que começam com o termo vêm primeiro
    unicos = unicos.assign(_ord=~unicos["titulo_norm"].str.startswith(t)).sort_values(["_ord", "titulo"])
    return list(unicos.head(limite)[["titulo", "titulo_norm"]].itertuples(index=False, name=None))
