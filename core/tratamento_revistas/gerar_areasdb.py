from pathlib import Path
import sqlite3

areas = [
    "agricultural_and_biological_sciences",
    "arts_and_humanities",
    "biochemistry_genetics_and_molecular_biology",
    "business_management_and_accounting",
    "chemical_engineering",
    "chemistry",
    "computer_science",
    "decision_sciences",
    "dentistry",
    "earth_and_planetary_sciences",
    "economics_econometrics_and_finance",
    "energy",
    "engineering",
    "environmental_science",
    "health_professions",
    "immunology_and_microbiology",
    "materials_science",
    "mathematics",
    "medicine",
    "multidisciplinary",
    "neuroscience",
    "nursing",
    "pharmacology_toxicology_and_pharmaceutics",
    "physics_and_astronomy",
    "psychology",
    "social_sciences",
    "veterinary",
]

SQL_TEMPLATE = """
DROP TABLE IF EXISTS areas.{area};
CREATE TABLE areas.{area} AS
WITH chaves_distintas AS (
    SELECT Sourceid FROM {area}_22 WHERE Sourceid IS NOT NULL
    UNION
    SELECT Sourceid FROM {area}_23 WHERE Sourceid IS NOT NULL
    UNION
    SELECT Sourceid FROM {area}_24 WHERE Sourceid IS NOT NULL
    UNION
    SELECT Sourceid FROM {area}_25 WHERE Sourceid IS NOT NULL
)
SELECT
    COALESCE(a.Title, b.Title, c.Title, d.Title) AS Revistas,
    a.SJR AS Notas_22,
    b.SJR AS Notas_23,
    c.SJR AS Notas_24,
    d.SJR AS Notas_25,
    MAX(
        COALESCE(a.SJR, 0),
        COALESCE(b.SJR, 0),
        COALESCE(c.SJR, 0),
        COALESCE(d.SJR, 0)
    ) AS Maior
FROM chaves_distintas k
LEFT JOIN {area}_22 a ON a.Sourceid = k.Sourceid
LEFT JOIN {area}_23 b ON b.Sourceid = k.Sourceid
LEFT JOIN {area}_24 c ON c.Sourceid = k.Sourceid
LEFT JOIN {area}_25 d ON d.Sourceid = k.Sourceid;
"""

def banco_completo(caminho_destino: Path) -> bool:
    if not caminho_destino.exists():
        return False

    try:
        with sqlite3.connect(caminho_destino) as dest_conn:
            rows = dest_conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table';"
            ).fetchall()
    except sqlite3.Error:
        return False

    tabelas_existentes = {row[0] for row in rows}
    return set(areas).issubset(tabelas_existentes)


def consolidar_areas() -> None:
    projeto = Path(__file__).resolve().parent
    pasta_dados = projeto / "dados_scimago"
    pasta_dados.mkdir(parents = True, exist_ok = True)

    caminho_origem = pasta_dados / "scimago.db"
    caminho_destino = pasta_dados / "areas.db"

    if banco_completo(caminho_destino):
        return

    if not caminho_origem.exists():
        raise FileNotFoundError(f"Banco de origem não encontrado: {caminho_origem}")

    with sqlite3.connect(caminho_origem) as conn:
        conn.execute("ATTACH DATABASE ? AS areas;", (str(caminho_destino),))

        for area in areas:
            conn.executescript(SQL_TEMPLATE.format(area = area))

        conn.commit()
        conn.execute("DETACH DATABASE areas;")


if __name__ == "__main__":
    consolidar_areas()