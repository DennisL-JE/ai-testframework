# T09 · Migrationsprobe vom 21.12.2026

Ausgangsstand 3ada9f1, Zielstand 7b360f3. Beide Prüfungen arbeiteten ohne Netzwerk in kurzlebigen Containern. Keine Daten einer laufenden Vorführung wurden verändert.

## Git

Im Zielimage als Benutzer 0 mit einem schreibgeschützten Archiv des Vorgängers unter /previous ausgeführt. Der simulierte Ausgangsbestand enthielt die T08-Beispiele und je einen Zweig main und catalog. Beide hatten dasselbe Ausgangsobjekt. Nach zweimaligem Start genau ein zusätzlicher Commit je Zweig. Ursprungscommit noch erreichbar. Parameterdatei, neue Webreferenz und Kundenressource stimmten bytegenau mit den Beispielen überein.

```sh
mkdir /jobs /remote
git init -q -b main /tmp/previous
cp -R /previous/examples/. /tmp/previous/
git -C /tmp/previous add .
git -C /tmp/previous -c user.name=Demo -c user.email=demo@localhost commit -qm T08
git -C /tmp/previous branch catalog
git clone -q --bare /tmp/previous /remote/orders.git
before=$(git --git-dir=/remote/orders.git rev-parse main)
sh demo/seed.sh
sh demo/seed.sh
test "$before" = "$(git --git-dir=/remote/orders.git rev-parse main~)"
test "$before" = "$(git --git-dir=/remote/orders.git rev-parse catalog~)"
git --git-dir=/remote/orders.git show settings:settings.json | cmp - examples/settings.json
git --git-dir=/remote/orders.git show main:managed/demo.robot | cmp - examples/managed/demo.robot
git --git-dir=/remote/orders.git show catalog:resources/kunden.resource | cmp - examples/resources/kunden.resource
```

## PostgreSQL

PostgreSQL-Image aus deploy/compose.yaml als Benutzer postgres, SQL-Verzeichnisse der beiden Stände unter /prior und /updates schreibgeschützt. Nach dem Einspielen der sechs alten Migrationen ein synthetisches Konto mit SAP angelegt. Sicherung im benutzerdefinierten pg_dump-Format. Nach Migration 007 konnte das Konto die zusätzliche Anwendung Testapp erhalten. pg_restore in eine zweite leere Datenbank ergab wieder ausschließlich SAP. Exit 0. Kein vollständiger Wiederherstellungsnachweis für die vier Anwendungsvolumes.

```sh
initdb -D /tmp/db --no-sync
pg_ctl -D /tmp/db -o "-c listen_addresses= -k /tmp" -w start
export PGHOST=/tmp
for migration in /prior/*.sql; do psql -q -v ON_ERROR_STOP=1 -f "$migration"; done
psql -q -v ON_ERROR_STOP=1 -c "insert into account values('legacy','Fachanwender',ARRAY['SAP'],true,'fixture')"
pg_dump -Fc > /tmp/prior.dump
psql -q -v ON_ERROR_STOP=1 -f /updates/007.sql
psql -q -v ON_ERROR_STOP=1 -c "update account set apps=array_append(apps,'Testapp')"
psql -Atc "select apps from account"
createdb older
pg_restore -e -d older /tmp/prior.dump
psql -At -d older -c "select apps from account"
pg_ctl -D /tmp/db -w stop
```
