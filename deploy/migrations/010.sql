CREATE TABLE operation_intent (
 business_key text PRIMARY KEY CHECK (business_key ~ '^REF-[A-F0-9]{32}$'),
 target text NOT NULL CHECK (target IN ('QS-A','QS-B')),
 action text NOT NULL,
 check_ref text NOT NULL,
 created timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE (business_key,target,action,check_ref)
);
CREATE TABLE operation_journal (
 execution_id uuid PRIMARY KEY REFERENCES execution,
 previous_id uuid REFERENCES operation_journal(execution_id),
 business_key text NOT NULL,
 target text NOT NULL,
 action text NOT NULL,
 check_ref text NOT NULL,
 effect text NOT NULL DEFAULT 'planned' CHECK(effect IN ('planned','unknown','absent','confirmed','rejected')),
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts>=0),
 checked timestamptz,
 recorded timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY (business_key,target,action,check_ref)
 REFERENCES operation_intent(business_key,target,action,check_ref)
);
CREATE INDEX operation_history ON operation_journal(business_key,recorded);
