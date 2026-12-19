-- Gold membership (run after schema.sql)
-- Gold is a one-time 100 SAR payment. The site turns it on by calling set_gold(user, 9999),
-- i.e. an end date far in the future. Only admins can change it.

alter table public.profiles add column if not exists gold_until timestamptz;

create table if not exists public.admins (
  user_id uuid primary key references public.profiles(id) on delete cascade
);
alter table public.admins enable row level security;
drop policy if exists "read admins" on public.admins;
create policy "read admins" on public.admins for select using (true);
grant select on public.admins to anon, authenticated;

-- months > 0 adds that many months (from today, or from the current end date if
-- they're still gold). months = 0 removes Gold.
create or replace function public.set_gold(target uuid, months int)
returns timestamptz
language plpgsql security definer set search_path = public as $$
declare new_until timestamptz;
begin
  if not exists (select 1 from public.admins where user_id = auth.uid()) then
    raise exception 'only admins can change Gold';
  end if;
  if months <= 0 then
    update public.profiles set gold_until = null where id = target;
    return null;
  end if;
  update public.profiles
     set gold_until = greatest(coalesce(gold_until, now()), now()) + make_interval(months => months)
   where id = target
  returning gold_until into new_until;
  return new_until;
end $$;
revoke all on function public.set_gold(uuid, int) from public, anon;
grant execute on function public.set_gold(uuid, int) to authenticated;

-- Make someone an admin (replace the username):
-- insert into public.admins (user_id) select id from public.profiles where lower(username) = lower('YOUR_USERNAME');
