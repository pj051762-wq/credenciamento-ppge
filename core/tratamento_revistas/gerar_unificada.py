from pathlib import Path
import sqlite3

areas_pt = {
    "agricultural_and_biological_sciences": "Ciências Agrárias e Biológicas",
    "arts_and_humanities": "Artes e Humanidades",
    "biochemistry_genetics_and_molecular_biology": "Bioquímica, Genética e Biologia Molecular",
    "business_management_and_accounting": "Administração, Gestão e Contabilidade",
    "chemical_engineering": "Engenharia Química",
    "chemistry": "Química",
    "computer_science": "Ciência da Computação",
    "decision_sciences": "Ciências da Decisão",
    "dentistry": "Odontologia",
    "earth_and_planetary_sciences": "Ciências da Terra e Planetárias",
    "economics_econometrics_and_finance": "Economia, Econometria e Finanças",
    "energy": "Energia",
    "engineering": "Engenharia",
    "environmental_science": "Ciência Ambiental",
    "health_professions": "Profissões da Saúde",
    "immunology_and_microbiology": "Imunologia e Microbiologia",
    "materials_science": "Ciência dos Materiais",
    "mathematics": "Matemática",
    "medicine": "Medicina",
    "multidisciplinary": "Multidisciplinar",
    "neuroscience": "Neurociência",
    "nursing": "Enfermagem",
    "pharmacology_toxicology_and_pharmaceutics": "Farmacologia, Toxicologia e Farmácia",
    "physics_and_astronomy": "Física e Astronomia",
    "psychology": "Psicologia",
    "social_sciences": "Ciências Sociais",
    "veterinary": "Medicina Veterinária",
}

assert len(areas_pt) == 27, f"Esperado 27 áreas, encontrado {len(areas_pt)}"

def _quote_id(identificador: str) -> str:
    return '"' + identificador.replace('"', '""') + '"'

def consolidar_por_revista(nome_tabela_destino: str = "revistas_maximos") -> None:
    projeto = Path(__file__).resolve().parent
    caminho_db = projeto / "dados_scimago" / "areas.db"

    if not caminho_db.exists():
        raise FileNotFoundError(f"Banco não encontrado: {caminho_db}")

    unions = "\n    UNION ALL\n    ".join(
        f"""
        SELECT
            Revistas,
            {_quote_id(area)} AS area_origem,
            CAST(Maior AS REAL) AS maior_area
        FROM {_quote_id(area)}
        WHERE Revistas IS NOT NULL AND TRIM(Revistas) <> ''
        """
        for area in areas_pt
    )

    colunas_areas = ",\n    ".join(
        f"""MAX(CASE WHEN area_origem = '{area}' THEN maior_area END) AS {_quote_id(f"Máximo {nome_pt}")}"""
        for area, nome_pt in areas_pt.items()
    )

    expr_max_geral = ", ".join(
        f"""COALESCE({_quote_id(f"Máximo {nome_pt}")}, 0.0)"""
        for nome_pt in areas_pt.values()
    )

    sql = f"""
    DROP TABLE IF EXISTS {_quote_id(nome_tabela_destino)};
    CREATE TABLE {_quote_id(nome_tabela_destino)} AS
    WITH base_empilhada AS (
        {unions}
    ),
    pivot_areas AS (
        SELECT
            Revistas,
            {colunas_areas}
        FROM base_empilhada
        GROUP BY Revistas
    )
    SELECT
        Revistas,
        MAX({expr_max_geral}) AS {_quote_id("Máximo Geral")},
        {", ".join(_quote_id(f"Máximo {nome_pt}") for nome_pt in areas_pt.values())}
    FROM pivot_areas;
    """

    with sqlite3.connect(caminho_db) as conn:
        conn.executescript(sql)
        conn.commit()


if __name__ == "__main__":
    consolidar_por_revista()