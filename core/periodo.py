"""Período de análise do credenciamento (Artigo Y): parentalidade e PcD acumulam.

Cada licença de parentalidade e cada pessoa PcD (docente, cônjuge ou dependente)
amplia o período em 2 anos. A licença médica continua sendo calculada em
core/regras.py (calcular_janela_anos) e entra aqui já somada ao período-base.
"""
from __future__ import annotations

ANOS_POR_LICENCA_PARENTALIDADE = 2
ANOS_POR_PESSOA_PCD = 2


def ampliar_janela(
    janela_com_medica: float, licencas_parentalidade: int = 0, pessoas_pcd: int = 0
) -> float:
    """Soma, ao período (base + licença médica), 2 anos por licença e 2 por pessoa PcD."""
    if licencas_parentalidade < 0 or pessoas_pcd < 0:
        raise ValueError("As quantidades não podem ser negativas.")
    return (
        float(janela_com_medica)
        + ANOS_POR_LICENCA_PARENTALIDADE * licencas_parentalidade
        + ANOS_POR_PESSOA_PCD * pessoas_pcd
    )
