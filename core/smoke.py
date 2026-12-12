"""Teste de fumaça da telemetria: grava 1 execução em agent_runs sem chamar a Anthropic (custo zero).

Uso: python -m core.smoke
"""
from core.telemetry import track_run


def main() -> None:
    with track_run("smoke-test", "0.0", "nenhum") as run:
        run.notes = "execução de teste do setup agentes-base (E1)"
    print("Execução de teste enviada. Confira a tabela agent_runs no Supabase (agent = smoke-test).")


if __name__ == "__main__":
    main()
