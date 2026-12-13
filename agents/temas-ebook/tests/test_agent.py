"""Testes offline do temas-ebook: cliente Anthropic e Supabase falsos, custo zero."""
import importlib
import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from core import telemetry

agent = importlib.import_module("agents.temas-ebook.agent")

ENTRADA = {"publico_alvo": "mães que trabalham fora", "profundidade": "iniciante", "assunto": "finanças pessoais"}


def tema(i, titulo=None):
    return {"titulo": titulo or f"Tema {i}", "subtitulo": "promessa", "dor": "dor", "por_que_vende": "motivo"}


def saida(n=5):
    return {"temas": [tema(i) for i in range(1, n + 1)]}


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

def test_saida_valida_passa():
    assert agent.validar_saida(saida()) == saida()


@pytest.mark.parametrize("n", [0, 4, 6])
def test_saida_sem_exatamente_5_temas_falha(n):
    with pytest.raises(ValueError, match="exatamente 5"):
        agent.validar_saida(saida(n))


def test_titulo_repetido_falha_mesmo_com_caixa_e_espacos_diferentes():
    s = saida()
    s["temas"][4]["titulo"] = "  tema   1 "
    with pytest.raises(ValueError, match="repetido"):
        agent.validar_saida(s)


@pytest.mark.parametrize("campo", agent.CAMPOS)
def test_campo_vazio_falha(campo):
    s = saida()
    s["temas"][2][campo] = "  "
    with pytest.raises(ValueError, match=campo):
        agent.validar_saida(s)


# --- validação da entrada ---

def test_entrada_sem_assunto_nao_manda_assunto():
    assert agent.validar_entrada({"publico_alvo": "x", "profundidade": "avancado", "assunto": " "}) == {
        "publico_alvo": "x", "profundidade": "avancado"}


@pytest.mark.parametrize("entrada", [
    {"profundidade": "iniciante"},
    {"publico_alvo": "x", "profundidade": "expert"},
    {"publico_alvo": "x"},
])
def test_entrada_invalida_falha_antes_de_chamar_o_modelo(entrada, monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    with pytest.raises(ValueError, match="entrada"):
        agent.run(entrada)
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
    assert (linha["agent"], linha["version"], linha["model"], linha["status"]) == ("temas-ebook", "1.0.1", "haiku", "ok")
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


def test_assunto_vazio_nao_vai_na_mensagem_do_modelo(monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    agent.run({"publico_alvo": "x", "profundidade": "avancado", "assunto": ""})
    assert json.loads(c.chamadas[0]["messages"][0]["content"]) == {"publico_alvo": "x", "profundidade": "avancado"}


# --- casos e CLI ---

def test_cases_yaml_tem_os_5_casos_da_spec_com_entrada_valida():
    casos = agent.carregar_casos()
    assert [c["id"] for c in casos] == [1, 2, 3, 4, 5]
    for c in casos:
        agent.validar_entrada(c["entrada"])


def test_rodar_casos_continua_depois_de_um_erro_e_mede_custo(monkeypatch, db):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    casos = agent.carregar_casos()[:2] + [{"id": 9, "entrada": {"publico_alvo": ""}}]
    res = agent.rodar_casos(casos, "sonnet")
    assert [r["ok"] for r in res] == [True, True, False]
    assert res[0]["cost_usd"] == pytest.approx(0.022)
    assert "cost_usd" not in res[2]


def test_cli_casos_grava_arquivo_de_saidas(monkeypatch, db, tmp_path, capsys):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    monkeypatch.setattr(agent, "AQUI", tmp_path)
    (tmp_path / "tests").mkdir()
    agent.main(["--casos"])
    out = capsys.readouterr().out
    assert "Aprovados no automático: 5/5" in out
    assert "Custo médio: US$ 0.0011" in out
    assert len(list((tmp_path / "tests").glob("saidas-haiku-*.md"))) == 1


# --- v1.0.1: entrada real, notes e nota na mesma linha ---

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


def test_rodar_casos_marca_origem_do_caso(monkeypatch, db):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    agent.rodar_casos(agent.carregar_casos()[2:3], "haiku")
    assert json.loads(db.inserted[0][1]["notes"])["origem"] == "caso 3"


def test_nota_vai_na_mesma_linha_e_duracao_nao_conta_a_espera(monkeypatch, db):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    marcas = [100.0, 100.5, 102.0]  # track_run começa, run começa, fim do modelo; depois disso, espera longa
    monkeypatch.setattr(agent.time, "time", lambda: marcas.pop(0) if marcas else 900.0)
    agent.run(ENTRADA, avaliar=lambda s: 4)
    assert len(db.inserted) == 1
    linha = db.inserted[0][1]
    assert linha["quality_score"] == 4 and linha["duration_ms"] == 1500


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
    codigo = agent.main(["--publico", "mães que trabalham fora", "--profundidade", "iniciante",
                         "--assunto", "finanças pessoais"])
    assert codigo == 0
    assert json.loads(c.chamadas[0]["messages"][0]["content"]) == ENTRADA
    linha = db.inserted[0][1]
    assert linha["quality_score"] == 5 and json.loads(linha["notes"])["entrada"] == ENTRADA
    out = capsys.readouterr().out
    assert "1. Tema 1 - promessa" in out and "Execução concluída" in out


def test_cli_entrada_real_com_erro_nao_pede_nota(monkeypatch, db, capsys):
    usar_cliente(monkeypatch, texto=json.dumps(saida(4)))
    monkeypatch.setattr("builtins.input", lambda _: pytest.fail("não deveria pedir nota"))
    assert agent.main(["--publico", "x", "--profundidade", "avancado"]) == 1
    assert "ERRO: ValueError" in capsys.readouterr().out
    assert db.inserted[0][1]["status"] == "error"


@pytest.mark.parametrize("argv", [
    ["--publico", "x"],
    ["--publico", "  ", "--profundidade", "iniciante"],
    ["--publico", "x", "--profundidade", "expert"],
    ["--profundidade", "iniciante"],
    ["--publico", "x", "--profundidade", "iniciante", "--casos"],
    ["--publico", "x", "--profundidade", "iniciante", "--caso", "2"],
])
def test_cli_entrada_invalida_falha_sem_chamar_modelo(argv, monkeypatch, db):
    c = usar_cliente(monkeypatch, texto=json.dumps(saida()))
    with pytest.raises(SystemExit) as e:
        agent.main(argv)
    assert e.value.code == 2 and c.chamadas == [] and db.inserted == []


def test_falha_ao_pedir_nota_nao_invalida_saida(monkeypatch, db, capsys):
    usar_cliente(monkeypatch, texto=json.dumps(saida()))
    monkeypatch.setattr(agent, "pedir_nota", lambda: 1 / 0)
    assert agent.main(["--publico", "x", "--profundidade", "avancado"]) == 0
    linha = db.inserted[0][1]
    assert linha["status"] == "ok" and linha["quality_score"] is None
