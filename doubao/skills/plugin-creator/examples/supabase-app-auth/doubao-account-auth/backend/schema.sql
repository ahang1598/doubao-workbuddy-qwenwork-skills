create extension if not exists pgcrypto;

create table if not exists public.private_memos (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null default auth.uid()
    references auth.users(id) on delete cascade,
  note text not null check (char_length(note) between 1 and 4000),
  created_at timestamptz not null default timezone('utc', now())
);

create index if not exists private_memos_user_created_at_idx
  on public.private_memos (user_id, created_at desc);

alter table public.private_memos enable row level security;
alter table public.private_memos force row level security;

drop policy if exists private_memos_select_own on public.private_memos;
create policy private_memos_select_own
  on public.private_memos for select
  to authenticated
  using (user_id = auth.uid());

drop policy if exists private_memos_insert_own on public.private_memos;
create policy private_memos_insert_own
  on public.private_memos for insert
  to authenticated
  with check (user_id = auth.uid());

revoke all on public.private_memos from anon;
grant select, insert on public.private_memos to authenticated;
