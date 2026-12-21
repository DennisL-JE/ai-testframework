CREATE TABLE account (
 name text PRIMARY KEY,
 role text NOT NULL CHECK(role IN ('Admin','Fachanwender')),
 apps text[] NOT NULL CHECK(apps <@ ARRAY['SAP','Salesforce']),
 active boolean NOT NULL,
 password_hash text NOT NULL
);
CREATE TABLE portal_session (
 digest bytea PRIMARY KEY,
 name text NOT NULL REFERENCES account,
 expires timestamptz NOT NULL DEFAULT now()+interval '8 hours'
);
CREATE TABLE audit (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 at timestamptz NOT NULL DEFAULT now(),
 actor text,
 action text NOT NULL,
 subject text,
 expires timestamptz NOT NULL DEFAULT now()+interval '180 days'
);
