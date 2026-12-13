import os
import time
import traceback
from contextlib import contextmanager
from datetime import datetime, timezone

from dotenv import load_dotenv
from supabase import create_client  # pip install supabase

load_dotenv()  # lê o .env da raiz, se existir; variáveis já exportadas têm prioridade

_client = None

def _db():
    global _client
    if _client is None:
        _client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
    return _client


@contextmanager
def track_run(agent: str, version: str, model: str):
    """Uso:
        with track_run("resumidor", "1.0", "haiku") as run:
            ...                       # chame o modelo
            run.tokens_in, run.tokens_out = u.input_tokens, u.output_tokens
            run.cost_usd = cost_usd("haiku", run.tokens_in, run.tokens_out)
    """
    class Run:
        tokens_in = 0
        tokens_out = 0
        cost_usd = 0.0
        quality_score = None   # nota 1-5: na hora (CLI) ou depois, na revisão
        notes = None
        duration_ms = None     # opcional: o agente define para não contar espera humana

    run = Run()
    started = time.time()
    status, error = "ok", None
    try:
        yield run
    except Exception:
        status, error = "error", traceback.format_exc()[-2000:]
        raise
    finally:
        try:
            _db().table("agent_runs").insert({
                "agent": agent,
                "version": version,
                "model": model,
                "status": status,
                "error": error,
                "duration_ms": run.duration_ms if run.duration_ms is not None
                else int((time.time() - started) * 1000),
                "tokens_in": run.tokens_in,
                "tokens_out": run.tokens_out,
                "cost_usd": run.cost_usd,
                "quality_score": run.quality_score,
                "notes": run.notes,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }).execute()
        except Exception as e:  # telemetria nunca derruba o agente
            print(f"[telemetry] falha ao gravar: {e}")
