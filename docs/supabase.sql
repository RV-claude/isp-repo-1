-- TradeGuard's tables in your Supabase project. Run this once: Supabase > SQL Editor > New query > paste > Run.
-- Each trader can only see and change their own rows (row-level security). There is no delete: the check log is a record.

create table if not exists tg_rules (
  user_id uuid primary key default auth.uid(),
  rules jsonb not null default '{}'
);

create table if not exists tg_trades (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  opened_at timestamptz not null,
  closed_at timestamptz,
  name text not null, segment text not null, product text not null, side text not null,
  qty integer not null,
  risk double precision not null, charges double precision not null, margin double precision not null,
  pnl double precision not null default 0,
  open boolean not null default true,
  flags jsonb not null default '[]',
  overridden boolean not null default false
);
create index if not exists tg_trades_user on tg_trades (user_id, opened_at);

create table if not exists tg_audit (
  id bigint generated always as identity primary key,
  user_id uuid not null default auth.uid(),
  at timestamptz not null,
  level text not null,
  request jsonb not null,
  result jsonb not null
);
create index if not exists tg_audit_user on tg_audit (user_id, id);

alter table tg_rules enable row level security;
alter table tg_trades enable row level security;
alter table tg_audit enable row level security;

drop policy if exists "own rules" on tg_rules;
drop policy if exists "own trades" on tg_trades;
drop policy if exists "own trades add" on tg_trades;
drop policy if exists "own trades close" on tg_trades;
drop policy if exists "own audit read" on tg_audit;
drop policy if exists "own audit add" on tg_audit;
create policy "own rules" on tg_rules for all to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "own trades" on tg_trades for select to authenticated using (user_id = auth.uid());
create policy "own trades add" on tg_trades for insert to authenticated with check (user_id = auth.uid());
create policy "own trades close" on tg_trades for update to authenticated
  using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "own audit read" on tg_audit for select to authenticated using (user_id = auth.uid());
create policy "own audit add" on tg_audit for insert to authenticated with check (user_id = auth.uid());

grant select, insert, update on tg_rules, tg_trades to authenticated;
grant select, insert on tg_audit to authenticated;
