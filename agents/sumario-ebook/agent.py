# Base: diretrizes/agentes/agent-simples.py v1.0 (estrutura do temas-ebook v1.0.1)
"""Agente sumario-ebook: monta o sumário com roteiro de um e-book (spec v1.0).

Uso (na raiz do repo):
    python -m agents.sumario-ebook.agent                     # caso 1 do cases.yaml
    python -m agents.sumario-ebook.agent --caso 3
    python -m agents.sumario-ebook.agent --casos             # os 5 casos + resumo
    python -m agents.sumario-ebook.agent --casos --modelo sonnet
    python -m agents.sumario-ebook.agent --titulo "Orçamento em 15 Minutos" \
        --subtitulo "Organize o dinheiro da casa sem planilha complicada" \
        --publico "mães que trabalham fora" --profundidade iniciante
        (entrada real: mostra o sumário, pede a nota 1-5 e grava tudo numa linha do Supabase)
"""
import argparse
import json
import pathlib
import sys
import time
from datetime import datetime

import anthropic  # pip install anthropic
import yaml  # pip install pyyaml

from core.config import MODELS, cost_usd
from core.telemetry import track_run

AGENT = "sumario-ebook"
VERSION = "1.0"
MODEL_KEY = "haiku"  # spec: Haiku 5.5; o Sonnet só fica se o Haiku não passar no critério (comparar na E2)
EFFORT = "low"
MAX_TOKENS = 4000
CUSTO_ALVO_USD = 0.03
LATENCIA_ALVO_S = 30
MIN_CAPITULOS, MAX_CAPITULOS = 5, 10
MIN_TOPICOS, MAX_TOPICOS = 3, 5

AQUI = pathlib.Path(__file__).parent
PROMPT = (AQUI / "prompt.md").read_text(encoding="utf-8")
CASOS = AQUI / "tests" / "cases.yaml"
PROFUNDIDADES = ("iniciante", "intermediario", "avancado")
ENTRADA_TEXTO = ("titulo", "subtitulo", "publico_alvo")
CAMPOS_TEXTO = ("titulo", "objetivo")

