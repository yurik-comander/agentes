# CHANGELOG — temas-ebook

## v1.0.1 · 13/12/2026 (E2.1 Entrada real e nota)
- Prompt e modelo iguais à v1.0; muda só o código ao redor.
- Entrada real pela CLI: `--publico "..." --profundidade <iniciante|intermediario|avancado> [--assunto "..."]` (exclusivo com `--caso`/`--casos`; erro claro sem chamar o modelo se faltar algo).
- Toda execução grava a entrada em `agent_runs.notes` como JSON curto: `{"origem": "cli" | "caso N", "entrada": {...}}`.
- Com entrada real, mostra os 5 temas e pergunta `Nota (1-5, Enter pula)` **antes** de gravar: a nota vai no `quality_score` da mesma linha. Sem UPDATE e sem mudar o RLS.
- `track_run` aceita `duration_ms` definido pelo agente, para o tempo de dar a nota não contar como latência.

## v1.0 · 12/12/2026 (E2 Construir)
- Primeira versão a partir da spec v1.0: 5 temas (titulo, subtitulo, dor, por_que_vende) para público-alvo + profundidade + assunto opcional.
- Prompt pede recortes específicos e promessas realistas (sem saúde milagrosa, dinheiro fácil ou números inventados).
- Saída estruturada (`output_config.format`, JSON schema) + validação no código: exatamente 5 temas, campos não vazios, títulos sem repetição.
- Chamada com timeout de 30 s (alvo de latência) e 1 retentativa; resposta sem texto ou sem JSON vira erro claro, gravado na telemetria.
- Modelo: **Haiku 5.5**, esforço baixo. Testado contra o Sonnet 5.5 nos 5 casos da spec (saídas e notas em `tests/e2/`):

| Modelo | JSON válido | Notas (casos 1-5) | Casos ≥ 4 | Custo médio | Tempo máx. |
|---|---|---|---|---|---|
| Sonnet 5.5 | 5/5 | 5 · 3,5 · 5 · 4,5 · 5 | 4/5 | US$ 0,0116 | 11,0 s |
| Haiku 5.5 | 5/5 | 4,5 · 4 · 5 · 4 · 4 | 5/5 | US$ 0,0005 | 7,5 s |

  Os dois passam no critério; pela spec, fica o Haiku (~20x mais barato). O Sonnet teve média um pouco maior (4,6 contra 4,3): voltar a ele é a primeira alavanca se a qualidade cair na E3.
