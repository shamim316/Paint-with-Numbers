-- Painted Landmarks: profiles + puzzle progress with row-level security.
-- Run via `supabase db push`, or paste into the Supabase SQL editor.

create table if not exists public.profiles (
  id uuid primary key references auth.users (id) on delete cascade,
  display_name text,
  created_at timestamptz not null default now()
);

alter table public.profiles enable row level security;

create policy "profiles are viewable by owner"
  on public.profiles for select
  using (auth.uid () = id);

create policy "profiles are insertable by owner"
  on public.profiles for insert
  with check (auth.uid () = id);

create policy "profiles are updatable by owner"
  on public.profiles for update
  using (auth.uid () = id);

-- auto-create a profile row on signup
create or replace function public.handle_new_user ()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
  insert into public.profiles (id, display_name)
  values (new.id, split_part(new.email, '@', 1))
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user ();

create table if not exists public.puzzle_progress (
  user_id uuid not null references auth.users (id) on delete cascade,
  puzzle_id text not null,
  filled integer[] not null default '{}',
  total integer not null default 0,
  percent integer not null default 0,
  completed_at timestamptz,
  updated_at timestamptz not null default now(),
  primary key (user_id, puzzle_id)
);

alter table public.puzzle_progress enable row level security;

create policy "progress is viewable by owner"
  on public.puzzle_progress for select
  using (auth.uid () = user_id);

create policy "progress is insertable by owner"
  on public.puzzle_progress for insert
  with check (auth.uid () = user_id);

create policy "progress is updatable by owner"
  on public.puzzle_progress for update
  using (auth.uid () = user_id);

create policy "progress is deletable by owner"
  on public.puzzle_progress for delete
  using (auth.uid () = user_id);
