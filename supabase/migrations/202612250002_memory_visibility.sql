-- Add visibility to account-level memories.
-- Existing memories remain private unless they match a narrow, non-sensitive
-- programming-interest pattern that was previously saved as a user preference.

alter table public.nano_memories
    add column if not exists visibility text not null default 'private'
    check (visibility in ('private', 'shared'));

update public.nano_memories
set visibility = 'shared'
where memory ~* '(سی[[:space:]]*\+[[:space:]]*\+|c[[:space:]]*\+[[:space:]]*\+|زبان برنامه.?نویسی مورد علاقه)'
  and memory !~* '(رمز|پسورد|password|token|secret|شماره تلفن|آدرس خانه|کد ملی|اطلاعات بانکی|بیماری|دارو|مذهب|دین|گرایش سیاسی|گرایش جنسی)';

create index if not exists nano_memories_visibility_idx
    on public.nano_memories (platform, user_id, visibility, updated_at desc);
