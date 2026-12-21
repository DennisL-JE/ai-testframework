create table search_index(
 revision text not null,
 suite text not null,
 test_id text not null,
 description text not null,
 terms tsvector generated always as (to_tsvector('german',description)) stored,
 vector real[] not null check(array_length(vector,1)=384),
 facts jsonb not null,
 primary key(revision,test_id)
);
create index search_words on search_index using gin(terms);
create table report_dialog(
 id uuid primary key default gen_random_uuid(),
 owner_session bytea not null references portal_session on delete cascade,
 actor text not null references account,
 filters jsonb not null,
 created timestamptz not null default now()
);
