import pytest

from core import telemetry


@pytest.fixture
def db(fake_db, monkeypatch):
    d = fake_db()
    monkeypatch.setattr(telemetry, "_client", d)
    return d


def test_execucao_ok_grava_linha(db):
    with telemetry.track_run("t", "1.0", "haiku") as run:
        run.tokens_in, run.tokens_out, run.cost_usd = 10, 5, 0.001
    tabela, linha = db.inserted[0]
    assert tabela == "agent_runs"
    assert linha["status"] == "ok" and linha["error"] is None
    assert (linha["tokens_in"], linha["tokens_out"], linha["cost_usd"]) == (10, 5, 0.001)


def test_erro_grava_status_error_e_repassa_excecao(db):
    with pytest.raises(ValueError):
        with telemetry.track_run("t", "1.0", "haiku"):
            raise ValueError("falhou")
    linha = db.inserted[0][1]
    assert linha["status"] == "error" and "ValueError" in linha["error"]


def test_falha_do_supabase_nao_derruba_agente(fake_db, monkeypatch, capsys):
    monkeypatch.setattr(telemetry, "_client", fake_db(fail=True))
    with telemetry.track_run("t", "1.0", "haiku"):
        pass
    assert "[telemetry] falha ao gravar" in capsys.readouterr().out


def test_smoke_grava_execucao_de_teste(db):
    from core import smoke

    smoke.main()
    linha = db.inserted[0][1]
    assert linha["agent"] == "smoke-test" and linha["cost_usd"] == 0.0


def test_duration_ms_definido_pelo_agente_prevalece(db):
    with telemetry.track_run("t", "1.0", "haiku") as run:
        run.duration_ms = 1234
    assert db.inserted[0][1]["duration_ms"] == 1234
