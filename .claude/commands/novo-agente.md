---
description: Etapa E2 (Construir) de um agente a partir da spec aprovada
argument-hint: <nome-do-agente>
---

Etapa E2 — Construir o agente "$ARGUMENTS". Siga o `CLAUDE.md` e o ciclo do `diretrizes-code.md`.

1. Leia `agents/$ARGUMENTS/spec.md`. Se não existir ou estiver incompleta, pare e diga o que falta.
2. Confira em `registry/agents.md` se há outro agente "em construção". Se houver, pare e avise.
3. Liste o plano em tarefas (E2-T1 Plano, E2-T2 Construir, E2-T3 Testar, E2-T4 Instrumentar, E2-T5 Publicar), cada uma com "feito quando..." e resultados esperados: arquivos, schema de entrada/saída, casos de teste, tecnologia. Pare e espere minha aprovação.
4. Execute uma tarefa por vez e pare no fim de cada uma. Use `core/telemetry.py`.
5. Nos testes, mostre: casos aprovados/total, tokens e custo médio por execução, comparado ao alvo da spec.
6. Chame o subagente `revisor-de-agente` e mostre os ajustes antes de aplicar.
7. Atualize `registry/agents.md` e o CHANGELOG. Não faça commit sem eu pedir. Merge, tag e deploy são meus (push só se a etapa rodar na conversa com o repositório ligado).
8. Termine com o [RETORNO] da etapa.
