"""Testes offline do sumario-ebook: cliente Anthropic e Supabase falsos, custo zero."""
import importlib
import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from core import telemetry

agent = importlib.import_module("agents.sumario-ebook.agent")

ENTRADA = {"titulo": "Orçamento em 15 Minutos", "subtitulo": "Organize o dinheiro da casa sem planilha complicada",
           "publico_alvo": "mães que trabalham fora", "profundidade": "iniciante"}
CLI_REAL = ["--titulo", ENTRADA["titulo"], "--subtitulo", ENTRADA["subtitulo"],
            "--publico", ENTRADA["publico_alvo"], "--profundidade", ENTRADA["profundidade"]]


def capitulo(i, titulo=None, topicos=3):
    return {"numero": i, "titulo": titulo or f"Capítulo {i}", "objetivo": "objetivo",
            "topicos": [f"tópico {j}" for j in range(1, topicos + 1)]}


def saida(n=6):
    return {"capitulos": [capitulo(i) for i in range(1, n + 1)]}


class FakeDB:
    def __init__(self):
        self.inserted = []

    def table(self, nome):
        db = self

        class Q:
            def insert(self, row):
                db.inserted.append((nome, row))
                return self

            def execute(self):
                return None

        return Q()


class FakeAnthropic:
    """Devolve uma resposta pronta e guarda os argumentos da chamada."""

    def __init__(self, texto, stop_reason="end_turn", tokens=(1000, 2000)):
        self.chamadas = []
        resp = SimpleNamespace(
            stop_reason=stop_reason,
            usage=SimpleNamespace(input_tokens=tokens[0], output_tokens=tokens[1]),
            content=[SimpleNamespace(type="thinking", thinking="")]
            + ([SimpleNamespace(type="text", text=texto)] if texto is not None else []),
        )
        self.messages = SimpleNamespace(create=lambda **kw: self.chamadas.append(kw) or resp)


@pytest.fixture
def db(monkeypatch):
    d = FakeDB()
    monkeypatch.setattr(telemetry, "_client", d)
    return d


def usar_cliente(monkeypatch, **kw):
    c = FakeAnthropic(**kw)
    monkeypatch.setattr(agent, "_client", c)
    return c


# --- validação da saída (critério automático da spec) ---

@pytest.mark.parametrize("n", [5, 7, 10])
def test_saida_com_5_a_10_capitulos_passa(n):
    assert agent.validar_saida(saida(n)) == saida(n)


@pytest.mark.parametrize("n", [0, 4, 11])
def test_saida_fora_de_5_a_10_capitulos_falha(n):
    with pytest.raises(ValueError, match="de 5 a 10 capítulos"):
        agent.validar_saida(saida(n))


@pytest.mark.parametrize("s", [{}, {"capitulos": "x"}, []])
def test_saida_sem_lista_de_capitulos_falha(s):
    with pytest.raises(ValueError, match="nenhum"):
        agent.validar_saida(s)


@pytest.mark.parametrize("numeros", [[2, 1, 3, 4, 5], [1, 2, 3, 4, 6], [0, 1, 2, 3, 4], [1, 2, 2, 4, 5]])
def test_numeracao_fora_de_1_a_n_em_ordem_falha(numeros):
    s = saida(5)
    for cap, n in zip(s["capitulos"], numeros):
        cap["numero"] = n
    with pytest.raises(ValueError, match="numero"):
        agent.validar_saida(s)


@pytest.mark.parametrize("numero", [True, "1", 1.5])
def test_numero_que_nao_e_inteiro_falha(numero):
    s = saida(5)
    s["capitulos"][0]["numero"] = numero
    with pytest.raises(ValueError, match="numero"):
        agent.validar_saida(s)


@pytest.mark.parametrize("n", [3, 5])
def test_3_a_5_topicos_passa(n):
    s = saida(5)
    s["capitulos"][1] = capitulo(2, topicos=n)
    agent.validar_saida(s)


@pytest.mark.parametrize("n", [0, 2, 6])
def test_topicos_fora_de_3_a_5_falha(n):
    s = saida(5)
    s["capitulos"][1] = capitulo(2, topicos=n)
    with pytest.raises(ValueError, match="topicos"):
        agent.validar_saida(s)


@pytest.mark.parametrize("ruim", ["  ", "", None])
def test_topico_vazio_falha(ruim):
    s = saida(5)
    s["capitulos"][3]["topicos"][1] = ruim
    with pytest.raises(ValueError, match="topicos"):
        agent.validar_saida(s)


def test_titulo_repetido_falha_mesmo_com_caixa_e_espacos_diferentes():
    s = saida(5)
    s["capitulos"][4]["titulo"] = "  capítulo   1 "
    with pytest.raises(ValueError, match="repetido"):
        agent.validar_saida(s)


@pytest.mark.parametrize("campo", agent.CAMPOS_TEXTO)
def test_campo_vazio_falha(campo):
    s = saida(5)
    s["capitulos"][2][campo] = "  "
    with pytest.raises(ValueError, match=campo):
        agent.validar_saida(s)


