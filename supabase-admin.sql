-- Division 2 Builds — Admin dashboard for inventory-review submissions
-- Run once in Supabase Dashboard -> SQL Editor -> New query -> Run.
-- Project: division-2-builds (iweqyfuxvxuumwhtlsrf)
--
-- Admin is matched by the email on the signed-in account. Daniel's admin
-- email is danielcruzz1993@gmail.com (Google / email login). If he logs in
-- with Discord and that account's email is different, add that email to BOTH
-- lists below AND to ADMIN_EMAILS in index.html, then re-run this file.

create or replace function public.is_admin()
returns boolean
language sql
stable
as $$
  select coalesce(auth.jwt() ->> 'email', '') in (
    'danielcruzz1993@gmail.com'
    -- , 'add-discord-email-here@example.com'
  );
$$;

create table if not exists public.inventory_reviews (
  id uuid primary key default gen_random_uuid(),
  client_id text not null,
  user_id uuid not null references auth.users(id) on delete cascade,
  user_email text,
  status text not null default 'pending analysis'
    check (status in ('pending analysis','in review','needs info','complete')),
  categories text[] not null default '{}',
  notes text not null default '',
  drive_link text not null default '',
  files jsonb not null default '[]'::jsonb,
  owned_keys text[] not null default '{}',
  owned_items text[] not null default '{}',
  observed_items text not null default '',
  result text not null default '',
  reviewed_by text,
  reviewed_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  unique (user_id, client_id)
);

create index if not exists inventory_reviews_status_created_idx
  on public.inventory_reviews (status, created_at desc);
create index if not exists inventory_reviews_user_idx
  on public.inventory_reviews (user_id, created_at desc);

alter table public.inventory_reviews enable row level security;

-- Users see only their own submissions; admin sees all.
drop policy if exists "reviews select own or admin" on public.inventory_reviews;
create policy "reviews select own or admin"
  on public.inventory_reviews for select
  to authenticated
  using (user_id = auth.uid() or public.is_admin());

-- Users submit only as themselves, always starting pending with no result.
drop policy if exists "reviews insert own" on public.inventory_reviews;
create policy "reviews insert own"
  on public.inventory_reviews for insert
  to authenticated
  with check (
    user_id = auth.uid()
    and status = 'pending analysis'
    and coalesce(result, '') = ''
  );

-- Only admin updates status / observed items / result (posts back to profile).
drop policy if exists "reviews update admin" on public.inventory_reviews;
create policy "reviews update admin"
  on public.inventory_reviews for update
  to authenticated
  using (public.is_admin())
  with check (public.is_admin());

-- Users can delete their own submission; admin can delete any.
drop policy if exists "reviews delete own or admin" on public.inventory_reviews;
create policy "reviews delete own or admin"
  on public.inventory_reviews for delete
  to authenticated
  using (user_id = auth.uid() or public.is_admin());

-- Note: existing submissions saved inside user_data.data.reviews are NOT
-- copied by SQL (RLS keeps each profile private). The site migrates a
-- user's own saved submissions into this table automatically the next
-- time that user logs in, so Daniel's pending submission appears in the
-- admin dashboard after he logs in once with the updated site.
