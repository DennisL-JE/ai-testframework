CREATE TABLE validation (
 validation_id uuid PRIMARY KEY,
 actor text NOT NULL REFERENCES account,
 revision text NOT NULL,
 policy text NOT NULL,
 requested timestamptz NOT NULL DEFAULT now(),
 status text NOT NULL CHECK(status IN ('queued','running','passed','policy','lint','dryrun','error')),
 finished timestamptz
);
