CREATE TABLE start_profile (
 name text PRIMARY KEY CHECK(name IN ('web','probe')),
 version integer NOT NULL DEFAULT 1,
 window_seconds integer NOT NULL DEFAULT 1800 CHECK(window_seconds>0),
 duration_seconds integer NOT NULL DEFAULT 7200 CHECK(duration_seconds>0),
 login_seconds integer NOT NULL DEFAULT 900 CHECK(login_seconds>0)
);
INSERT INTO start_profile(name) VALUES ('web'),('probe');
ALTER TABLE execution
 ADD COLUMN accepted timestamptz NOT NULL DEFAULT now(),
 ADD COLUMN earliest timestamptz,
 ADD COLUMN window_seconds integer NOT NULL DEFAULT 1800,
 ADD COLUMN duration_seconds integer NOT NULL DEFAULT 7200,
 ADD COLUMN login_seconds integer NOT NULL DEFAULT 900,
 ADD COLUMN process_at timestamptz,
 ADD COLUMN error_class text,
 ALTER COLUMN ready DROP NOT NULL,
 ALTER COLUMN deadline DROP NOT NULL;
UPDATE execution SET accepted=ready,earliest=ready;
UPDATE execution SET ready=null,earliest=null,deadline=null WHERE state='Geplant';
CREATE FUNCTION freeze_profile() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 NEW.window_seconds=coalesce((NEW.plan#>>'{limits,window_seconds}')::integer,1800);
 NEW.duration_seconds=coalesce((NEW.plan#>>'{limits,duration_seconds}')::integer,7200);
 NEW.login_seconds=coalesce((NEW.plan#>>'{limits,login_seconds}')::integer,900);
 IF NEW.state='Geplant' THEN
   NEW.ready=null;
   NEW.deadline=null;
 ELSIF NEW.state='Wartend' THEN
   NEW.ready=NEW.accepted;
   NEW.earliest=NEW.accepted;
   NEW.deadline=NEW.accepted+make_interval(secs=>NEW.window_seconds);
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER execution_profile BEFORE INSERT ON execution FOR EACH ROW EXECUTE FUNCTION freeze_profile();
CREATE INDEX execution_ready ON execution(ready,execution_id) WHERE state='Wartend';
