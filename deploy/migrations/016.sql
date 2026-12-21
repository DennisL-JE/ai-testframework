create table authoring(
 id uuid primary key default gen_random_uuid(),
 actor text not null references account,
 job uuid not null,
 proposal jsonb not null,
 revision text,
 validation_id uuid references validation,
 created timestamptz not null default now()
);
create table permission_probe(
 id uuid primary key default gen_random_uuid(),
 document uuid not null references authoring,
 revision text not null,
 settings_revision text not null,
 selection jsonb not null,
 operation text not null,
 approved boolean not null,
 actor text not null references account,
 created timestamptz not null default now(),
 used_by uuid unique references execution
);
