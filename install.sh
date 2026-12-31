#!/bin/sh
set -eu
cd "$(dirname "$0")"
prefix=${PREFIX:-"$HOME/.local"}
root=${DESTDIR:-}$prefix
id=io.github.AngelosVC.AdwaBird
lib=$root/lib/adwabird
desktop=$root/share/applications/$id.desktop
icon=$root/share/icons/hicolor/scalable/apps/$id.svg
if [ "${1:-}" = "--remove" ]; then
    rm -f "$root/bin/adwabird" "$desktop" "$icon" \
        "$lib/"app.py "$lib/"theme.py "$lib/"sync.py "$lib/data/adwaita.css" \
        "$lib/extension/"api.js "$lib/extension/"background.js \
        "$lib/extension/"manifest.json "$lib/extension/"schema.json
    rmdir "$lib/data" "$lib/extension" "$lib" 2>/dev/null || :
    exit 0
fi
if [ -z "${DESTDIR:-}" ]; then
    /usr/bin/python3 -c 'import gi; gi.require_version("Gtk","4.0"); gi.require_version("Adw","1"); from gi.repository import Adw,Gtk; assert Adw.get_minor_version()>=5 and Gtk.get_minor_version()>=10, "Requires GTK 4.10 and libadwaita 1.5"'
fi
install -d "$lib/data" "$lib/extension" "$root/bin"
install -m644 app.py theme.py sync.py "$lib"
install -m644 data/adwaita.css "$lib/data"
install -m644 extension/*.js extension/*.json "$lib/extension"
install -Dm644 "data/$id.svg" "$icon"
install -Dm644 "data/$id.desktop" "$desktop"
cat > "$root/bin/adwabird" <<'EOF'
#!/bin/sh
exec /usr/bin/python3 -B "$(dirname "$(readlink -f "$0")")/../lib/adwabird/app.py" "$@"
EOF
chmod 755 "$root/bin/adwabird"
if [ "$prefix" != "/usr" ]; then
    /usr/bin/python3 - "$desktop" "$prefix" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
cmd = sys.argv[2] + '/bin/adwabird'
for c in ('\\', '"', '`', '$'):
    cmd = cmd.replace(c, '\\' + c)
cmd = cmd.replace('\\', '\\\\').replace('%', '%%')
path.write_text(path.read_text().replace('Exec=adwabird', f'Exec="{cmd}"'))
PY
fi
