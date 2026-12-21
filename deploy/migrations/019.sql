create table followup(
 id uuid primary key default gen_random_uuid(),
 cause_id uuid not null references finding on delete cascade,
 owner_name text not null references account,
 kind text not null check(kind in ('Jira','Korrektur','Übergabe')),
 draft jsonb not null,
 state text not null default 'Entwurf',
 created timestamptz not null default now(),
 decided timestamptz,
 validation_id uuid references validation,
 revision text,
 response text,
 action jsonb
);
create index followup_state on followup(state) where state='Bestätigt';
alter table installation add column jira_write boolean not null default false;
