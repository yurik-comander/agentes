# Decisões de agentes

> Decisões sobre quais agentes criar, promover, ajustar ou aposentar. Decisões de implementação ficam em `docs/achados.md`.

| # | Data | Agente | Decisão | Motivo |
|---|---|---|---|---|
| 1 | 12/12/2026 | temas-ebook | Criar: primeiro agente do projeto, spec v1.0 aprovada na E1 | Tarefa única e simples (5 temas de e-book vendáveis para um público e nível) para estrear o processo |
| 2 | 12/12/2026 | temas-ebook | v1.0 roda no Haiku 5.5 (esforço baixo) | Passou no critério (5/5 casos com nota ≥ 4, média 4,3) a US$ 0,0005 por execução, ~20x menos que o Sonnet 5.5 (média 4,6). Sonnet fica como primeira alavanca se a qualidade cair na E3 |
| 3 | 19/12/2026 | temas-ebook | Promover a v1.0.1 (E4) | Passou em todos os critérios da spec na E3 (11 execuções, 0% erro, US$ 0,00053, p95 6,5 s, nota 5,0). Evidência de qualidade fraca (6 entradas distintas, saídas não gravadas); 2 ajustes leves no Estacionamento. Revisão: `docs/revisoes/temas-ebook-v1.0.1.md` |
| 4 | 19/12/2026 | sumario-ebook | Criar: spec v1.0 aprovada na E1 (PR #8) | Item #1 do backlog; só o sumário com roteiro, o texto dos capítulos virou o item #2 |
| 5 | 19/12/2026 | sumario-ebook | v1.0 roda no Haiku 5.5 (esforço baixo), sem comparar com o Sonnet | Passou no critério com nota 5 nos 5 casos, a US$ 0,0006 por execução (máx. 6,5 s). A spec só troca de modelo se o Haiku falhar; Raphael dispensou a rodada no Sonnet |
