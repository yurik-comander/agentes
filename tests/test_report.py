from datetime import date

from core import report

LINHA = {"agent": "resumidor", "version": "1.0", "runs": 3, "error_pct": 0.0, "avg_cost_usd": 0.001,
         "total_cost_usd": 0.003, "p50_ms": 800, "p95_ms": 1200, "avg_quality": None}


def test_grava_arquivo_com_nome_e_metricas(fake_db, tmp_path):
    outro = {**LINHA, "agent": "outro", "runs": 99}
    db = fake_db(rows={"agent_summary": [LINHA, outro]})
    caminho = report.write_report(db, "resumidor", date(2026, 12, 12), out_dir=tmp_path)
    texto = caminho.read_text(encoding="utf-8")
    assert caminho.name == "resumidor-2026-12-12.md"
    assert "| Execuções | 3 |" in texto
    assert "| Qualidade média (1-5) | — |" in texto
    assert "99" not in texto  # só o agente pedido


def test_versoes_em_ordem_numerica():
    rows = [{**LINHA, "version": "1.10"}, {**LINHA, "version": "1.2"}]
    texto = report.build_report("resumidor", rows, date(2026, 12, 12))
    assert texto.index("Versão 1.2") < texto.index("Versão 1.10")


def test_sem_execucoes():
    assert "Nenhuma execução registrada" in report.build_report("x", [], date(2026, 12, 12))
