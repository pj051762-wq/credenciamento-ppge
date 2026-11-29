"""Consulta de percentis na base do Scimago (PLACEHOLDER até a base do colega ficar pronta).

Formato esperado do CSV em data/scimago.csv (um registro por periódico, ano e área):
    issn;titulo;ano;area;percentil
    "15372707, 07350015";Journal of Business and Economic Statistics;2023;Statistics...;0.97
O percentil deve estar entre 0 e 1. Se a base do colega tiver outro formato,
só esta função precisa ser ajustada.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import pandas as pd

CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "data" / "scimago.csv"


def normalizar_issn(valor) -> str:
    return re.sub(r"[^0-9Xx]", "", str(valor)).upper()


def carregar_base(caminho: Path = CAMINHO_PADRAO) -> Optional[pd.DataFrame]:
    """Carrega a base; devolve None se o arquivo ainda não existe."""
    if not Path(caminho).exists():
        return None
    base = pd.read_csv(caminho, sep=";", dtype={"issn": str})
    base["issn"] = base["issn"].fillna("").str.split(",")
    base = base.explode("issn")
    base["issn"] = base["issn"].map(normalizar_issn)
    return base


def percentil_maximo(
    base: Optional[pd.DataFrame], issn: str, ano_inicial: int, ano_final: int
) -> Optional[float]:
    """Maior percentil do periódico, entre todas as áreas e todos os anos da janela."""
    if base is None or not issn:
        return None
    filtro = (
        (base["issn"] == normalizar_issn(issn))
        & (base["ano"] >= ano_inicial)
        & (base["ano"] <= ano_final)
    )
    valores = base.loc[filtro, "percentil"]
    return float(valores.max()) if not valores.empty else None