# Saída estruturada garante o formato do JSON. A API não aceita limites de tamanho
# de array, então 5-10 capítulos, 3-5 tópicos, numeração e repetição ficam em validar_saida.
SCHEMA = {
    "type": "object",
    "properties": {
        "capitulos": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "numero": {"type": "integer"},
                    "titulo": {"type": "string"},
                    "objetivo": {"type": "string"},
                    "topicos": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["numero", "titulo", "objetivo", "topicos"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["capitulos"],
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
    limpa = {}
    for campo in ENTRADA_TEXTO:
        valor = str(entrada.get(campo) or "").strip()
        if not valor:
            raise ValueError(f"entrada: {campo} é obrigatório")
        limpa[campo] = valor
    profundidade = str(entrada.get("profundidade") or "").strip()
    if profundidade not in PROFUNDIDADES:
        raise ValueError(f"entrada: profundidade deve ser uma de {PROFUNDIDADES}")
    limpa["profundidade"] = profundidade
    return limpa


def _texto_ok(valor) -> bool:
    return isinstance(valor, str) and bool(valor.strip())


def validar_saida(saida: dict) -> dict:
    caps = saida.get("capitulos") if isinstance(saida, dict) else None
    if not isinstance(caps, list) or not MIN_CAPITULOS <= len(caps) <= MAX_CAPITULOS:
        n = len(caps) if isinstance(caps, list) else "nenhum"
        raise ValueError(f"saída: esperados de {MIN_CAPITULOS} a {MAX_CAPITULOS} capítulos, vieram {n}")
    titulos = set()
    for i, cap in enumerate(caps, 1):
        if not isinstance(cap, dict):
            raise ValueError(f"saída: capítulo {i} não é um objeto")
        numero = cap.get("numero")
        if isinstance(numero, bool) or numero != i:
            raise ValueError(f"saída: capítulo {i} com numero {numero!r} (esperado {i}, em ordem)")
        for campo in CAMPOS_TEXTO:
            if not _texto_ok(cap.get(campo)):
                raise ValueError(f"saída: capítulo {i} sem '{campo}'")
        topicos = cap.get("topicos")
        if not isinstance(topicos, list) or not MIN_TOPICOS <= len(topicos) <= MAX_TOPICOS:
            n = len(topicos) if isinstance(topicos, list) else "nenhum"
            raise ValueError(f"saída: capítulo {i} com {n} topicos (esperados {MIN_TOPICOS} a {MAX_TOPICOS})")
        if not all(_texto_ok(t) for t in topicos):
            raise ValueError(f"saída: capítulo {i} com tópico vazio em 'topicos'")
        chave = " ".join(cap["titulo"].lower().split())
        if chave in titulos:
            raise ValueError(f"saída: título repetido: {cap['titulo']}")
        titulos.add(chave)
    return saida


def notas_da_execucao(entrada: dict, origem: str) -> str:
    """JSON curto para agent_runs.notes: identifica a linha no Supabase."""
    return json.dumps({"origem": origem, "entrada": entrada}, ensure_ascii=False)


def run(entrada: dict, model_key: str = MODEL_KEY, origem: str = "cli", avaliar=None) -> dict:
    """avaliar(saida) -> nota 1-5 ou None: chamado antes de gravar, para a nota ir na mesma linha."""
    entrada = validar_entrada(entrada)
    with track_run(AGENT, VERSION, model_key) as r:
        inicio = time.time()
        r.notes = notas_da_execucao(entrada, origem)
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
        validar_saida(saida)
        if avaliar is not None:
            r.duration_ms = int((time.time() - inicio) * 1000)  # sem o tempo de dar a nota
            r.quality_score = avaliar(saida)
        return saida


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
            res["saida"] = run(caso["entrada"], model_key, origem=f"caso {caso['id']}")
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
    return "\n".join(linhas + [_sumario(res["saida"]), "", "Nota (1-5): ___", ""])


def _sumario(saida: dict) -> str:
    linhas = [f"{len(saida['capitulos'])} capítulos"]
    for c in saida["capitulos"]:
        linhas += [f"{c['numero']}. {c['titulo']}", f"   Objetivo: {c['objetivo']}"]
        linhas += [f"   - {t}" for t in c["topicos"]]
    return "\n".join(linhas)


def pedir_nota(ler=None):
    """Nota inteira de 1 a 5; Enter (ou Ctrl+C) pula e a linha grava sem nota."""
    ler = ler or input
    while True:
        try:
            resposta = ler("Nota (1-5, Enter pula): ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if not resposta:
            return None
        if resposta in {"1", "2", "3", "4", "5"}:
            return int(resposta)
        print("Use um número inteiro de 1 a 5, ou Enter para pular.")


def _mostrar_e_avaliar(saida: dict):
    print(_sumario(saida))
    print()
    try:
        return pedir_nota()
    except Exception as e:  # noqa: BLE001 - falha ao pedir a nota não invalida uma saída boa
        print(f"Nota não registrada ({type(e).__name__}: {e})")
        return None


def rodar_entrada(entrada: dict, model_key: str) -> int:
    """Entrada real pela CLI: mostra o sumário, pede a nota e grava tudo numa linha."""
    ULTIMO_USO.clear()
    try:
        run(entrada, model_key, origem="cli", avaliar=_mostrar_e_avaliar)
    except Exception as e:  # noqa: BLE001 - erro já está na telemetria; aqui só mostra
        print(f"ERRO: {type(e).__name__}: {e}")
        return 1
    print(f"Execução concluída · tokens {ULTIMO_USO.get('tokens_in')} in / {ULTIMO_USO.get('tokens_out')} out "
          f"· US$ {ULTIMO_USO.get('cost_usd', 0):.4f}")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Agente sumario-ebook")
    p.add_argument("--modelo", default=MODEL_KEY, choices=sorted(MODELS))
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--caso", type=int, default=1, help="roda um caso do cases.yaml")
    grupo.add_argument("--casos", action="store_true", help="roda todos os casos e mostra o resumo")
    grupo.add_argument("--titulo", help="entrada real: título do e-book")
    p.add_argument("--subtitulo", help="entrada real (obrigatório com --titulo)")
    p.add_argument("--publico", help="entrada real (obrigatório com --titulo)")
    p.add_argument("--profundidade", choices=PROFUNDIDADES, help="entrada real (obrigatória com --titulo)")
    args = p.parse_args(argv)

    extras = {"--subtitulo": args.subtitulo, "--publico": args.publico, "--profundidade": args.profundidade}
    if args.titulo is None:
        if any(v is not None for v in extras.values()):
            p.error("--subtitulo, --publico e --profundidade só valem junto com --titulo")
    else:
        for nome, valor in {"--titulo": args.titulo, **extras}.items():
            if valor is None or not valor.strip():
                p.error(f"{nome} é obrigatório e não pode ser vazio na entrada real")
        entrada = {"titulo": args.titulo, "subtitulo": args.subtitulo,
                   "publico_alvo": args.publico, "profundidade": args.profundidade}
        return rodar_entrada(entrada, args.modelo)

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
        arquivo.write_text(f"# Saídas sumario-ebook v{VERSION} · {args.modelo}\n\n{texto}", encoding="utf-8")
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
    sys.exit(main())
