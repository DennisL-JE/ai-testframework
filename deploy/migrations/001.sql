CREATE TABLE installation (
 singleton boolean primary key default true check(singleton),
 id uuid not null default gen_random_uuid(),
 created_at timestamptz not null default now(),
 send_images boolean not null default false
);
INSERT INTO installation DEFAULT VALUES;
