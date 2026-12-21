set -eu
docker run --rm --network none -u 0 -v "$PWD/$1:/previous:ro" "${TARGET_IMAGE:-aitf-app:1}" sh -eu -c '
mkdir /jobs /remote
git init -q -b main /tmp/previous
cp -R /previous/examples/. /tmp/previous/
git -C /tmp/previous add .
git -C /tmp/previous -c user.name=Demo -c user.email=demo@localhost commit -qm Previous
git -C /tmp/previous branch catalog
git clone -q --bare /tmp/previous /remote/orders.git
before=$(git --git-dir=/remote/orders.git rev-parse main)
sh demo/seed.sh
git --git-dir=/remote/orders.git show-ref >/tmp/first
sh demo/seed.sh
git --git-dir=/remote/orders.git show-ref | cmp - /tmp/first
git --git-dir=/remote/orders.git merge-base --is-ancestor "$before" main
for name in scopes settings; do git --git-dir=/remote/orders.git show "$name:$name.json" | cmp - "examples/$name.json"; done
for name in demo.robot handoff.py read.robot booking.robot booking.json; do git --git-dir=/remote/orders.git show "main:managed/$name" | cmp - "examples/managed/$name"; done
git --git-dir=/remote/orders.git show skills:skills.json | cmp - deploy/skills.json
echo Git-Upgrade-OK'
docker run --rm --network none -u postgres -v "$PWD/$1/deploy/migrations:/prior:ro" -v "$PWD/deploy/migrations:/updates:ro" "$(awk '/image: postgres@/{print $2;exit}' deploy/compose.yaml)" sh -eu -c '
initdb -D /tmp/db --no-sync >/dev/null
pg_ctl -D /tmp/db -l /tmp/log -o "-c listen_addresses= -k /tmp" -w start
export PGHOST=/tmp
for migration in /prior/*.sql; do psql -q -v ON_ERROR_STOP=1 -f "$migration"; done
psql -q -v ON_ERROR_STOP=1 -c "insert into account values('\''legacy'\'','\''Fachanwender'\'',ARRAY['\''SAP'\''],true,'\''fixture'\'')"
pg_dump -Fc > /tmp/prior.dump
for migration in /updates/*.sql; do [ -e /prior/$(basename "$migration") ] || psql -q -v ON_ERROR_STOP=1 -f "$migration"; done
psql -Atc "select name,apps from account"
createdb older
pg_restore -e -d older /tmp/prior.dump
psql -At -d older -c "select name,apps from account"
pg_ctl -D /tmp/db -w stop'
