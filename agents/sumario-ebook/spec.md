# Spec — sumario-ebook (v1.0)

- **Objetivo (1 frase):** montar o sumário com roteiro de um e-book de não ficção a partir de um tema já escolhido.
- **Tarefa única:** gerar a lista de capítulos do e-book, cada um com título, objetivo e tópicos. Escrever o texto dos capítulos é outro agente (backlog).
- **Entrada:**
  - `titulo` (string, obrigatório): título do e-book (normalmente um tema do temas-ebook)
  - `subtitulo` (string, obrigatório): a promessa em 1 frase
  - `publico_alvo` (string, obrigatório)
  - `profundidade` (enum, obrigatório): `iniciante` | `intermediario` | `avancado`
  - Exemplo: `{"titulo": "Orçamento em 15 Minutos", "subtitulo": "Organize o dinheiro da casa sem planilha complicada", "publico_alvo": "mães que trabalham fora", "profundidade": "iniciante"}`
- **Saída:** JSON validado contra o schema abaixo.
  ```json
  {
    "capitulos": [
      {
        "numero": 1,
        "titulo": "string",
        "objetivo": "string (o que o leitor sabe ou consegue fazer ao fim do capítulo, 1 frase)",
        "topicos": ["string", "string", "string"]
      }
    ]
  }
  ```
  Regras: `capitulos` tem de 5 a 10 itens, e o agente escolhe quantos conforme o tema e a profundidade; `numero` vai de 1 a N, em ordem; `topicos` tem 3 a 5 itens; todos os campos não vazios; títulos de capítulo sem repetição.
  Exemplo de 1 item: `{"numero": 1, "titulo": "Para onde vai o seu dinheiro", "objetivo": "Saber quanto entra e quanto sai por mês, sem planilha", "topicos": ["Juntar extratos e notas do último mês", "Separar gastos fixos e variáveis", "Achar os 3 maiores vazamentos"]}`
- **Ferramentas necessárias:** nenhuma.
- **Tecnologia:** Anthropic Python SDK simples (`agent-simples.py`).
- **Modelo:** haiku (Haiku 5.5, esforço baixo). Motivo: no temas-ebook o Haiku passou no critério a ~1/20 do custo do Sonnet (`docs/decisoes.md` #2). Na E2, rodar os casos também no Sonnet 5.5 para comparar; o Sonnet só fica se o Haiku não passar no critério de qualidade.
- **Custo-alvo por execução:** até US$ 0,03 (estimativa: ~US$ 0,001 no Haiku, ~US$ 0,015 no Sonnet, com ~1 mil tokens de entrada e ~1,2 mil de saída; preços de `core/config.py`, conferir na E2).
- **Latência-alvo:** até 30 s.
- **Critério de sucesso (mensurável):**
  - Automático: 100% das saídas com JSON válido, 5 a 10 capítulos, numeração 1..N, 3-5 tópicos por capítulo, nenhum título repetido.
  - Humano: Raphael dá nota 1-5 por caso ("eu escreveria este e-book seguindo este roteiro?"); passa se ≥ 4 de 5 casos tiverem nota ≥ 4.
  - E3: média de `quality_score` ≥ 4.
- **Fora do escopo (o que NÃO faz):** escrever o texto dos capítulos (backlog, outro agente); escolher o tema (temas-ebook); introdução, conclusão ou bônus como seções à parte (podem ser capítulos, se fizer sentido); escolher o número de capítulos pela entrada (decisão de Raphael: o agente decide, entre 5 e 10); número de páginas; capa; pesquisa na web.
- **Casos de teste (3–5):**
  1. `Orçamento em 15 Minutos` / `Organize o dinheiro da casa sem planilha complicada` · `mães que trabalham fora` · iniciante → capítulos práticos, do diagnóstico à rotina, linguagem leiga.
  2. `Testes que Pegam Bugs de Verdade` / `Pytest além do assert para quem já programa` · `desenvolvedores Python júnior` · intermediario → capítulos técnicos, sem ensinar o básico de Python.
  3. `Margem no Prato` / `Engenharia de cardápio para lucrar mais sem subir preço` · `pequenos donos de restaurante` · avancado → capítulos de gestão com decisões e indicadores.
  4. `Celular sem Medo` / `WhatsApp, fotos e chamadas de vídeo passo a passo` · `aposentados que querem aprender a usar o celular` · iniciante → poucos capítulos (perto de 5), bem básicos, sem jargão.
  5. `Agenda Cheia no Instagram` / `Como a nutricionista recém-formada atrai os primeiros pacientes` · `nutricionistas recém-formadas` · intermediario → capítulos de captação de clientes, sem promessa de resultado garantido.
- **Riscos / dados sensíveis:** sem dados pessoais na entrada. Riscos: capítulos genéricos ou repetidos entre si; ordem sem progressão lógica; tópicos que prometem demais (saúde, dinheiro). O prompt pede progressão do básico ao aplicado e promessas realistas. Tema vindo do temas-ebook é hipótese de venda, não validada.
