set -eu
chown 1000:1000 /jobs
if [ ! -e /remote/orders.git ]; then
  cd /tmp
  git init -q -b main seed
  cp -R /src/examples/. seed/
  git -C seed add .
  git -C seed -c user.name=Demo -c user.email=demo@localhost commit -qm Referenz
  git clone -q --bare seed /remote/new.git
  mv /remote/new.git /remote/orders.git
fi
# Upgrade nur des unveränderten T01-Startbestands, dabei alle Commits erhalten.
if [ "$(git --git-dir=/remote/orders.git ls-tree -r --name-only HEAD)" = "README.md" ]; then
  git clone -q /remote/orders.git /tmp/upgrade
  if cmp -s /tmp/upgrade/README.md examples/README.md; then
    cp -R /src/examples/suites /src/examples/resources /src/examples/managed /tmp/upgrade/
    git -C /tmp/upgrade add .
    git -C /tmp/upgrade -c user.name=Demo -c user.email=demo@localhost commit -qm Referenzsuite
    git -C /tmp/upgrade push -q origin main
  fi
fi

if ! git --git-dir=/remote/orders.git cat-file -e HEAD:managed 2>/dev/null; then
  git clone -q /remote/orders.git /tmp/managed
  cp -R /src/examples/managed /tmp/managed/
  git -C /tmp/managed add managed
  git -C /tmp/managed -c user.name=Demo -c user.email=demo@localhost commit -qm Webreferenz
  git -C /tmp/managed push -q origin main
fi

if git --git-dir=/remote/orders.git cat-file -e main:managed/read.robot 2>/dev/null && [ "$(git --git-dir=/remote/orders.git show main:managed/read.robot | sha256sum | cut -d' ' -f1)" = "fb249cadfb6fbca4f25842ea9ba0bb1355554400b99ba463015dd0985ce85a5a" ]; then
  delta=$(mktemp -d)
  git clone -q --branch main /remote/orders.git "$delta"
  cp /src/examples/managed/read.robot "$delta/managed/"
  git -C "$delta" add managed/read.robot
  git -C "$delta" -c user.name=Demo -c user.email=demo@localhost commit -qm Auftragsdetails
  git -C "$delta" push -q origin main
  rm -rf "$delta"
fi
if [ "$(git --git-dir=/remote/orders.git show main:managed/demo.robot | sha256sum | cut -d' ' -f1)" = "b80791860ac66705b96ca6f8bd3b140050330e33eb4e3c5fd362dbd57efd8f85" ] && [ "$(git --git-dir=/remote/orders.git show main:managed/demo.json | sha256sum | cut -d' ' -f1)" = "df9b2d0fd531540cf186bb7caaac8318a7d84fb77231f4bd9e0042e1025be272" ] && ! git --git-dir=/remote/orders.git cat-file -e main:managed/read.json 2>/dev/null; then
  extra=$(mktemp -d)
  git clone -q --branch main /remote/orders.git "$extra"
  cp /src/examples/managed/demo.robot /src/examples/managed/demo.json /src/examples/managed/read.json "$extra/managed/"
  git -C "$extra" add managed
  git -C "$extra" -c user.name=Demo -c user.email=demo@localhost commit -qm Fachprüfungen
  git -C "$extra" push -q origin main
  rm -rf "$extra"
fi
if ! git --git-dir=/remote/orders.git cat-file -e main:managed/booking.robot 2>/dev/null && ! git --git-dir=/remote/orders.git cat-file -e main:managed/booking.json 2>/dev/null; then
  booking=$(mktemp -d)
  git clone -q --branch main /remote/orders.git "$booking"
  cp /src/examples/managed/booking.* "$booking/managed/"
  git -C "$booking" add managed
  git -C "$booking" -c user.name=Demo -c user.email=demo@localhost commit -qm Buchungssimulation
  git -C "$booking" push -q origin main
  rm -rf "$booking"
