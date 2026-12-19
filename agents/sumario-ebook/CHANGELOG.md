# CHANGELOG — sumario-ebook

## v1.0 · 19/12/2026 (E2 Construir)
- Primeira versão a partir da spec v1.0: sumário com roteiro (5 a 10 capítulos, cada um com numero, titulo, objetivo e 3-5 topicos) para titulo + subtitulo + publico_alvo + profundidade.
- Prompt pede progressão do básico ao aplicado, capítulos distintos, número de capítulos conforme tema e nível, e promessas realistas.
- Saída estruturada (`output_config.format`, JSON schema) + validação no código: 5-10 capítulos, numeração 1..N em ordem, 3-5 tópicos não vazios, campos não vazios, títulos sem repetição.
- Mesma base do temas-ebook v1.0.1: timeout de 30 s com 1 retentativa, entrada em `agent_runs.notes`, entrada real pela CLI com nota 1-5 antes de gravar.
- Modelo: **Haiku 5.5**, esforço baixo (spec). Rodada dos 5 casos no PC do Raphael em 19/12/2026 (linhas no Supabase, `notes.origem = "caso N"`):

| Modelo | JSON válido | Notas (casos 1-5) | Casos ≥ 4 | Custo médio | Custo máx. | Tempo máx. |
|---|---|---|---|---|---|---|
| Haiku 5.5 | 5/5 | 5 · 5 · 5 · 5 · 5 | 5/5 | US$ 0,0006 | US$ 0,0007 | 6,5 s |

  Sonnet 5.5 não rodou: o Haiku passou no critério com nota máxima e a spec só troca de modelo se ele falhar (decisão do Raphael, 19/12). Sonnet fica como primeira alavanca se a qualidade cair na E3.
