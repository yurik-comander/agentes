"""Relatório de desempenho de um agente a partir da view agent_summary.

Uso: python -m core.report <agente>
Grava reports/<agente>-AAAA-MM-DD.md (uma seção por versão).
"""
import argparse
import os
import pathlib
from datetime import date

from dotenv import load_dotenv

REPORTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "reports"

CAMPOS = [
    ("runs", "Execuções"),
    ("error_pct", "Taxa de erro (%)"),
    ("avg_cost_usd", "Custo médio/execução (US$)"),
    ("total_cost_usd", "Custo total (US$)"),
    ("p50_ms", "Latência p50 (ms)"),
    ("p95_ms", "Latência p95 (ms)"),
    ("avg_quality", "Qualidade média (1-5)"),
]


def _fmt(valor) -> str:
    return "—" if valor is None else str(valor)


def _versao_key(v: str):
    return [int(p) if p.isdigit() else p for p in str(v).split(".")]


def build_report(agent: str, rows: list[dict], dia: date) -> str:
    linhas = [f"# Relatório — {agent} — {dia.isoformat()}", "", "> Fonte: view `agent_summary` do Supabase.", ""]
    if not rows:
        linhas.append("Nenhuma execução registrada para este agente.")
        return "\n".join(linhas) + "\n"
    for row in sorted(rows, key=lambda r: _versao_key(r["version"])):
        linhas += [f"## Versão {row['version']}", "", "| Métrica | Valor |", "|---|---|"]
        linhas += [f"| {rotulo} | {_fmt(row.get(campo))} |" for campo, rotulo in CAMPOS]
        linhas.append("")
    return "\n".join(linhas)


def fetch_summary(db, agent: str) -> list[dict]:
    return db.table("agent_summary").select("*").eq("agent", agent).execute().data


def write_report(db, agent: str, dia: date | None = None, out_dir: pathlib.Path = REPORTS_DIR) -> pathlib.Path:
    dia = dia or date.today()
    out_dir.mkdir(parents=True, exist_ok=True)
    caminho = out_dir / f"{agent}-{dia.isoformat()}.md"
    caminho.write_text(build_report(agent, fetch_summary(db, agent), dia), encoding="utf-8")
    return caminho


def main() -> None:
    parser = argparse.ArgumentParser(description="Gera reports/<agente>-AAAA-MM-DD.md a partir do Supabase.")
    parser.add_argument("agente")
    args = parser.parse_args()

    load_dotenv()
    from supabase import create_client

    db = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
    print(f"Relatório gravado em {write_report(db, args.agente)}")


if __name__ == "__main__":
    main()
