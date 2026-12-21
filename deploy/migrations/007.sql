ALTER TABLE execution ADD COLUMN selection jsonb;
ALTER TABLE execution ADD COLUMN requested_revision text;
ALTER TABLE account DROP CONSTRAINT account_apps_check;
ALTER TABLE account ADD CONSTRAINT account_apps_count CHECK(cardinality(apps)<=100);
