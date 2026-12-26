-- Durable, retryable Rubika webhook inbox.
create table if not exists public.nano_inbox (
    id bigint generated always as identity primary key,
    platform text not null,
    chat_id text not null,
    message_id text not null,
    user_id text not null,
    payload jsonb not null,
    status text not null default 'pending'
        check (status in ('pending', 'processing', 'completed', 'dead')),
    attempts integer not null default 0 check (attempts >= 0),
    next_attempt_at timestamptz not null default now(),
    locked_until timestamptz,
    last_error text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    completed_at timestamptz,
    unique (platform, chat_id, message_id)
);

create index if not exists nano_inbox_ready_idx
    on public.nano_inbox (next_attempt_at, created_at)
    where status in ('pending', 'processing');

alter table public.nano_inbox enable row level security;
revoke all on table public.nano_inbox from anon, authenticated;
grant all on table public.nano_inbox to service_role;
grant usage, select on all sequences in schema public to service_role;

create or replace function public.nano_claim_inbox_event(
    p_platform text,
    p_chat_id text,
    p_message_id text,
    p_user_id text,
    p_payload jsonb
) returns boolean
language plpgsql
security definer
set search_path = public
as $$
declare
    claimed_id bigint;
begin
    insert into public.nano_inbox (
        platform, chat_id, message_id, user_id, payload,
        status, attempts, locked_until
    ) values (
        p_platform, p_chat_id, p_message_id, p_user_id, p_payload,
        'processing', 1, now() + interval '90 seconds'
    )
    on conflict (platform, chat_id, message_id) do update
    set status = 'processing',
        attempts = public.nano_inbox.attempts + 1,
        locked_until = now() + interval '90 seconds',
        next_attempt_at = now(),
        last_error = null,
        updated_at = now()
    where public.nano_inbox.attempts < 5
      and public.nano_inbox.status <> 'completed'
      and (
          (public.nano_inbox.status = 'pending'
              and public.nano_inbox.next_attempt_at <= now())
          or (public.nano_inbox.status = 'processing'
              and public.nano_inbox.locked_until < now())
      )
    returning id into claimed_id;

    return claimed_id is not null;
end;
$$;

create or replace function public.nano_complete_inbox_event(
    p_platform text,
    p_chat_id text,
    p_message_id text
) returns void
language sql
security definer
set search_path = public
as $$
    update public.nano_inbox
    set status = 'completed',
        locked_until = null,
        completed_at = now(),
        updated_at = now(),
        last_error = null
    where platform = p_platform
      and chat_id = p_chat_id
      and message_id = p_message_id
      and status = 'processing';
$$;

create or replace function public.nano_fail_inbox_event(
    p_platform text,
    p_chat_id text,
    p_message_id text,
    p_error_code text
) returns void
language plpgsql
security definer
set search_path = public
as $$
begin
    update public.nano_inbox
    set status = case when attempts >= 5 then 'dead' else 'pending' end,
        locked_until = null,
        next_attempt_at = now() + make_interval(
            secs => least(300, power(2, least(attempts, 8))::integer)
        ),
        last_error = left(coalesce(p_error_code, 'processing_failed'), 80),
        updated_at = now()
    where platform = p_platform
      and chat_id = p_chat_id
      and message_id = p_message_id
      and status = 'processing';
end;
$$;

revoke all on function public.nano_claim_inbox_event(text, text, text, text, jsonb) from public, anon, authenticated;
revoke all on function public.nano_complete_inbox_event(text, text, text) from public, anon, authenticated;
revoke all on function public.nano_fail_inbox_event(text, text, text, text) from public, anon, authenticated;
grant execute on function public.nano_claim_inbox_event(text, text, text, text, jsonb) to service_role;
grant execute on function public.nano_complete_inbox_event(text, text, text) to service_role;
grant execute on function public.nano_fail_inbox_event(text, text, text, text) to service_role;
