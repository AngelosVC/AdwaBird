#!/bin/sh
set -eu
cd "$(dirname "$0")"
name=adwabird-1.0.0
mkdir -p dist
tar --sort=name --owner=0 --group=0 --numeric-owner --mtime=@0 \
    --transform="s,^,$name/," -czf "dist/$name.tar.gz" \
    app.py theme.py sync.py data extension install.sh LICENSE README.md README.es.md \
    build.sh PKGBUILD tests/*.py screenshots
python3 - <<'PY'
import zipfile
from pathlib import Path
with zipfile.ZipFile("dist/AdwaBird.xpi", "w") as xpi:
    for path in sorted(Path("extension").glob("*.*")):
        xpi.writestr(zipfile.ZipInfo(path.name), path.read_bytes())
PY
sum=$(sha256sum "dist/$name.tar.gz" | cut -d' ' -f1)
sed "s/'SKIP'/'$sum'/" PKGBUILD > dist/PKGBUILD
(cd dist && sha256sum "$name.tar.gz" AdwaBird.xpi PKGBUILD > SHA256SUMS)
