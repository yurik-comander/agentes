# Preços em US$ por milhão de tokens. CONFIRA os valores atuais na página de preços da Anthropic
# e ajuste aqui — o dashboard calcula custo a partir desta tabela.
MODELS = {
    "haiku":  {"id": "claude-haiku-5-5",  "in": 0.0, "out": 0.0},
    "sonnet": {"id": "claude-sonnet-5-5", "in": 0.0, "out": 0.0},
    "opus":   {"id": "claude-opus-5-5",   "in": 0.0, "out": 0.0},
}

def cost_usd(model_key: str, tokens_in: int, tokens_out: int) -> float:
    m = MODELS[model_key]
    return (tokens_in * m["in"] + tokens_out * m["out"]) / 1_000_000
