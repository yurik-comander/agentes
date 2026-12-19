# Revisão — temas-ebook v1.0.1 — 13/12 a 19/12/2026

> Entregável da etapa E4 (modelo `docs/template-revisao.md`). A decisão é de Raphael.

**Resumo:** o agente cumpre todos os critérios da spec com folga (0% erro, custo ~57x abaixo do alvo, p95 6,5 s, nota média 5,0). A evidência de qualidade é fraca: 6 entradas distintas, 9 das 11 execuções numa só sessão de 18 min e as saídas não ficam gravadas. **Recomendação: promover**, com 2 ajustes leves no Estacionamento. **Decisão de Raphael (19/12/2026): promover.**

## Métricas (relatório `reports/temas-ebook-2026-12-19.md` + consulta à `agent_runs` em 19/12)
- Execuções: 11 (meta ~20)            - Taxa de erro: 0%
- Custo médio/run: US$ 0,00053        - Custo total: US$ 0,0059
- Latência p50/p95: 5,9 s / 6,5 s     - Qualidade média: 5,0 (10 notas; 1 execução sem nota)

## O que a tabela mostra (linhas da v1.0.1)
- **Uso concentrado:** 2 execuções em 13/12 e 9 em 19/12, entre 08h54 e 09h12. Não é uma semana de uso real.
- **6 entradas distintas:** "Pitagoras" rodou 3 vezes, "Kit de Sobrevivência" 2 vezes, "mães que trabalham fora" 2 vezes.
- **`publico_alvo` usado como assunto:** em 6 de 11 execuções o campo recebeu um assunto ("Pitagoras", "Geopolitica Militar", "Kit de Sobrevivência") ou um nível ("iniciante"). O agente respondeu, e as notas foram 5. Ou seja: o uso real é "temas a partir de um assunto", e a spec pede "a partir de um público".
- **Notas todas 5:** sem as saídas gravadas, não dá para reler o que recebeu 5. Hipótese (não verificada): a nota mede "veio algo útil", não "eu escreveria e venderia isso".

## Perguntas
1. **Atingiu o critério de sucesso da spec?** Sim. 100% JSON válido com 5 temas sem repetição (validação no código, 0 erros) e média ≥ 4 (5,0).
2. **Custo ≤ alvo?** Sim: US$ 0,00053 contra US$ 0,03. Latência 6,5 s contra 30 s.
3. **3 falhas mais frequentes?** Nenhuma falha técnica. O padrão é de entrada: assunto no lugar do público (6/11). Não derrubou a qualidade, segundo as notas.
4. **A tarefa continua única?** Sim. Nada pede para dividir. O agente de sumário e capítulos segue no backlog.

## Recomendação: promover (a decisão é de Raphael)
**Recomendo promover** porque passou em tudo com margem grande, custa quase nada e o risco é baixo (só gera ideias, que você lê). Mais uma rodada E2-E4 só para confirmar notas 5 gastaria tempo sem mudar o agente.

Contra a recomendação: a qualidade foi medida com pouca variedade. Se quiser mais confiança antes de promover, a alternativa é estender a E3 por 1 semana com ~10 entradas diferentes, dando nota pela pergunta da spec.

## Mudanças sugeridas (para o Estacionamento, não bloqueiam a promoção)
Sem mudança de prompt agora; a versão em uso segue 1.0.1.

1. **Gravar a saída na telemetria** (código, v1.0.2): `notes` passa a levar também os 5 títulos, para a próxima revisão poder reler o que recebeu cada nota.
   ```diff
   - {"origem": "cli", "entrada": {...}}
   + {"origem": "cli", "entrada": {...}, "titulos": ["...", "...", "...", "...", "..."]}
   ```
2. **Aceitar o jeito real de usar** (prompt + spec, v1.1): deixar `publico_alvo` opcional quando houver `assunto`, ou dizer no prompt o que fazer quando o público parecer um assunto.
   ```diff
     - `assunto` (opcional): se vier vazio ou ausente, escolha assuntos variados que sirvam a esse público.
   + - Se `publico_alvo` parecer um assunto (ex.: "Pitágoras"), trate-o como assunto e escolha o público mais provável para ele, dito no campo `dor`.
   ```
