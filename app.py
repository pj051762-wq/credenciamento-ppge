import math
from pathlib import Path

import pandas as pd
import streamlit as st

from core.lattes import extrair_artigos, filtrar_por_janela
from core.periodo import ampliar_janela
from core.regras import Artigo, avaliar, calcular_janela_anos
from core.scimago import (
    CAMINHO_DB,
    buscar_periodicos,
    carregar_base,
    detalhar_periodico,
    percentil_maximo,
)
from meta_info import obter_ultima_atualizacao

# --- Login simples (mock para o MVP) ---
st.set_page_config(page_title="Credenciamento PPGE", page_icon="🎓")

# Simulação de login (depois podemos melhorar com streamlit-authenticator)
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.title("🔐 Acesso Restrito")
    user = st.text_input("Usuário")
    pwd = st.text_input("Senha", type="password")
    if st.button("Entrar"):
        if user == "professor" and pwd == "admin123":  # Senha simples para teste
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error("Usuário ou senha incorretos.")
    st.stop()


@st.cache_data(show_spinner="Carregando base do Scimago...")
def _carregar(caminho: str, modificado):
    # "modificado" entra na chave do cache: se o arquivo aparecer ou mudar, recarrega.
    return carregar_base(Path(caminho))


def _base_scimago():
    modificado = CAMINHO_DB.stat().st_mtime if CAMINHO_DB.exists() else None
    return _carregar(str(CAMINHO_DB), modificado)


def _diagnostico():
    """Mostra o que o site enxerga no servidor (para achar o scimago.db)."""
    raiz = CAMINHO_DB.parent.parent  # pasta que contém dados_scimago
    st.write(f"Caminho procurado: `{CAMINHO_DB}`")
    st.write(f"Conteúdo de {raiz.name}:", sorted(p.name for p in raiz.iterdir()) if raiz.exists() else "pasta não existe")
    pasta = CAMINHO_DB.parent
    if pasta.exists():
        st.write("Dentro de dados_scimago:", sorted(p.name for p in pasta.iterdir()))
    else:
        st.write("A pasta dados_scimago **não existe** nesse local.")
    if CAMINHO_DB.exists():
        st.write(f"scimago.db existe, tamanho: {CAMINHO_DB.stat().st_size / 1e6:.1f} MB")
        with open(CAMINHO_DB, "rb") as f:
            if f.read(20).startswith(b"version https://git"):
                st.write("⚠️ O arquivo é só um ponteiro do Git LFS, não o banco de verdade.")


def _preencher_campo(i: int, titulo: str, percentil: float):
    st.session_state[f"t{i}"] = titulo
    st.session_state[f"p{i}"] = float(percentil)  # valor completo, sem arredondar


def preencher_com_tabela(tabela: pd.DataFrame):
    """Botão do Lattes: copia os 4 maiores percentis da tabela para os campos."""
    melhores = (
        tabela.dropna(subset=["Percentil"])
        .sort_values("Percentil", ascending=False)
        .head(4)
        .reset_index(drop=True)
    )
    for i in range(4):
        if i < len(melhores):
            _preencher_campo(i, str(melhores.loc[i, "Periódico"]), melhores.loc[i, "Percentil"])
        else:
            st.session_state[f"t{i}"] = ""
            st.session_state[f"p{i}"] = 0.0


def adicionar_da_busca(titulo: str, percentil: float):
    """Botão da busca: coloca a revista escolhida no campo (1 a 4) selecionado."""
    _preencher_campo(int(st.session_state["slot_busca"]) - 1, titulo, percentil)


st.title("🎓 Credenciamento Docente PPGE")
st.caption("Case ME315 — Artigo X + Artigo Y")

