from core.lattes import ArtigoLattes, extrair_artigos, filtrar_por_janela

HTML = """
<div id="artigos-completos">
 <div class="artigo-completo"><span class="transform">
  <span class='informacao-artigo' data-tipo-ordenacao='ano'>2024</span>
  Fulano. Um titulo. Revista A<sup><img class='ajaxJCR' data-issn='12345678' /></sup>, v. 1, 2024.
  <span class="citacoes" cvURI="/x?doi=10.1/abc&issn=12345678&volume=1&titulo=Um titulo&sequencial=1&nomePeriodico=Revista A & B"></span>
 </span></div>
 <div class="artigo-completo"><span class="transform">
  <span class='informacao-artigo' data-tipo-ordenacao='ano'>2019</span>
  <span class="citacoes" cvURI="/x?doi=&issn=0000000X&volume=1&titulo=Velho&sequencial=2&nomePeriodico=Revista B"></span>
 </span></div>
</div>
"""


def test_extrai_campos():
    artigos = extrair_artigos(HTML)
    assert len(artigos) == 2
    assert artigos[0].ano == 2024
    assert artigos[0].periodico == "Revista A & B"
    assert artigos[0].issn == "12345678"
    assert artigos[1].issn == "0000000X"


def test_sem_secao_devolve_lista_vazia():
    assert extrair_artigos("<html></html>") == []


def test_filtra_janela():
    artigos = [ArtigoLattes(a, "t", "p", "1") for a in (2018, 2022, 2025, 2026, None)]
    anos = [a.ano for a in filtrar_por_janela(artigos, 2025, 4)]
    assert anos == [2022, 2025]
