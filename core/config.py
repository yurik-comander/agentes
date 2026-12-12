# Preços em US$ por milhão de tokens (entrada/saída), conferidos em 12/12/2026 em
# https://platform.claude.com/docs/en/about-claude/pricing. Haiku 5.5: preço de prompts até 100 mil tokens.
# Revise aqui quando os preços mudarem; o dashboard calcula o custo a partir desta tabela.
MODELS = {
    "haiku":  {"id": "claude-haiku-5-5",  "in": 0.10, "out": 0.50},
    "sonnet": {"id": "claude-sonnet-5-5", "in": 2.0, "out": 10.0},
    "opus":   {"id": "claude-opus-5-5",   "in": 4.0, "out": 20.0},
}

def cost_usd(model_key: str, tokens_in: int, tokens_out: int) -> float:
    m = MODELS[model_key]
    return (tokens_in * m["in"] + tokens_out * m["out"]) / 1_000_000
