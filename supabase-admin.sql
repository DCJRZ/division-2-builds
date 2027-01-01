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

-- Grants: RLS policies alone are not enough; the authenticated role
-- also needs table privileges or every queue query fails permission
-- denied. (These two lines were missing from the first version.)
grant select, insert, update, delete on public.inventory_reviews to authenticated;
grant execute on function public.is_admin() to authenticated;

-- A completed review can never be overwritten back to pending /
-- needs info / in review, and its result text can never be blanked.
-- Duplicate copies re-migrating from a player's profile once did
-- exactly that; this trigger makes the database refuse the downgrade
-- no matter which client sends it. Editing a complete review while
-- it stays complete is still allowed.
create or replace function public.protect_complete_review()
returns trigger
language plpgsql
as $$
begin
  if old.status = 'complete' and new.status <> 'complete' then
    new.status := old.status;
    new.result := old.result;
    new.observed_items := old.observed_items;
    new.reviewed_by := old.reviewed_by;
    new.reviewed_at := old.reviewed_at;
  elsif old.status = 'complete' and coalesce(new.result, '') = '' and coalesce(old.result, '') <> '' then
    new.result := old.result;
  end if;
  return new;
end;
$$;
drop trigger if exists inventory_reviews_protect_complete on public.inventory_reviews;
create trigger inventory_reviews_protect_complete
  before update on public.inventory_reviews
  for each row execute function public.protect_complete_review();

-- Server-side deleted-submission tombstones. Profile tombstones inside
-- user_data.data can be wiped when a stale/old-code client blind-upserts
-- the profile, resurrecting deleted submissions. Rows in this table
-- cannot be wiped that way: old code does not know the table exists.
-- The site reads/writes it fail-soft, so run this once to enable it.
create table if not exists public.deleted_reviews (
  user_id uuid not null references auth.users(id) on delete cascade,
  tombstone_key text not null,
  client_id text not null default '',
  drive_link text not null default '',
  notes text not null default '',
  submitted_at timestamptz,
  deleted_at timestamptz,
  created_at timestamptz not null default now(),
  primary key (user_id, tombstone_key)
);
alter table public.deleted_reviews enable row level security;
drop policy if exists "deleted reviews own" on public.deleted_reviews;
create policy "deleted reviews own"
  on public.deleted_reviews for all
  to authenticated
  using (user_id = auth.uid() or public.is_admin())
  with check (user_id = auth.uid() or public.is_admin());
grant select, insert, update, delete on public.deleted_reviews to authenticated;

-- Note: existing submissions saved inside user_data.data.reviews are NOT
-- copied by SQL (RLS keeps each profile private). The site migrates a
-- user's own saved submissions into this table automatically the next
-- time that user logs in, so Daniel's pending submission appears in the
-- admin dashboard after he logs in once with the updated site.
