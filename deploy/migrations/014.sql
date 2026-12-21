alter table installation add column private_fields text[] not null default '{}';
create table ai_access(
 revision serial primary key,
 name text not null,
 config jsonb not null,
 actor text not null,
 created timestamptz not null default now(),
 verified text[] not null default '{}'
);
create index ai_current on ai_access(name,revision desc);
create table ai_binding(
 version serial primary key,
 skill text not null,
 revision int references ai_access,
 actor text not null,
 created timestamptz not null default now()
);
create index ai_latest on ai_binding(skill,version desc);
create table ai_job(
 id uuid primary key default gen_random_uuid(),
 skill text not null,
 skill_version text not null,
 revision int not null references ai_access,
 binding int references ai_binding,
 created timestamptz not null default now(),
 actor text not null,
 state text not null default 'gebunden'
);
create table ai_usage(
 id bigint generated always as identity primary key,
 job uuid not null references ai_job on delete cascade,
 sent timestamptz not null default now(),
 elapsed_ms int not null,
 prompt int, completion int,
 picture boolean not null,
 failure text,
 cost numeric(20,9)
);
