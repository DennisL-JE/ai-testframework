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
