CREATE TABLE scope_run(
 run_id uuid PRIMARY KEY,
 actor text NOT NULL REFERENCES account,
 request_id uuid NOT NULL,
 revision text NOT NULL,
 graph jsonb NOT NULL,
 body jsonb NOT NULL,
 UNIQUE(actor,request_id)
);
ALTER TABLE execution ADD COLUMN blocked_by uuid REFERENCES execution;
ALTER TABLE execution ADD COLUMN omit_output boolean NOT NULL DEFAULT false;
CREATE TABLE published(
 execution_id uuid REFERENCES execution,
 field text NOT NULL,
 value text NOT NULL,
 PRIMARY KEY(execution_id,field)
);
CREATE TABLE binding(
 execution_id uuid REFERENCES execution,
 target text NOT NULL,
 source_id uuid REFERENCES execution,
 field text,
 value text NOT NULL,
 PRIMARY KEY(execution_id,target),
 CHECK((source_id IS NULL)=(field IS NULL))
);
CREATE INDEX execution_planned ON execution(run_id,variant_id) WHERE state='Geplant';
