"""Leitura do currículo Lattes (HTML) para extrair os artigos publicados em periódicos.

Aceita dois formatos de arquivo:
  * o HTML "normal" (Salvar página como... no navegador);
  * o HTML gerado por "view-source:" (cada linha do código vira uma linha de tabela).

Para cada artigo em "Artigos completos publicados em periódicos" são extraídos:
ano, título, nome do periódico, ISSN e DOI. O ISSN é a melhor chave para cruzar
com a base do Scimago, pois os nomes variam (ex.: "REVISTA X (IMPRESSO)").
"""
from __future__ import annotations

import html as _html
import re
from dataclasses import dataclass
from typing import Iterable, Optional

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class ArtigoLattes:
    ano: Optional[int]
    titulo: str
    periodico: str
    issn: str  # só dígitos (8 caracteres, o último pode ser X); "" se não houver
    doi: str = ""


def _decodificar(conteudo: bytes) -> str:
    for codificacao in ("utf-8", "cp1252"):
        try:
            return conteudo.decode(codificacao)
        except UnicodeDecodeError:
            continue
    return conteudo.decode("latin-1", errors="replace")


def _desfazer_view_source(texto: str) -> str:
    """Reconstrói o HTML original quando o arquivo veio de 'view-source:'."""
    if 'class="line-content"' not in texto:
        return texto
    celulas = re.findall(r'<td class="line-content">(.*?)</td></tr>', texto, flags=re.S)
    return "\n".join(_html.unescape(re.sub(r"<[^>]+>", "", c)) for c in celulas)


def _limpar(valor: str) -> str:
    return re.sub(r"\s+", " ", _html.unescape(valor)).strip()


def _dados_do_bloco(bloco) -> Optional[ArtigoLattes]:
    ano_tag = bloco.find("span", attrs={"data-tipo-ordenacao": "ano"})
    ano = None
    if ano_tag and ano_tag.get_text(strip=True).isdigit():
        ano = int(ano_tag.get_text(strip=True))

    titulo = periodico = issn = doi = ""

    citacoes = bloco.find("span", class_="citacoes")
    uri = (citacoes.get("cvuri") or citacoes.get("cvURI") or "") if citacoes else ""
    if uri:
        m = re.search(r"nomePeriodico=(.*)$", uri)
        periodico = _limpar(m.group(1)) if m else ""
        m = re.search(r"[?&]issn=([0-9Xx]*)", uri)
        issn = m.group(1).upper() if m else ""
        m = re.search(r"titulo=(.*?)&sequencial=", uri)
        titulo = _limpar(m.group(1)) if m else ""
        m = re.search(r"doi=(.*?)&issn=", uri)
        doi = m.group(1) if m else ""

    # Plano B (artigo sem bloco de citações): usa o texto antes do <sup> do ISSN.
    if not periodico or not issn:
        img = bloco.find("img", class_="ajaxJCR")
        if img is not None and not issn:
            issn = re.sub(r"[^0-9Xx]", "", img.get("data-issn", "")).upper()
        sup = bloco.find("sup")
        if sup is not None and not periodico:
            anterior = sup.previous_sibling
            texto = str(anterior) if anterior is not None else ""
            periodico = _limpar(texto.split(". ")[-1])

    if not periodico:
        return None
    return ArtigoLattes(ano=ano, titulo=titulo, periodico=periodico, issn=issn, doi=doi)


def extrair_artigos(conteudo: bytes | str) -> list[ArtigoLattes]:
    """Lista os artigos completos publicados em periódicos de um Lattes em HTML."""
    texto = conteudo if isinstance(conteudo, str) else _decodificar(conteudo)
    texto = _desfazer_view_source(texto)
    sopa = BeautifulSoup(texto, "html.parser")
    secao = sopa.find(id="artigos-completos")
    if secao is None:
        return []
    artigos = []
    for bloco in secao.select("div.artigo-completo"):
        artigo = _dados_do_bloco(bloco)
        if artigo is not None:
            artigos.append(artigo)
    return artigos


def filtrar_por_janela(
    artigos: Iterable[ArtigoLattes], ano_referencia: int, anos_janela: int
) -> list[ArtigoLattes]:
    """Mantém os artigos entre (ano_referencia - anos_janela + 1) e ano_referencia."""
    ano_inicial = ano_referencia - anos_janela + 1
    return [
        a for a in artigos if a.ano is not None and ano_inicial <= a.ano <= ano_referencia
    ]
