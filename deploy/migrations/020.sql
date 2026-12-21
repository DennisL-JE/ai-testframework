create table service_event(
 id bigint generated always as identity primary key,
 recorded timestamptz not null default clock_timestamp(),
 event text not null check(event in ('Portal gestartet','Portal ausgefallen','Portal erreichbar'))
);
create table service_probe(
 singleton boolean primary key default true check(singleton),
 checked timestamptz not null default clock_timestamp(),
 ready boolean not null
);
