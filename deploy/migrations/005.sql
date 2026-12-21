CREATE TABLE draft (
 id uuid PRIMARY KEY,
 author text NOT NULL REFERENCES account,
 suite text NOT NULL,
 base text NOT NULL,
 revision text NOT NULL,
 submitted text,
 requested_reviewer text REFERENCES account,
 touched timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE contribution (
 draft_id uuid NOT NULL REFERENCES draft,
 revision text NOT NULL,
 actor text NOT NULL REFERENCES account,
 role text NOT NULL CHECK(role IN ('Fachanwender','Admin')),
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(draft_id,revision)
);
ALTER TABLE validation ADD COLUMN draft_id uuid REFERENCES draft;
CREATE INDEX validation_by_revision ON validation(draft_id,revision,requested DESC);
