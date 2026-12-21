create table recording(
 id uuid primary key default gen_random_uuid(),
 owner_name text not null references account,
 session_digest bytea not null,
 created timestamptz not null default now(),
 actions jsonb not null default '[]',
 saved boolean not null default false
);
create index recording_owner on recording(owner_name,created desc);