# --- validação da entrada ---

def test_entrada_valida_tira_espacos_e_ignora_campos_extras():
    sujo = {**{k: f"  {v} " for k, v in ENTRADA.items()}, "extra": "x"}
    assert agent.validar_entrada(sujo) == ENTRADA


@pytest.mark.parametrize("faltando", ["titulo", "subtitulo", "publico_alvo", "profundidade"])
def test_entrada_sem_campo_obrigatorio_falha_antes_de_chamar_o_modelo(faltando, monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    entrada = {k: v for k, v in ENTRADA.items() if k != faltando}
    with pytest.raises(ValueError, match=f"entrada: {faltando}"):
        agent.run(entrada)
    assert c.chamadas == [] and db.inserted == []


def test_profundidade_invalida_falha(monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    with pytest.raises(ValueError, match="profundidade"):
        agent.run({**ENTRADA, "profundidade": "expert"})
    assert c.chamadas == [] and db.inserted == []


# --- run(): chamada, telemetria e custo ---

def test_run_ok_chama_modelo_certo_e_grava_telemetria(monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida(), ensure_ascii=False))
    assert agent.run(ENTRADA) == saida()

    kw = c.chamadas[0]
    assert kw["model"] == "claude-haiku-5-5"
    assert kw["system"] == agent.PROMPT
    assert kw["output_config"]["effort"] == "low"
    assert kw["output_config"]["format"]["schema"] == agent.SCHEMA
    assert json.loads(kw["messages"][0]["content"]) == ENTRADA

    tabela, linha = db.inserted[0]
    assert tabela == "agent_runs"
    assert (linha["agent"], linha["version"], linha["model"], linha["status"]) == ("sumario-ebook", "1.0", "haiku", "ok")
    # 1000 in x US$0,10/M + 2000 out x US$0,50/M = US$0,0011
    assert linha["cost_usd"] == pytest.approx(0.0011)


def test_run_sonnet_usa_id_e_preco_do_sonnet(monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    agent.run(ENTRADA, model_key="sonnet")
    assert c.chamadas[0]["model"] == "claude-sonnet-5-5"
    # 1000 in x US$2/M + 2000 out x US$10/M = US$0,022
    assert db.inserted[0][1]["cost_usd"] == pytest.approx(0.022)


def test_saida_invalida_do_modelo_vira_erro_na_telemetria(monkeypatch, db):
    usar_cliente(monkeypatch, texto=json.dumps(saida(4)))
    with pytest.raises(ValueError):
        agent.run(ENTRADA)
    linha = db.inserted[0][1]
    assert linha["status"] == "error" and linha["cost_usd"] > 0  # custo da chamada fica registrado


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_parada_anormal_vira_erro(stop, monkeypatch, db):
    usar_cliente(monkeypatch, texto="{", stop_reason=stop)
    with pytest.raises(RuntimeError, match=stop):
        agent.run(ENTRADA)
    assert db.inserted[0][1]["status"] == "error"


@pytest.mark.parametrize("texto, msg", [("não é json", "JSON inválido"), (None, "sem bloco de texto")])
def test_resposta_sem_json_vira_erro_claro(texto, msg, monkeypatch, db):
    usar_cliente(monkeypatch, texto=texto)
    with pytest.raises(ValueError, match=msg):
        agent.run(ENTRADA)
    assert db.inserted[0][1]["status"] == "error"


def test_erro_da_api_grava_error_e_repassa(monkeypatch, db):
    def falha(**_):
        raise anthropic.APITimeoutError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))

    monkeypatch.setattr(agent, "_client", SimpleNamespace(messages=SimpleNamespace(create=falha)))
    with pytest.raises(anthropic.APITimeoutError):
        agent.run(ENTRADA)
    linha = db.inserted[0][1]
    assert linha["status"] == "error" and "APITimeoutError" in linha["error"]


def test_run_grava_entrada_em_notes(monkeypatch, db):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    agent.run(ENTRADA)
    linha = db.inserted[0][1]
    assert json.loads(linha["notes"]) == {"origem": "cli", "entrada": ENTRADA}
    assert linha["quality_score"] is None


def test_erro_tambem_grava_entrada_em_notes(monkeypatch, db):
    usar_cliente(monkeypatch, texto="não é json")
    with pytest.raises(ValueError):
        agent.run(ENTRADA)
    linha = db.inserted[0][1]
    assert linha["status"] == "error" and json.loads(linha["notes"])["entrada"] == ENTRADA


def test_nota_vai_na_mesma_linha_e_duracao_nao_conta_a_espera(monkeypatch, db):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    marcas = [100.0, 100.5, 102.0]  # track_run começa, run começa, fim do modelo; depois disso, espera longa
    monkeypatch.setattr(agent.time, "time", lambda: marcas.pop(0) if marcas else 900.0)
    agent.run(ENTRADA, avaliar=lambda s: 4)
    assert len(db.inserted) == 1
    linha = db.inserted[0][1]
    assert linha["quality_score"] == 4 and linha["duration_ms"] == 1500


