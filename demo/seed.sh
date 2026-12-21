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
chown -R 1000:1000 /remote/orders.git
