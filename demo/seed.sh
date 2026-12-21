set -eu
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
    cp -R examples/suites examples/resources /tmp/upgrade/
    git -C /tmp/upgrade add .
    git -C /tmp/upgrade -c user.name=Demo -c user.email=demo@localhost commit -qm Referenzsuite
    git -C /tmp/upgrade push -q origin main
  fi
fi