# --- 1) Período de análise (Artigo Y) ---
st.subheader("1) Período de Análise (Artigo Y)")
n_parentalidade = int(
    st.number_input(
        "Licenças de parentalidade (quantidade)",
        min_value=0,
        step=1,
        value=0,
        help="Cada licença amplia o período em 2 anos.",
    )
)
n_pcd = int(
    st.number_input(
        "Docente, cônjuge ou dependentes PcD (quantidade de pessoas)",
        min_value=0,
        step=1,
        value=0,
        help="Cada pessoa amplia o período em 2 anos.",
    )
)
meses_medica = st.number_input("Licença médica (meses)", min_value=0.0, step=1.0)
# Licença médica: continua sendo calculada por core/regras.py (sem parentalidade/PcD).
janela_medica = calcular_janela_anos(False, False, meses_medica)
# Parentalidade e PcD acumulam: +2 anos por licença e +2 anos por pessoa PcD.
janela = ampliar_janela(janela_medica, n_parentalidade, n_pcd)
ano_ref = int(
    st.number_input(
        "Ano final do período",
        min_value=2000,
        max_value=2100,
        value=2025,
        step=1,
        help="Último ano com dados no SJR. As notas usam os 4 anos até este ano; o Artigo Y amplia só o período das publicações.",
    )
)
# Artigo Y só amplia o período das PUBLICAÇÕES aceitas (quais artigos entram).
# As notas (percentis) são sempre as dos 4 anos do Artigo X.
ANOS_NOTA = 4
anos_janela = math.ceil(float(janela))
ano_ini = ano_ref - anos_janela + 1  # primeiro ano de publicação aceito
ano_ini_nota = ano_ref - ANOS_NOTA + 1  # primeiro ano usado para as notas
st.caption(
    f"Publicações aceitas: {ano_ini} a {ano_ref}. "
    f"Notas (percentil) consideradas: {ano_ini_nota} a {ano_ref}."
)

base = _base_scimago()
if base is None:
    st.warning(
        "Banco do Scimago não encontrado (esperado em core/tratamento_revistas/dados_scimago/scimago.db). "
        "A busca de revistas fica desativada e os percentis do Lattes devem ser digitados na tabela."
    )
    with st.expander("Diagnóstico (mande um print disto)"):
        _diagnostico()
else:
    anos_na_base = sorted(base["ano"].unique())
    if ano_ini_nota < anos_na_base[0] or ano_ref > anos_na_base[-1]:
        st.warning(
            f"A base só tem os anos {anos_na_base[0]} a {anos_na_base[-1]}; "
            f"as notas de {ano_ini_nota} a {ano_ref} podem ficar incompletas."
        )

# --- 2) Buscar revista ---
st.subheader("2) Buscar revista")
if base is None:
    st.caption("Indisponível enquanto o banco do Scimago não for encontrado.")
else:
    termo = st.text_input("Nome da revista (ou parte do nome)", key="busca_termo")
    if termo:
        opcoes = buscar_periodicos(base, termo)
        if not opcoes:
            st.caption("Nenhuma revista encontrada (ou digite pelo menos 3 letras).")
        else:
            escolhida = st.selectbox("Resultados", [o[0] for o in opcoes])
            res = percentil_maximo(base, "", escolhida, ano_ini_nota, ano_ref)
            if res is None:
                st.warning(f"'{escolhida}' não tem percentil no período {ano_ini_nota}–{ano_ref}.")
            else:
                st.success(
                    f"Maior percentil: {res.percentil:.3f} "
                    f"(área: {res.area.replace('_', ' ')}, ano: {res.ano})"
                )
                detalhe = detalhar_periodico(base, "", escolhida, ano_ini_nota, ano_ref)
                with st.expander("Ver todas as áreas e anos"):
                    st.dataframe(
                        detalhe,
                        hide_index=True,
                        column_config={"percentil": st.column_config.NumberColumn(format="%.3f")},
                    )
                c1, c2 = st.columns([1, 2])
                c1.selectbox("Campo", [1, 2, 3, 4], key="slot_busca")
                c2.button(
                    "Adicionar ao campo escolhido",
                    on_click=adicionar_da_busca,
                    args=(escolhida, res.percentil),
                )

