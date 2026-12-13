# Achados e decisões — agentes

> O Claude registra aqui o que encontrou durante as etapas de código. O painel guarda as decisões de plano; este arquivo guarda as de implementação.

## Achados em aberto
| # | Etapa | Problema | Causa | Correção planejada | Status |
|---|---|---|---|---|---|
| — | | | | | |

## Decisões tomadas
| # | Data | Decisão | Motivo | Alternativa descartada |
|---|---|---|---|---|
| D1 | 12/12/2026 | RLS ligado em `agent_runs`; agentes e dashboard usam a chave publishable/anon, com permissão só de inserir e ler | Permissão mínima; tudo roda local | Chave secret (ignora o RLS, poder demais) |
| D2 | 12/12/2026 | `python-dotenv` carrega o `.env` em `core/` e no dashboard | Evita exportar variáveis à mão a cada terminal | `export` manual |
| D3 | 12/12/2026 | Preços em `core/config.py` ficam zerados até conferir a documentação (resolvido na E2 do temas-ebook: preenchidos em 12/12/2026, conferidos na página oficial) | Regra do processo (seção 9) | Fixar preços de memória |
| D4 | 12/12/2026 | `core/smoke.py` grava uma execução de teste sem chamar a Anthropic | Validar a telemetria com custo zero | Agente de exemplo chamando o modelo |
| D5 | 12/12/2026 | Streamlit escuta só em `localhost` (`.streamlit/config.toml`) | Firewall do Windows pediu acesso à rede pública; o dashboard é só local | Liberar no firewall |
| D6 | 12/12/2026 | temas-ebook usa saída estruturada (`output_config.format`) e valida no código as regras que o schema não aceita (5 itens, sem repetição) | JSON garantido; a API não aceita limite de tamanho de array | Só pedir JSON no prompt |
| D7 | 12/12/2026 | Testes dos agentes ficam em `agents/<nome>/tests/` e o `pytest.ini` procura em `tests` e `agents` | Convenção de pastas do processo | Testes dos agentes em `tests/` da raiz |
| D8 | 12/12/2026 | Comandos no PC sempre com o venv ativo | O `pip` do Python global (Microsoft Store) quebrou ao instalar `anthropic` por caminho longo no Windows | Habilitar caminhos longos no Windows |
| D9 | 12/12/2026 | temas-ebook v1.0 roda no Haiku 5.5 | Passou no critério (5/5 casos com nota ≥ 4, média 4,3) a US$ 0,0005 por execução, ~20x menos que o Sonnet (média 4,6) | Sonnet 5.5, fica como primeira alavanca se a qualidade cair na E3 |
| D10 | 13/12/2026 | temas-ebook v1.0.1 pede a nota antes de gravar a linha (nota e entrada no mesmo insert) | Evita dar UPDATE à chave anon: o RLS segue só insert + select | Policy de UPDATE para anon ou script `core/nota.py <id> <nota>` |

## Limitações conhecidas (com teste que documenta)
- A chave publishable/anon também lê `agent_runs`: quem tiver a chave lê a telemetria. Aceito porque roda local e não há dado sensível na tabela.
