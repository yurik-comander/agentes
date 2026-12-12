# Base: diretrizes/agentes/agent-simples.py v1.0
"""Agente temas-ebook: sugere 5 temas de e-book vendáveis (spec v1.0).

Uso (na raiz do repo):
    python -m agents.temas-ebook.agent                     # caso 1 do cases.yaml
    python -m agents.temas-ebook.agent --caso 3
    python -m agents.temas-ebook.agent --casos             # os 5 casos + resumo
    python -m agents.temas-ebook.agent --casos --modelo haiku
"""
import argparse
import json
import pathlib
import time
from datetime import datetime

import anthropic  # pip install anthropic
import yaml  # pip install pyyaml

from core.config import MODELS, cost_usd
from core.telemetry import track_run

AGENT = "temas-ebook"
VERSION = "1.0"
MODEL_KEY = "haiku"  # passou no critério da spec na E2 (ver CHANGELOG)
EFFORT = "low"
MAX_TOKENS = 4000
CUSTO_ALVO_USD = 0.03
LATENCIA_ALVO_S = 30

AQUI = pathlib.Path(__file__).parent
PROMPT = (AQUI / "prompt.md").read_text(encoding="utf-8")
CASOS = AQUI / "tests" / "cases.yaml"
PROFUNDIDADES = ("iniciante", "intermediario", "avancado")
CAMPOS = ("titulo", "subtitulo", "dor", "por_que_vende")

# Saída estruturada garante o formato do JSON. A API não aceita limites de
# tamanho de array, então "exatamente 5" e "sem repetição" ficam em validar_saida.
SCHEMA = {
    "type": "object",
    "properties": {
        "temas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {c: {"type": "string"} for c in CAMPOS},
                "required": list(CAMPOS),
                "additionalProperties": False,
            },
        }
    },
    "required": ["temas"],
    "additionalProperties": False,
}

_client = None
ULTIMO_USO = {}  # uso da última chamada, para o resumo dos casos


def _anthropic():
    global _client
    if _client is None:
        # lê ANTHROPIC_API_KEY do ambiente (.env via core.telemetry); timeout no alvo de latência da spec
        _client = anthropic.Anthropic(timeout=LATENCIA_ALVO_S, max_retries=1)
    return _client


def validar_entrada(entrada: dict) -> dict:
    if not isinstance(entrada, dict):
        raise ValueError("entrada: esperado um objeto JSON")
    publico = str(entrada.get("publico_alvo") or "").strip()
    profundidade = str(entrada.get("profundidade") or "").strip()
    assunto = str(entrada.get("assunto") or "").strip()
    if not publico:
        raise ValueError("entrada: publico_alvo é obrigatório")
    if profundidade not in PROFUNDIDADES:
        raise ValueError(f"entrada: profundidade deve ser uma de {PROFUNDIDADES}")
    limpa = {"publico_alvo": publico, "profundidade": profundidade}
    if assunto:
        limpa["assunto"] = assunto
    return limpa


def validar_saida(saida: dict) -> dict:
    temas = saida.get("temas") if isinstance(saida, dict) else None
    if not isinstance(temas, list) or len(temas) != 5:
        n = len(temas) if isinstance(temas, list) else "nenhum"
        raise ValueError(f"saída: esperados exatamente 5 temas, vieram {n}")
    titulos = set()
    for i, tema in enumerate(temas, 1):
        if not isinstance(tema, dict):
            raise ValueError(f"saída: tema {i} não é um objeto")
        for campo in CAMPOS:
            if not isinstance(tema.get(campo), str) or not tema[campo].strip():
                raise ValueError(f"saída: tema {i} sem '{campo}'")
        chave = " ".join(tema["titulo"].lower().split())
        if chave in titulos:
            raise ValueError(f"saída: título repetido: {tema['titulo']}")
        titulos.add(chave)
    return saida


