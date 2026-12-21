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
