import sqlite3
import tempfile
from pathlib import Path

from core.scimago import buscar_periodicos, carregar_base, percentil_maximo


def _banco_falso(pasta: Path) -> Path:
    caminho = pasta / "scimago.db"
    conn = sqlite3.connect(caminho)
    conn.execute("CREATE TABLE mathematics_25 (Sourceid INTEGER, Title TEXT, SJR TEXT)")
    conn.executemany(
        "INSERT INTO mathematics_25 VALUES (?,?,?)",
        [(1, "Revista A", "5,0"), (2, "Revista B", "3,0"), (3, "Revista C", "1,0"), (4, "Revista D", "")],
    )
    conn.execute("CREATE TABLE economics_25 (Sourceid INTEGER, Title TEXT, SJR TEXT)")
    conn.executemany(
        "INSERT INTO economics_25 VALUES (?,?,?)",
        [(3, "Revista C", "9,0"), (2, "Revista B", "2,0")],
    )
    conn.commit()
    conn.close()
    return caminho


def test_percentil_e_maior_entre_areas():
    with tempfile.TemporaryDirectory() as d:
        base = carregar_base(_banco_falso(Path(d)))
    # matemática: A=1,00; B=0,667; C=0,333; D sem SJR. economia: C=1,00; B=0,50
    assert percentil_maximo(base, "", "Revista A", 2022, 2025).percentil == 1.0
    assert abs(percentil_maximo(base, "", "Revista B", 2022, 2025).percentil - 2 / 3) < 1e-9
    rc = percentil_maximo(base, "", "Revista C", 2022, 2025)
    assert rc.percentil == 1.0 and rc.area == "economics"


def test_sem_sjr_ou_fora_do_periodo_ou_inexistente():
    with tempfile.TemporaryDirectory() as d:
        base = carregar_base(_banco_falso(Path(d)))
    assert percentil_maximo(base, "", "Revista D", 2022, 2025) is None
    assert percentil_maximo(base, "", "Revista A", 2022, 2024) is None
    assert percentil_maximo(base, "", "Revista Z", 2022, 2025) is None


def test_busca_por_parte_do_nome():
    with tempfile.TemporaryDirectory() as d:
        base = carregar_base(_banco_falso(Path(d)))
    assert [t for t, _ in buscar_periodicos(base, "revista b")] == ["Revista B"]
    assert buscar_periodicos(base, "re") == []


def test_banco_inexistente_devolve_none():
    assert carregar_base(Path("/nao/existe/scimago.db")) is None
