create table if not exists findings (
  id          bigserial primary key,
  title       text        not null,
  asset       text        not null,
  likelihood  text        not null check (likelihood in ('low','medium','high','critical')),
  impact      text        not null check (impact     in ('low','medium','high','critical')),
  risk_score  int         not null check (risk_score between 1 and 16),
  created_at  timestamptz not null default now()
);
create index if not exists idx_findings_score on findings (risk_score desc);
