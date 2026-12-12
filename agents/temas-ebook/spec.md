# Spec — temas-ebook (v1.0 · aprovada por Raphael em 12/12/2026)

- **Objetivo (1 frase):** sugerir 5 temas de e-book com potencial de venda para um público-alvo, no nível de profundidade pedido.
- **Tarefa única:** gerar 5 opções de tema de e-book.
- **Entrada:**
  - `publico_alvo` (string, obrigatório)
  - `profundidade` (enum, obrigatório): `iniciante` | `intermediario` | `avancado`
  - `assunto` (string, opcional; vazio = temas livres para o público)
  - Exemplo: `{"publico_alvo": "mães que trabalham fora e querem organizar as finanças", "profundidade": "iniciante", "assunto": "finanças pessoais"}`
- **Saída:** JSON validado contra o schema abaixo.
  ```json
  {
    "temas": [
      {
        "titulo": "string",
        "subtitulo": "string (a promessa em 1 frase)",
        "dor": "string (problema do público que o tema resolve)",
        "por_que_vende": "string (1-2 frases; opinião do modelo, sem pesquisa de mercado)"
      }
    ]
  }
  ```
  Regras: `temas` tem exatamente 5 itens; todos os campos obrigatórios e não vazios; títulos sem repetição.
  Exemplo de 1 item: `{"titulo": "Orçamento em 15 Minutos", "subtitulo": "Organize o dinheiro da casa sem planilha complicada", "dor": "Falta de tempo para controlar gastos", "por_que_vende": "Promessa rápida e concreta para quem tem rotina cheia; tema com busca constante."}`
- **Ferramentas necessárias:** nenhuma.
- **Tecnologia:** Anthropic Python SDK simples (`agent-simples.py`).
- **Modelo:** sonnet (Sonnet 5.5, esforço baixo). Motivo: tarefa criativa em que a qualidade do tema pesa. Na E2, testar também haiku; se passar no critério de qualidade, fica o haiku.
  - **Decisão da E2 (12/12/2026):** Haiku 5.5 passou no critério (5/5 casos com nota ≥ 4, US$ 0,0005 e 7,5 s no pior caso) e é o modelo da v1.0. Detalhes no CHANGELOG.
- **Custo-alvo por execução:** até US$ 0,03 (estimativa: ~US$ 0,03 no Sonnet, ~US$ 0,002 no Haiku; preços de nov/2026, conferir na E2).
- **Latência-alvo:** até 30 s.
- **Critério de sucesso (mensurável):**
  - Automático: 100% das saídas com JSON válido, exatamente 5 temas, nenhum título repetido.
  - Humano: Raphael dá nota 1-5 por caso ("eu escreveria e venderia isso?"); passa se ≥ 4 de 5 casos tiverem nota ≥ 4.
  - E3: média de `quality_score` ≥ 4.
- **Fora do escopo (o que NÃO faz):** sumário e capítulos (backlog, outro agente); preço de venda e pesquisa de concorrência (descartados); escrever o e-book; capa; pesquisa na web.
- **Casos de teste (3–5):**
  1. `mães que trabalham fora` · iniciante · `finanças pessoais` → 5 temas práticos e simples, linguagem leiga.
  2. `desenvolvedores Python júnior` · intermediario · `testes automatizados` → 5 temas técnicos de nível médio, sem o básico de Python.
  3. `pequenos donos de restaurante` · avancado · (sem assunto) → 5 temas de gestão avançada, assuntos variados.
  4. `aposentados que querem aprender a usar o celular` · iniciante · (sem assunto) → 5 temas bem básicos, sem jargão.
  5. `nutricionistas recém-formadas` · intermediario · `marketing digital` → 5 temas de captação de clientes para a área.
- **Riscos / dados sensíveis:** sem dados pessoais na entrada. Risco de temas genéricos ou de promessas exageradas (ex.: saúde, dinheiro fácil): o prompt pede promessas realistas. `por_que_vende` é hipótese do modelo, não dado de mercado.
