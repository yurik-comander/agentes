import os

import pandas as pd
import streamlit as st  # pip install streamlit pandas supabase
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

st.set_page_config(page_title="Agentes — Desempenho", layout="wide")
db = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

runs = pd.DataFrame(db.table("agent_runs").select("*").order("created_at", desc=True).limit(5000).execute().data)
if runs.empty:
    st.info("Nenhuma execução registrada ainda.")
    st.stop()

runs["created_at"] = pd.to_datetime(runs["created_at"])
agente = st.sidebar.selectbox("Agente", ["(todos)"] + sorted(runs["agent"].unique()))
if agente != "(todos)":
    runs = runs[runs["agent"] == agente]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Execuções", len(runs))
c2.metric("Taxa de erro", f"{100 * (runs['status'] == 'error').mean():.1f}%")
c3.metric("Custo médio", f"US$ {runs['cost_usd'].astype(float).mean():.4f}")
c4.metric("Qualidade média", f"{runs['quality_score'].mean():.2f}" if runs["quality_score"].notna().any() else "—")

st.subheader("Execuções por dia")
st.bar_chart(runs.set_index("created_at").resample("D").size())

st.subheader("Custo por dia (US$)")
st.line_chart(runs.set_index("created_at")["cost_usd"].astype(float).resample("D").sum())

st.subheader("Resumo por agente e versão")
st.dataframe(pd.DataFrame(db.table("agent_summary").select("*").execute().data), use_container_width=True)

st.subheader("Últimos erros")
st.dataframe(runs[runs["status"] == "error"][["created_at", "agent", "version", "error"]].head(20), use_container_width=True)
