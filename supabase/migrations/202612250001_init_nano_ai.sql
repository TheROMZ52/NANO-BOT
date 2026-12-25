-- Nano AI initial schema.
-- The service_role credential is server-only and must never reach a client.

create table if not exists public.nano_users (
    id bigint generated always as identity primary key,
    platform text not null,
    platform_user_id text not null,
    created_at timestamptz not null default now(),
    unique (platform, platform_user_id)
);

create table if not exists public.nano_chats (
    id bigint generated always as identity primary key,
    platform text not null,
    chat_id text not null,
    chat_type text not null check (chat_type in ('private', 'group', 'channel', 'unknown')),
    smart_mode_enabled boolean not null default false,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (platform, chat_id)
);

create table if not exists public.nano_messages (
    id bigint generated always as identity primary key,
    platform text not null,
    chat_id text not null,
    user_id text not null,
    message_id text not null,
    role text not null check (role in ('user', 'assistant', 'system')),
    content text not null,
    created_at timestamptz not null default now(),
    unique (platform, chat_id, message_id)
);

create index if not exists nano_messages_session_idx
    on public.nano_messages (platform, chat_id, user_id, created_at desc);

create table if not exists public.nano_memories (
    id bigint generated always as identity primary key,
    platform text not null,
    user_id text not null,
    memory text not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists nano_memories_user_idx
    on public.nano_memories (platform, user_id, updated_at desc);

alter table public.nano_users enable row level security;
alter table public.nano_chats enable row level security;
alter table public.nano_messages enable row level security;
alter table public.nano_memories enable row level security;

revoke all on table public.nano_users from anon, authenticated;
revoke all on table public.nano_chats from anon, authenticated;
revoke all on table public.nano_messages from anon, authenticated;
revoke all on table public.nano_memories from anon, authenticated;

grant all on table public.nano_users to service_role;
grant all on table public.nano_chats to service_role;
grant all on table public.nano_messages to service_role;
grant all on table public.nano_memories to service_role;

grant usage, select on all sequences in schema public to service_role;
