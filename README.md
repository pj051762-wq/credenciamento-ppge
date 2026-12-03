# Credenciamento Docente PPGE (Case ME315)

Este repositório contém a solução do Case ME315, com a implementação das regras dos Artigos X e Y para o credenciamento docente no PPGE. Projeto realizado por Danilo Dias Correia Barbosa (RA: 187010), Matheus Rodrigues da Silva (RA:259256) e Pedro José Sinício de Abreu (RA:241584).

## 🌐 Acesse o App (na nuvem)
O site está hospedado publicamente no Streamlit Community Cloud:
👉 **[Acessar o Credenciamento PPGE](https://credenciamento-ppge-me315.streamlit.app/)**

*   **Usuário:** `professor`
*   **Senha:** `admin123`
*   *(Nota: O Streamlit Cloud hiberna após um tempo sem uso. Se a página inicial demorar, basta clicar em "Yes, get this app back up!").*

## 🛠️ Tecnologias Utilizadas
*   **Python**
*   **Streamlit** (Interface web)
*   **Pytest** (Testes unitários da regra de negócio)
*   **BeautifulSoup4** (Leitura do Lattes em HTML)

## 📁 Estrutura do Projeto
*   `app.py`: Código da interface web (Streamlit) e tela de login.
*   `meta_info.py`: Função de exibição de última atualização do projeto.
*   `core/tratamento_revistas/`: Pipeline para acessar/tratar o histórico de revistas da Scimago (2022-2025).
*   `core/tratamento_revistas/dados_scimago`: Armazena o arquivo compactado do histórico e os bancos de dados gerados pelos scripts em `tratamento_revistas`.
*   `core/tratamento_revistas/dados_scimago/scimago.db`: Banco contendo tabelas com o histórico de revistas simplificado, apenas com as colunas 'Sourceid', 'Title' e 'SJR'.
*   `core/tratamento_revistas/dados_scimago/areas.db`: Banco reduzido com 27 tabelas agrupadas por áreas do conhecimento, unificando as revistas com suas respectivas notas (2022-2025) e a nota máxima neste período.
*   `core/tratamento_revistas/gerar_unificada.py`: Cria uma tabela com todas as revistas distintas e seus máximos gerais, além do máximo por área se houver a partir de `areas.db`.
*   `core/lattes.py`: Leitura do currículo Lattes (HTML) para extrair os artigos publicados em periódicos.
*   `core/regras.py`: Lógica de cálculo do Artigo X e Artigo Y.
*   `core/scimago.py`: Consulta de percentis na base do Scimago (scimago.db feita no revistas.py).
*   `core/periodo.py`: Cálculo do período de análise (Artigo Y), em que cada licença de parentalidade e cada pessoa PcD somam 2 anos e a licença médica entra já somada ao período base.
*   `tests/test_lattes.py`: Testes das funções responsáveis por extrair e filtrar artigos no anexo.
*   `tests/test_regras.py`: Testes automatizados garantindo que a regra funciona.
*   `tests/test_scimago.py`: Teste carregando o banco temporário `scimago.db` para busca parcial de periódicos e cálculo do máximo geral para cada revista.
*   `tests/test_periodo.py`: Testes automatizados do cálculo do período, verificando que as ampliações acumulam e que quantidades negativas geram erro.
*   `exemplos_lattes`: Pasta com exemplos de lattes em HTML que podem ser utilizados para testar a aplicação.

## 🚀 Algumas justificativas
1. Para artigos publicados fora do período da base foi considerado o percentil máximo geral que o periódico teve durante o período da base.
2. O Streamlit foi escolhido devido à sua capacidade de criar interfaces de forma rápida e intuitiva, à facilidade de integração com dados, à simplicidade de hospedagem por meio do GitHub e à facilidade de manutenção da aplicação.
3. Para obter o Currículo Lattes em formato HTML, acesse o perfil do docente ou pós-graduando na versão anterior da Plataforma Lattes. Em seguida, pressione Ctrl+U para abrir o código-fonte da página e utilize Ctrl+S para salvá-lo no formato HTML. Alternativamente, essas opções podem ser acessadas pelo menu de contexto do botão direito do mouse.

## ⚙️ Como rodar o projeto localmente
1. Clone o repositório.
2. Instale as dependências: `pip install -r requirements.txt`
3. Execute o app: `streamlit run app.py`
4. Rode os testes: `python -m pytest`
