CREATE TABLE execution (
 execution_id uuid PRIMARY KEY,
 run_id uuid NOT NULL,
 variant_id text NOT NULL,
 suite_id text NOT NULL,
 actor text NOT NULL REFERENCES account,
 channel text NOT NULL DEFAULT 'web',
 request_id uuid NOT NULL,
 scenario text NOT NULL,
 plan jsonb NOT NULL,
 state text NOT NULL CHECK (state IN ('Geplant','Wartend','Laufend','Blockiert','Abgebrochen','Verpasst','Abgeschlossen')),
 ready timestamptz NOT NULL DEFAULT now(),
 deadline timestamptz NOT NULL DEFAULT now()+interval '30 minutes',
 started timestamptz,
 ended timestamptz,
 reason text,
 stop_requested boolean NOT NULL DEFAULT false,
 session_id uuid,
 phase text,
 login_at timestamptz,
 login_end timestamptz,
 login_deadline timestamptz,
 controller text,
 connection uuid,
 control_session bytea,
 control_until timestamptz,
 manual boolean NOT NULL DEFAULT false,
 rf_calls integer NOT NULL DEFAULT 0 CHECK (rf_calls BETWEEN 0 AND 1),
 UNIQUE(run_id,suite_id,variant_id),
 UNIQUE(actor,channel,request_id)
);
CREATE TABLE event (
 execution_id uuid REFERENCES execution,
 sequence integer NOT NULL,
 at timestamptz NOT NULL DEFAULT clock_timestamp(),
 kind text NOT NULL,
 detail text NOT NULL,
 PRIMARY KEY(execution_id,sequence)
);
CREATE TABLE outcome (
 execution_id uuid PRIMARY KEY REFERENCES execution,
 manifest jsonb NOT NULL,
 checksum text NOT NULL,
 tests jsonb NOT NULL
);
CREATE TABLE transfer (
 execution_id uuid REFERENCES execution,
 attempt integer NOT NULL,
 at timestamptz NOT NULL DEFAULT now(),
 status text NOT NULL,
 PRIMARY KEY(execution_id,attempt)
);
CREATE TABLE intervention (
 execution_id uuid REFERENCES execution,
 actor text NOT NULL,
 started timestamptz NOT NULL DEFAULT clock_timestamp(),
 ended timestamptz,
 PRIMARY KEY(execution_id,started)
);
