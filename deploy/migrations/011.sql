CREATE TABLE produced_record (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 execution_id uuid NOT NULL REFERENCES operation_journal,
 target text NOT NULL,
 application text NOT NULL CHECK (application IN ('SAP','Salesforce')),
 identifier text NOT NULL,
 created timestamptz NOT NULL,
 cleared_by text REFERENCES account,
 cleared_at timestamptz,
 CHECK ((cleared_by IS NULL) = (cleared_at IS NULL)),
 UNIQUE (target,application,identifier)
);
CREATE INDEX produced_by_execution ON produced_record(execution_id);
CREATE TABLE probe (
 execution_id uuid PRIMARY KEY REFERENCES execution,
 draft_id uuid NOT NULL REFERENCES draft,
 validation_id uuid NOT NULL REFERENCES validation,
 document jsonb NOT NULL
);
