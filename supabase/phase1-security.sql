-- INgmrsMAP Phase 1 Supabase security setup
-- Review this file before running it in Supabase SQL Editor.
-- This replaces existing RLS policies on public."Weekly_Nets" and
-- public.repeater_submissions so the policies below are the complete ruleset.

create extension if not exists pgcrypto;

-- Ensure the repeater review queue has the columns used by the website.
create table if not exists public.repeater_submissions (
  id uuid primary key default gen_random_uuid(),
  submission_type text not null,
  target_name text,
  payload jsonb not null default '{}'::jsonb,
  status text not null default 'pending',
  created_at timestamptz not null default now(),
  reviewed_at timestamptz,
  reviewer_id uuid
);
alter table public.repeater_submissions add column if not exists created_at timestamptz not null default now();
alter table public.repeater_submissions add column if not exists reviewed_at timestamptz;
alter table public.repeater_submissions add column if not exists reviewer_id uuid;
alter table public.repeater_submissions enable row level security;
alter table public."Weekly_Nets" enable row level security;

-- Remove old policies on these two tables so an earlier permissive policy
-- cannot accidentally override the owner-only rules.
do $$
declare p record;
begin
  for p in select policyname from pg_policies
    where schemaname='public' and tablename='Weekly_Nets'
  loop
    execute format('drop policy if exists %I on public."Weekly_Nets"', p.policyname);
  end loop;
  for p in select policyname from pg_policies
    where schemaname='public' and tablename='repeater_submissions'
  loop
    execute format('drop policy if exists %I on public.repeater_submissions', p.policyname);
  end loop;
end $$;

-- Weekly schedule: public read; only the signed-in owner can insert/update/delete.
create policy "weekly_nets_public_read"
  on public."Weekly_Nets" for select to anon, authenticated
  using (true);
create policy "weekly_nets_owner_insert"
  on public."Weekly_Nets" for insert to authenticated
  with check (auth.uid() = owner_id);
create policy "weekly_nets_owner_update"
  on public."Weekly_Nets" for update to authenticated
  using (auth.uid() = owner_id)
  with check (auth.uid() = owner_id);
create policy "weekly_nets_owner_delete"
  on public."Weekly_Nets" for delete to authenticated
  using (auth.uid() = owner_id);

-- Repeater suggestions: anyone may submit a pending item; only admins may
-- read the queue or change its status. Admin status is stored in app_metadata.
create policy "repeater_submissions_public_pending_insert"
  on public.repeater_submissions for insert to anon, authenticated
  with check (status = 'pending');
create policy "repeater_submissions_admin_read"
  on public.repeater_submissions for select to authenticated
  using ((auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');
create policy "repeater_submissions_admin_update"
  on public.repeater_submissions for update to authenticated
  using ((auth.jwt() -> 'app_metadata' ->> 'role') = 'admin')
  with check ((auth.jwt() -> 'app_metadata' ->> 'role') = 'admin');

grant select on public."Weekly_Nets" to anon, authenticated;
grant insert, update, delete on public."Weekly_Nets" to authenticated;
grant insert on public.repeater_submissions to anon, authenticated;
grant select, update on public.repeater_submissions to authenticated;

create index if not exists repeater_submissions_status_created_idx
  on public.repeater_submissions (status, created_at);

-- After running this migration, make your own Supabase account an admin.
-- Replace YOUR_LOGIN_EMAIL with the email address you use for Supabase Auth,
-- then run this statement separately in SQL Editor:
--
-- update auth.users
-- set raw_app_meta_data = coalesce(raw_app_meta_data, '{}'::jsonb) || '{"role":"admin"}'::jsonb
-- where email = 'YOUR_LOGIN_EMAIL';
--
-- Sign out and back in on INgmrsMAP after setting the role.
