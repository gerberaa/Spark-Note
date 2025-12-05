-- Run this in your Supabase SQL Editor to create the necessary tables

create table if not exists notes (
  id bigint primary key,
  user_id text not null,
  title text,
  content text,
  color text,
  date text,
  message_id bigint,
  images jsonb default '[]'::jsonb,
  reminder_time text,
  reminder_sent boolean default false
);

create table if not exists shared_notes (
  id bigint primary key,
  user_id text not null,
  title text,
  content text,
  color text,
  images jsonb default '[]'::jsonb,
  date text,
  shared_at text
);

-- Enable RLS but allow all access for now
alter table notes enable row level security;
create policy "Enable all access for all users" on notes for all using (true) with check (true);

alter table shared_notes enable row level security;
create policy "Enable all access for all users" on shared_notes for all using (true) with check (true);
