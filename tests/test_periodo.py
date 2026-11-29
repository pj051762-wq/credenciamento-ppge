import pytest

from core.periodo import ampliar_janela


def test_sem_licencas_nao_muda():
    assert ampliar_janela(4) == 4


def test_cada_licenca_e_cada_pcd_somam_dois_anos():
    assert ampliar_janela(4, licencas_parentalidade=1) == 6
    assert ampliar_janela(4, pessoas_pcd=1) == 6
    assert ampliar_janela(4, licencas_parentalidade=2, pessoas_pcd=3) == 14


def test_acumula_com_licenca_medica():
    assert ampliar_janela(4.5, licencas_parentalidade=1, pessoas_pcd=1) == 8.5


def test_quantidade_negativa_e_erro():
    with pytest.raises(ValueError):
        ampliar_janela(4, licencas_parentalidade=-1)