def run(entrada: dict, model_key: str = MODEL_KEY) -> dict:
    entrada = validar_entrada(entrada)
    with track_run(AGENT, VERSION, model_key) as r:
        resp = _anthropic().messages.create(
            model=MODELS[model_key]["id"],
            max_tokens=MAX_TOKENS,
            system=PROMPT,
            output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}},
            messages=[{"role": "user", "content": json.dumps(entrada, ensure_ascii=False)}],
        )
        r.tokens_in = resp.usage.input_tokens
        r.tokens_out = resp.usage.output_tokens
        r.cost_usd = cost_usd(model_key, r.tokens_in, r.tokens_out)
        ULTIMO_USO.update(tokens_in=r.tokens_in, tokens_out=r.tokens_out, cost_usd=r.cost_usd)

        if resp.stop_reason != "end_turn":
            raise RuntimeError(f"modelo parou com stop_reason={resp.stop_reason}")
        texto = next((b.text for b in resp.content if b.type == "text"), None)
        if texto is None:
            raise ValueError("saída: resposta sem bloco de texto")
        try:
            saida = json.loads(texto)
        except json.JSONDecodeError as e:
            raise ValueError(f"saída: JSON inválido ({e.msg})") from e
        return validar_saida(saida)


def carregar_casos() -> list[dict]:
    return yaml.safe_load(CASOS.read_text(encoding="utf-8"))


def rodar_casos(casos: list[dict], model_key: str) -> list[dict]:
    """Roda os casos um a um; erro num caso não interrompe os outros."""
    resultados = []
    for caso in casos:
        ULTIMO_USO.clear()
        inicio = time.time()
        res = {"id": caso["id"], "entrada": caso["entrada"], "esperado": caso.get("esperado", "")}
        try:
            res["saida"] = run(caso["entrada"], model_key)
            res["ok"] = True
        except Exception as e:  # noqa: BLE001 - o resumo mostra o erro do caso
            res["ok"], res["erro"] = False, f"{type(e).__name__}: {e}"
        res["segundos"] = round(time.time() - inicio, 1)
        res.update(ULTIMO_USO)
        resultados.append(res)
    return resultados


def _formatar(res: dict) -> str:
    linhas = [f"## Caso {res['id']}: {json.dumps(res['entrada'], ensure_ascii=False)}",
              f"Esperado: {res['esperado']}", f"Tempo: {res['segundos']} s · tokens {res.get('tokens_in', '?')} in / "
              f"{res.get('tokens_out', '?')} out · US$ {res.get('cost_usd', 0):.4f}", ""]
    if not res["ok"]:
        return "\n".join(linhas + [f"ERRO: {res['erro']}", ""])
    for i, t in enumerate(res["saida"]["temas"], 1):
        linhas += [f"{i}. {t['titulo']} - {t['subtitulo']}",
                   f"   Dor: {t['dor']}", f"   Por que vende: {t['por_que_vende']}"]
    return "\n".join(linhas + ["", "Nota (1-5): ___", ""])


def main(argv=None):
    p = argparse.ArgumentParser(description="Agente temas-ebook")
    p.add_argument("--modelo", default=MODEL_KEY, choices=sorted(MODELS))
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--caso", type=int, default=1, help="roda um caso do cases.yaml")
    grupo.add_argument("--casos", action="store_true", help="roda todos os casos e mostra o resumo")
    args = p.parse_args(argv)

    casos = carregar_casos()
    if not args.casos:
        casos = [c for c in casos if c["id"] == args.caso]
        if not casos:
            p.error(f"caso {args.caso} não existe no cases.yaml")

    resultados = rodar_casos(casos, args.modelo)
    texto = "\n".join(_formatar(r) for r in resultados)
    print(texto)

    if args.casos:
        arquivo = AQUI / "tests" / f"saidas-{args.modelo}-{datetime.now():%Y%m%d-%H%M}.md"
        arquivo.write_text(f"# Saídas temas-ebook v{VERSION} · {args.modelo}\n\n{texto}", encoding="utf-8")
        ok = sum(r["ok"] for r in resultados)
        tempos = [r["segundos"] for r in resultados]
        print(f"Aprovados no automático: {ok}/{len(resultados)}")
        print(f"Tempo máximo: {max(tempos)} s (alvo {LATENCIA_ALVO_S} s)")
        custos = [r["cost_usd"] for r in resultados if "cost_usd" in r]
        if custos:
            print(f"Custo médio: US$ {sum(custos) / len(custos):.4f} · máximo: US$ {max(custos):.4f} "
                  f"(alvo US$ {CUSTO_ALVO_USD})")
        print(f"Saídas para dar nota: {arquivo}")


if __name__ == "__main__":
    main()
