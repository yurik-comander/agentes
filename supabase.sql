-- Base do repositório agentes · E1 (plano agentes-base)
-- Cole tudo no SQL Editor do Supabase e clique em Run. Pode rodar de novo sem quebrar.

create table if not exists public.agent_runs (
  id            bigint generated always as identity primary key,
  created_at    timestamptz not null default now(),
  agent         text not null,
  version       text not null,
  model         text,
  status        text not null check (status in ('ok','error')),
  error         text,
  duration_ms   integer,
  tokens_in     integer default 0,
  tokens_out    integer default 0,
  cost_usd      numeric(10,6) default 0,
  quality_score smallint check (quality_score between 1 and 5),
  notes         text
);

create index if not exists agent_runs_agent_version_created_idx
  on public.agent_runs (agent, version, created_at desc);

-- Visão consolidada por agente/versão.
-- security_invoker = on: a view respeita o RLS de quem consulta.
create or replace view public.agent_summary
with (security_invoker = on) as
select
  agent, version,
  count(*)                                        as runs,
  round(100.0 * avg((status = 'error')::int), 1)  as error_pct,
  round(avg(cost_usd)::numeric, 5)                as avg_cost_usd,
  round(sum(cost_usd)::numeric, 4)                as total_cost_usd,
  percentile_cont(0.5)  within group (order by duration_ms) as p50_ms,
  percentile_cont(0.95) within group (order by duration_ms) as p95_ms,
  round(avg(quality_score)::numeric, 2)           as avg_quality
from public.agent_runs
group by agent, version;

-- RLS: permissão mínima para a chave publishable/anon.
-- Agentes só inserem; dashboard e relatório só leem. Ninguém altera nem apaga pela API.
alter table public.agent_runs enable row level security;

drop policy if exists "agentes inserem execucoes" on public.agent_runs;
create policy "agentes inserem execucoes" on public.agent_runs
  for insert to anon with check (true);

drop policy if exists "dashboard le execucoes" on public.agent_runs;
create policy "dashboard le execucoes" on public.agent_runs
  for select to anon using (true);

grant select, insert on public.agent_runs to anon;
grant select on public.agent_summary to anon;
