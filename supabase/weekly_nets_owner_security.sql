-- INgmrsMAP weekly-net ownership and row-level security
-- Run this entire script in Supabase Dashboard > SQL Editor.
-- Existing calendar rows are retained with owner_id = NULL. They remain public/read-only.

alter table public."Weekly_Nets"
  add column if not exists owner_id uuid references auth.users(id) on delete set null;

alter table public."Weekly_Nets" enable row level security;

-- Remove all existing policies on this table. PostgreSQL combines permissive
-- policies with OR, so leaving an old public UPDATE/DELETE policy would defeat ownership.
do $$
declare p record;
begin
  for p in
    select policyname
    from pg_policies
    where schemaname = 'public' and tablename = 'Weekly_Nets'
  loop
    execute format('drop policy if exists %I on public."Weekly_Nets"', p.policyname);
  end loop;
end
$$;

create policy "Weekly nets are publicly readable"
  on public."Weekly_Nets"
  for select
  to anon, authenticated
  using (true);

create policy "Signed-in users can add their own weekly nets"
  on public."Weekly_Nets"
  for insert
  to authenticated
  with check (auth.uid() is not null and owner_id = auth.uid());

create policy "Users can update only their own weekly nets"
  on public."Weekly_Nets"
  for update
  to authenticated
  using (owner_id = auth.uid())
  with check (owner_id = auth.uid());

create policy "Users can delete only their own weekly nets"
  on public."Weekly_Nets"
  for delete
  to authenticated
  using (owner_id = auth.uid());

grant select on public."Weekly_Nets" to anon, authenticated;
grant insert, update, delete on public."Weekly_Nets" to authenticated;
revoke insert, update, delete on public."Weekly_Nets" from anon;