# --- casos e CLI ---

def test_cases_yaml_tem_os_5_casos_da_spec_com_entrada_valida():
    casos = agent.carregar_casos()
    assert [c["id"] for c in casos] == [1, 2, 3, 4, 5]
    for c in casos:
        agent.validar_entrada(c["entrada"])
    assert casos[0]["entrada"] == ENTRADA


def test_rodar_casos_continua_depois_de_um_erro_e_mede_custo(monkeypatch, db):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    casos = agent.carregar_casos()[:2] + [{"id": 9, "entrada": {"titulo": ""}}]
    res = agent.rodar_casos(casos, "sonnet")
    assert [r["ok"] for r in res] == [True, True, False]
    assert res[0]["cost_usd"] == pytest.approx(0.022)
    assert "cost_usd" not in res[2]
    assert json.loads(db.inserted[1][1]["notes"])["origem"] == "caso 2"


def test_cli_casos_grava_arquivo_de_saidas(monkeypatch, db, tmp_path, capsys):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    monkeypatch.setattr(agent, "AQUI", tmp_path)
    (tmp_path / "tests").mkdir()
    agent.main(["--casos"])
    out = capsys.readouterr().out
    assert "Aprovados no automático: 5/5" in out
    assert "Custo médio: US$ 0.0011" in out
    arquivos = list((tmp_path / "tests").glob("saidas-haiku-*.md"))
    assert len(arquivos) == 1
    texto = arquivos[0].read_text(encoding="utf-8")
    assert "6 capítulos" in texto and "   - tópico 1" in texto and "Nota (1-5): ___" in texto


@pytest.mark.parametrize("respostas, nota", [
    (["4"], 4), ([""], None), (["0", "6", "4,5", "x", "5"], 5), ([EOFError], None), ([KeyboardInterrupt], None),
])
def test_pedir_nota(respostas, nota, capsys):
    fila = iter(respostas)

    def ler(_):
        r = next(fila)
        if isinstance(r, type) and issubclass(r, BaseException):
            raise r
        return r

    assert agent.pedir_nota(ler) == nota


def test_cli_entrada_real_grava_entrada_e_nota(monkeypatch, db, capsys):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    monkeypatch.setattr("builtins.input", lambda _: "5")
    assert agent.main(CLI_REAL) == 0
    assert json.loads(c.chamadas[0]["messages"][0]["content"]) == ENTRADA
    linha = db.inserted[0][1]
    assert linha["quality_score"] == 5 and json.loads(linha["notes"])["entrada"] == ENTRADA
    out = capsys.readouterr().out
    assert "1. Capítulo 1" in out and "Execução concluída" in out


def test_cli_entrada_real_com_erro_nao_pede_nota(monkeypatch, db, capsys):
    usar_cliente(monkeypatch, texto=json.dumps(saida(4)))
    monkeypatch.setattr("builtins.input", lambda _: pytest.fail("não deveria pedir nota"))
    assert agent.main(CLI_REAL) == 1
    assert "ERRO: ValueError" in capsys.readouterr().out
    assert db.inserted[0][1]["status"] == "error"


@pytest.mark.parametrize("argv", [
    CLI_REAL[:6],                                    # sem --profundidade
    CLI_REAL[:2] + CLI_REAL[4:],                     # sem --subtitulo
    ["--titulo", "  "] + CLI_REAL[2:],               # título vazio
    CLI_REAL[:4] + ["--publico", " "] + CLI_REAL[6:],  # público vazio
    CLI_REAL[:6] + ["--profundidade", "expert"],
    ["--profundidade", "iniciante"],
    ["--publico", "x"],
    CLI_REAL + ["--casos"],
    CLI_REAL + ["--caso", "2"],
])
def test_cli_entrada_invalida_falha_sem_chamar_modelo(argv, monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    with pytest.raises(SystemExit) as e:
        agent.main(argv)
    assert e.value.code == 2 and c.chamadas == [] and db.inserted == []


def test_falha_ao_pedir_nota_nao_invalida_saida(monkeypatch, db, capsys):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    monkeypatch.setattr(agent, "pedir_nota", lambda: 1 / 0)
    assert agent.main(CLI_REAL) == 0
    linha = db.inserted[0][1]
    assert linha["status"] == "ok" and linha["quality_score"] is None


# --- revisor-de-agente: formatos errados dentro da lista ---

def test_capitulo_que_nao_e_objeto_falha():
    s = saida(5)
    s["capitulos"][2] = "capítulo 3"
    with pytest.raises(ValueError, match="não é um objeto"):
        agent.validar_saida(s)


@pytest.mark.parametrize("topicos", ["a, b, c", None, {"a": 1}])
def test_topicos_que_nao_e_lista_falha(topicos):
    s = saida(5)
    s["capitulos"][0]["topicos"] = topicos
    with pytest.raises(ValueError, match="nenhum topicos"):
        agent.validar_saida(s)
