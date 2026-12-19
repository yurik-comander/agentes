# agentes

## O que é
Agentes Python (Anthropic SDK ou Claude Agent SDK), um por vez, com telemetria no Supabase e dashboard Streamlit.

## Stack
- Python 3.11+ · `anthropic` · `claude-agent-sdk` (só se precisar de ferramentas) · `supabase` · `streamlit` · `pandas`
- Supabase: tabela `agent_runs`, view `agent_summary`

## Comandos
- Instalar: `pip install -r requirements.txt`
- Rodar um agente: `python -m agents.<nome>.agent`
- Testes: `pytest`
- Dashboard: `streamlit run dashboard/app.py`
- Teste de telemetria (sem custo): `python -m core.smoke`
- Relatório de um agente: `python -m core.report <nome>`

## Convenções
- Um agente em construção por vez (WIP = 1): conferir `registry/agents.md`.
- Cada agente em `agents/<nome>/`: spec.md, prompt.md, agent.py, tests/cases.yaml, CHANGELOG.md.
- Uma tarefa por agente. Entrada e saída da spec; validar a saída contra o schema.
- Prompt só em `prompt.md`. Mudança de prompt sobe a versão e entra no CHANGELOG.
- Toda execução passa por `core/telemetry.py::track_run`. Modelos e preços só em `core/config.py`.
- Commits: `spec(<nome>): vX.Y` (E1, só `agents/<nome>/spec.md`, ramo `spec/<nome>`) · `agent(<nome>): vX.Y` · tag `<nome>-vX.Y` · commit de etapa: `feat(E#): ...`
- Antes de pedir commit: rodar os testes do agente e chamar o subagente `revisor-de-agente`.
- Ao fechar: atualizar `registry/agents.md` e o CHANGELOG.
- Achados e decisões de implementação: `docs/achados.md`. Decisões de agente (criar, promover, ajustar, aposentar): `docs/decisoes.md`.

## Ambientes
- Local: `.env` (nunca no Git, nunca lido pelo Claude)
- Produção: nenhuma por enquanto, os agentes rodam local (nunca tocar sem decisão minha)

## Regras específicas deste repositório
- Responder em português do Brasil.
