-- Shawarma Rank database (Supabase / Postgres)
-- Paste this whole file into Supabase > SQL Editor and press Run.

-- ---------------------------------------------------------------------------
-- Tables
-- ---------------------------------------------------------------------------
create table if not exists public.profiles (
  id         uuid primary key references auth.users(id) on delete cascade,
  username   text not null unique check (username ~ '^[A-Za-z0-9_]{3,20}$'),
  created_at timestamptz not null default now()
);
create unique index if not exists profiles_username_lower on public.profiles (lower(username));

create table if not exists public.spots (
  id         bigint generated always as identity primary key,
  name       text not null check (char_length(name) between 1 and 80),
  area       text not null default '' check (char_length(area) <= 60),
  city       text not null default '' check (char_length(city) <= 60),
  added_by   uuid references public.profiles(id) on delete set null default auth.uid(),
  created_at timestamptz not null default now()
);
create unique index if not exists spots_unique_place
  on public.spots (lower(name), lower(area), lower(city));

create table if not exists public.reviews (
  id          bigint generated always as identity primary key,
  user_id     uuid not null references public.profiles(id) on delete cascade default auth.uid(),
  spot_id     bigint not null references public.spots(id) on delete cascade,
  thoum       smallint not null check (thoum   between 1 and 5),
  meat        smallint not null check (meat    between 1 and 5),
  bread       smallint not null check (bread   between 1 and 5),
  feeling     smallint not null check (feeling between 1 and 5),
  value       smallint not null check (value   between 1 and 5),
  price       numeric(8,2) check (price is null or (price >= 0 and price <= 10000)),
  come_again  text not null check (come_again in ('line','yes','maybe','no')),
  drip        boolean not null default false,
  comment     text not null default '' check (char_length(comment) <= 500),
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (user_id, spot_id)
);

create table if not exists public.comments (
  id         bigint generated always as identity primary key,
  review_id  bigint not null references public.reviews(id) on delete cascade,
  user_id    uuid not null references public.profiles(id) on delete cascade default auth.uid(),
  body       text not null check (char_length(body) between 1 and 300),
  created_at timestamptz not null default now()
);

create table if not exists public.reactions (
  review_id  bigint not null references public.reviews(id) on delete cascade,
  user_id    uuid not null references public.profiles(id) on delete cascade default auth.uid(),
  emoji      text not null check (emoji in ('🔥','🧄','😂','🤢','💯')),
  created_at timestamptz not null default now(),
  primary key (review_id, user_id, emoji)
);

-- Keep updated_at fresh when a review is edited
create or replace function public.touch_updated_at() returns trigger
language plpgsql as $$ begin new.updated_at = now(); return new; end $$;
drop trigger if exists reviews_touch on public.reviews;
create trigger reviews_touch before update on public.reviews
  for each row execute function public.touch_updated_at();

-- Create the profile automatically when someone signs up.
-- The app sends the username in the sign-up metadata.
create or replace function public.handle_new_user() returns trigger
language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, username)
  values (new.id, new.raw_user_meta_data->>'username');
  return new;
end $$;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function public.handle_new_user();

-- ---------------------------------------------------------------------------
-- Security: anyone can read, only signed-in users can write,
-- and people can only edit or delete their own stuff.
-- ---------------------------------------------------------------------------
alter table public.profiles  enable row level security;
alter table public.spots     enable row level security;
alter table public.reviews   enable row level security;
alter table public.comments  enable row level security;
alter table public.reactions enable row level security;

drop policy if exists "read profiles" on public.profiles;
create policy "read profiles" on public.profiles for select using (true);

drop policy if exists "read spots" on public.spots;
drop policy if exists "add spots" on public.spots;
create policy "read spots" on public.spots for select using (true);
create policy "add spots"  on public.spots for insert to authenticated with check (added_by = auth.uid());

drop policy if exists "read reviews" on public.reviews;
drop policy if exists "write own reviews" on public.reviews;
drop policy if exists "edit own reviews" on public.reviews;
drop policy if exists "delete own reviews" on public.reviews;
create policy "read reviews"       on public.reviews for select using (true);
create policy "write own reviews"  on public.reviews for insert to authenticated with check (user_id = auth.uid());
create policy "edit own reviews"   on public.reviews for update to authenticated using (user_id = auth.uid()) with check (user_id = auth.uid());
create policy "delete own reviews" on public.reviews for delete to authenticated using (user_id = auth.uid());

drop policy if exists "read comments" on public.comments;
drop policy if exists "write own comments" on public.comments;
drop policy if exists "delete own comments" on public.comments;
create policy "read comments"       on public.comments for select using (true);
create policy "write own comments"  on public.comments for insert to authenticated with check (user_id = auth.uid());
create policy "delete own comments" on public.comments for delete to authenticated using (user_id = auth.uid());

drop policy if exists "read reactions" on public.reactions;
drop policy if exists "write own reactions" on public.reactions;
drop policy if exists "delete own reactions" on public.reactions;
create policy "read reactions"       on public.reactions for select using (true);
create policy "write own reactions"  on public.reactions for insert to authenticated with check (user_id = auth.uid());
create policy "delete own reactions" on public.reactions for delete to authenticated using (user_id = auth.uid());

-- Only the columns people should change are writable
revoke update on public.reviews from authenticated;
grant update (thoum, meat, bread, feeling, value, price, come_again, drip, comment) on public.reviews to authenticated;

-- Let the website's API key reach the tables (the policies above still decide
-- which rows each person can touch)
grant usage on schema public to anon, authenticated;
grant select on public.profiles, public.spots, public.reviews, public.comments, public.reactions to anon, authenticated;
grant insert on public.spots, public.reviews, public.comments, public.reactions to authenticated;
grant delete on public.reviews, public.comments, public.reactions to authenticated;
grant usage on all sequences in schema public to authenticated;
