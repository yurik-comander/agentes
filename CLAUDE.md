# Regras do repositório de Agentes

- Um agente por vez. Cada agente fica em `agents/<nome>/` com: spec.md, prompt.md, agent.py, tests/cases.yaml, CHANGELOG.md.
- Uma tarefa por agente. Entrada e saída definidas na spec; validar a saída contra o schema.
- O prompt fica em `prompt.md`, nunca embutido no código. Toda mudança de prompt sobe a versão e entra no CHANGELOG.
- Toda execução passa por `core/telemetry.py::track_run`.
- Nunca colocar chaves no código. Usar variáveis de ambiente (.env, ignorado pelo Git).
- Modelo e preços ficam em `core/config.py`.
- Antes de pedir para commitar, rodar os testes do agente e chamar o subagente `revisor-de-agente`.
- Ao terminar, atualizar `registry/agents.md`.
- Responder em português do Brasil.
