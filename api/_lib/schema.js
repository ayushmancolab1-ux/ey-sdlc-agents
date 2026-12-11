// Idempotent schema, applied on the first query of each cold start.
export const SCHEMA = [
  `create table if not exists users (
    id serial primary key, username text unique not null, display_name text not null, title text,
    password_hash text not null, role text not null check (role in ('it_admin','pm','lead','developer')),
    created_at timestamptz not null default now())`,
  `create table if not exists projects (
    id serial primary key, code text unique not null, name text not null, description text,
    pm_user_id int references users(id), lead_user_id int references users(id),
    status text not null default 'active', created_at timestamptz not null default now())`,
  `create table if not exists memberships (
    project_id int not null references projects(id) on delete cascade,
    user_id int not null references users(id) on delete cascade, primary key (project_id, user_id))`,
  `create table if not exists sessions (
    token_hash text primary key, user_id int not null references users(id) on delete cascade,
    kind text not null check (kind in ('web','device')), label text,
    created_at timestamptz not null default now(), last_used timestamptz, expires_at timestamptz not null,
    revoked boolean not null default false)`,
  `create table if not exists device_codes (
    device_hash text primary key, user_code text unique not null, user_id int references users(id),
    label text, status text not null default 'pending', created_at timestamptz not null default now(),
    expires_at timestamptz not null)`,
  `create table if not exists events (
    id bigserial primary key, ts timestamptz not null default now(), user_id int references users(id),
    project_id int references projects(id), skill text not null, skill_version text, tool text,
    kind text not null check (kind in ('download','install','invoke')),
    source text not null check (source in ('site','cli','hook','skill')))`,
  `create index if not exists events_ts on events (ts)`,
  `create index if not exists events_user on events (user_id, ts)`,
  `create index if not exists events_project on events (project_id, ts)`,
  `create table if not exists login_attempts (key text not null, ts timestamptz not null default now())`,
  `create index if not exists login_attempts_key on login_attempts (key, ts)`,
  `create table if not exists meta (key text primary key, value text)`,
];