# --- 3) Importar Lattes ---
st.subheader("3) Importar Lattes (opcional)")
arquivo = st.file_uploader("Lattes em HTML", type=["html", "htm"])
if arquivo is not None:
    artigos_lattes = extrair_artigos(arquivo.getvalue())
    if not artigos_lattes:
        st.warning("Não encontrei a seção 'Artigos completos publicados em periódicos' neste arquivo.")
    else:
        no_periodo = filtrar_por_janela(artigos_lattes, ano_ref, anos_janela)
        linhas = []
        for a in no_periodo:
            r = percentil_maximo(base, a.issn, a.periodico, ano_ini_nota, ano_ref)  # None se não há base
            linhas.append(
                {
                    "Ano": a.ano,
                    "Periódico": a.periodico,
                    "Percentil": r.percentil if r else None,
                    "Melhor área": r.area.replace("_", " ") if r else "não encontrado no SJR",
                    "Ano do percentil": r.ano if r else None,
                }
            )
        tabela = pd.DataFrame(
            linhas, columns=["Ano", "Periódico", "Percentil", "Melhor área", "Ano do percentil"]
        )
        tabela["Percentil"] = tabela["Percentil"].astype(float)
        sem_nota = int(tabela["Percentil"].isna().sum())
        st.caption(
            f"{len(artigos_lattes)} artigos no Lattes; {len(no_periodo)} publicados entre {ano_ini} e {ano_ref}"
            + (f"; {sem_nota} sem percentil. Você pode digitar o percentil na tabela." if sem_nota else ".")
        )
        editada = st.data_editor(
            tabela,
            hide_index=True,
            disabled=["Ano", "Periódico", "Melhor área", "Ano do percentil"],
            column_config={
                "Percentil": st.column_config.NumberColumn(
                    min_value=0.0, max_value=1.0, format="%.3f"  # sem step: step=0.01 cortaria em 2 casas
                )
            },
            key="editor_lattes",
        )
        st.button(
            "Usar os 4 maiores percentis",
            on_click=preencher_com_tabela,
            args=(editada,),
            disabled=editada["Percentil"].notna().sum() == 0,
        )

# --- 4) Artigos indicados ---
with st.form("form_avaliacao"):
    st.subheader("4) Artigos indicados (até 4)")
    artigos = []
    for i in range(4):
        cols = st.columns([3, 2])
        titulo = cols[0].text_input(f"Periódico {i+1}", key=f"t{i}")
        perc = cols[1].number_input(
            f"Percentil SJR {i+1}",
            min_value=0.0,
            max_value=1.0,
            step=0.001,
            format="%.3f",
            key=f"p{i}",
        )
        artigos.append(Artigo(titulo or f"Artigo {i+1}", perc))

    enviado = st.form_submit_button("Avaliar Credenciamento")

if enviado:
    r = avaliar(artigos, janela)

    st.divider()
    st.subheader("Resultado da Avaliação")
    if r.credenciado:
        st.success(f"✅ CREDENCIADO — Pontuação: {r.pontuacao:.3f} (Mínimo 1,25)")
    else:
        st.error(f"❌ NÃO CREDENCIADO — Pontuação: {r.pontuacao:.3f} (Mínimo 1,25)")

    st.info(r.detalhes)

    col1, col2 = st.columns(2)
    with col1:
        st.write("**Artigos que somaram:**")
        for a in r.artigos_validos:
            st.write(f"- {a.titulo} (Percentil: {a.percentil:.3f})")
    with col2:
        st.write("**Artigos descartados (< 0,25):**")
        for a in r.artigos_descartados:
            st.write(f"- {a.titulo} (Percentil: {a.percentil:.3f})")

st.sidebar.divider()
st.sidebar.caption(f"Última atualização do código: {obter_ultima_atualizacao()}")