fi
managed_hash=$(git --git-dir=/remote/orders.git show main:managed/demo.robot | sha256sum | cut -d' ' -f1)
if [ "$managed_hash" = "4c0af344d22908e18627fb959cca17586e80c7eb5263bfe11d1e5bf115291e8c" ] && [ "$(git --git-dir=/remote/orders.git show main:managed/handoff.py | sha256sum | cut -d' ' -f1)" = "bbb93363acb20a529b06ba1a639b4761868e2ef5346a8646ff6f1de05e5ea84b" ]; then
  upgrade=$(mktemp -d)
  git clone -q --branch main /remote/orders.git "$upgrade"
  cp /src/examples/managed/* "$upgrade/managed/"
  git -C "$upgrade" add managed
  git -C "$upgrade" -c user.name=Demo -c user.email=demo@localhost commit -qm Scope
  git -C "$upgrade" push -q origin main
  rm -rf "$upgrade"
fi
if [ "$managed_hash" = "622a078ee71a720450a52cc02a5b18c0919d7c1e702d891fb97f73d144db7a2e" ] || [ "$managed_hash" = "003b8133ae6daa08030fa15371b86b1f5f7986b9ed357c3cf0e4441612093a38" ]; then
  update=$(mktemp -d)
  git clone -q --branch main /remote/orders.git "$update"
  cp /src/examples/managed/* "$update/managed/"
  git -C "$update" add managed
  git -C "$update" -c user.name=Demo -c user.email=demo@localhost commit -qm Kundenreferenz
  git -C "$update" push -q origin main
  rm -rf "$update"
fi
# Eigener Entwurfszweig, keine Aktivierung durch den Git-Import.
if ! git --git-dir=/remote/orders.git show-ref --verify --quiet refs/heads/catalog; then
  git clone -q /remote/orders.git /tmp/catalog
  cd /tmp/catalog
  git checkout -q --orphan catalog
  if [ ! -f catalog/settings.json ]; then
    cp -R /src/examples/catalog .
    if [ "$(sha256sum resources/auftrag.resource | cut -d' ' -f1)" = "8a13335d39fde4ce299a697dbfd4b08818c1881b44db3dfa06318ad190e598b5" ]; then
      cp /src/examples/resources/auftrag.resource resources/
    fi
    cp /src/examples/resources/basis.resource resources/
    cp -R /src/examples/resources/v2 resources/
    cp /src/examples/suites/bestand.* suites/
  fi
  git add .
  git -c user.name=Demo -c user.email=demo@localhost commit -qm Katalog
  git push -q origin catalog
fi
# Nur bekannte, unveränderte Beispiel-Ressourcen auf parametrierbare Sollwerte heben.
# Bestehende Commits und aktive Stände bleiben unverändert.
params=$(mktemp -d)
trap 'rm -rf "$params"' EXIT
git clone -q --branch catalog /remote/orders.git "$params"
cd "$params"
if [ -f resources/auftrag.resource ] && [ "$(sha256sum resources/auftrag.resource | cut -d' ' -f1)" = "f33e8d4d0ca529f0c775fced07a0fe64c848e193196b6bcce0f56c7fd6e8c0aa" ]; then
  cp /src/examples/resources/auftrag.resource resources/auftrag.resource
fi
if [ -f resources/kunden.resource ] && [ "$(sha256sum resources/kunden.resource | cut -d' ' -f1)" = "61cb5df6a8f470cb8655654aae3ced8f902a8cffc7c190726051cc58b0f790b5" ]; then
  cp /src/examples/resources/kunden.resource resources/kunden.resource
fi
if [ -f resources/v2/auftrag.resource ] && [ "$(sha256sum resources/v2/auftrag.resource | cut -d' ' -f1)" = "61031d7b762d8b574813b4681c0ab65876513647100f6f43b1168e4ecd8b31cf" ]; then
  cp /src/examples/resources/v2/auftrag.resource resources/v2/auftrag.resource
fi
if [ "$(sha256sum resources/kunden.resource | cut -d' ' -f1)" = "19fd4799db7513c8cf9f6b4dbb1b354c3715607a4de18b2d44b0ca7f4d0ddf14" ]; then
  cp /src/examples/resources/kunden.resource resources/kunden.resource
fi
if ! git diff --quiet -- resources; then
  git add resources
  git -c user.name=Demo -c user.email=demo@localhost commit -qm Sollwerte
  git push -q origin catalog
fi
if ! git --git-dir=/remote/orders.git show-ref --verify --quiet refs/heads/settings; then
  settings=$(mktemp -d)
  git init -q -b settings "$settings"
  cp /src/examples/settings.json "$settings/"
  git -C "$settings" add settings.json
  git -C "$settings" -c user.name=Demo -c user.email=demo@localhost commit -qm Umgebungen
  git -C "$settings" push -q /remote/orders.git settings
  rm -rf "$settings"
fi
if ! git --git-dir=/remote/orders.git show-ref --verify --quiet refs/heads/scopes; then
  scopes=$(mktemp -d)
  git init -q -b scopes "$scopes"
  cp /src/examples/scopes.json "$scopes/"
  git -C "$scopes" add scopes.json
  git -C "$scopes" -c user.name=Demo -c user.email=demo@localhost commit -qm Scopes
  git -C "$scopes" push -q /remote/orders.git scopes
  rm -rf "$scopes"
fi
if ! git --git-dir=/remote/orders.git show-ref --verify --quiet refs/heads/skills; then
  directory=$(mktemp -d)
  git init -q -b skills "$directory"
  cp /src/deploy/skills.json "$directory/"
  git -C "$directory" add skills.json
  git -C "$directory" -c user.name=Demo -c user.email=demo@localhost commit -qm Fähigkeiten
  git -C "$directory" push -q /remote/orders.git skills
  rm -rf "$directory"
fi
chown -R 1000:1000 /remote/orders.git
