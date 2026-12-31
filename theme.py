"""Profile discovery, reversible edits and per-profile desktop integration."""
import configparser
import contextlib
import fcntl
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from sync import GTK, atomic, palette

BASE = Path(__file__).resolve().parent
HOME = Path.home()
UNITS = HOME / ".config/systemd/user"
DEFAULTS = dict(scheme=0, accent="", tint=True, tabs=True, rounded=True, spaces=True, live=False)
IMPORT = b'@import url("gnome/adwaita.css");\n'
PREF = b'toolkit.legacyUserProfileCustomizations.stylesheets'
ENABLE = b'user_pref("' + PREF + b'", true);'
PREF_RX = re.compile(rb'(?m)^user_pref\("' + re.escape(PREF) + rb'",\s*(true|false)\);[ \t]*\r?$')
ADDON = "acento-gnome@thunderbird.local"
FILES = ("userChrome.css", "userContent.css")
LEGACY = "thunderbird-gnome-accent"


def profiles(home=HOME):
    found = {}
    for flatpak, root in [(False, home), (True, home / ".var/app/org.mozilla.Thunderbird")]:
        for directory in (".thunderbird", ".config/thunderbird"):
            base = root / directory
            parser = configparser.ConfigParser(interpolation=None)
            try:
                parser.read(base / "profiles.ini")
            except (configparser.Error, UnicodeError):
                continue
            defaults = {s.get("Default") for s in parser.values() if s.name.startswith("Install")}
            for s in parser.values():
                if not s.name.startswith("Profile") or not s.get("Path"):
                    continue
                p = (base / s["Path"]).resolve()
                if (p / "prefs.js").is_file():
                    label = s.get("Name", p.name) + (" · Flatpak" if flatpak else "")
                    found[p] = (label, s["Path"] in defaults)
    return sorted(found, key=lambda p: (not found[p][1], found[p][0])), found


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""


def state(profile):
    folder = profile / "chrome/gnome"
    config = folder / "adwabird.json"
    if config.exists():
        data = json.loads(config.read_text())
        if data.get("format") != 1 or set(data["options"]) != set(DEFAULTS):
            raise ValueError("adwabird.json")
        return data
    # Identify the original local edition without embedding a profile name.
    if (digest(folder / "tema.py") == "21cb999650faf36c87845bef2a60f5d455bdb53cac08a45e1c50258e05538235"
            and digest(folder / "adwaita.css") == "b086960337787dded58a535d65eb1252de5a00404d7e32bec7e6b7987b60a549"
            and (profile / "gnome-backup/prefs.js").exists()):
        return dict(legacy=True, options=dict(DEFAULTS, live=True), old=None, created=list(FILES))
    return None


def addon_active(profile):
    try:
        return any(a["id"] == ADDON and a.get("active")
                   for a in json.loads((profile / "extensions.json").read_text())["addons"])
    except (OSError, ValueError, KeyError):
        return False


def render(opts):
    css = (BASE / "data/adwaita.css").read_text()
    css = css.replace("@SCHEME@", ["light dark", "light", "dark"][opts["scheme"]])
    if not opts["tabs"]:
        css = re.sub(r"/\* tabs-start \*/.*?/\* tabs-end \*/", "", css, flags=re.S)
        css = re.sub(r"(?m)^ +--tabs-toolbar-.*\n", "", css)
    if not opts["rounded"]:
        css = re.sub(r"(?:--button-|--listbox-)?border-radius: [0-9]+(?:px|%)? !important;",
                     lambda m: m[0].split(":")[0] + ": 0 !important;", css)
    if not opts["spaces"]:
        css = css.replace("/* options */", """
  #spacesToolbar { display: none !important; }
  #spacesPinnedButton { display: flex !important; }
  :root { --spaces-total-width: 0px !important; }""")
    if not opts["tint"]:
        css = re.sub(r"color-mix\(in srgb, (light-dark\([^)]+\)) 90%, var\(--g-tint\)\)", r"\1", css)
    return css


@contextlib.contextmanager
def locked(profile):
    path = profile / ".parentlock"
    with os.fdopen(os.open(path, os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600), "r+") as f:
        fcntl.lockf(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def ctl(*args):
    subprocess.run(["systemctl", "--user", *args], check=True, capture_output=True, timeout=12)


def quote(path):
    return '"' + str(path).replace("\\", "\\\\").replace('"', '\\"').replace("%", "%%").replace("$", "$$") + '"'


def unit_paths(name):
    return (UNITS / (name + ".path"), UNITS / (name + ".service"))


def enabled(name):
    return (UNITS / "default.target.wants" / (name + ".path")).is_symlink()


def stop(name):
    ctl("disable", "--now", name + ".path")
    ctl("stop", name + ".service")


def start(name):
    ctl("daemon-reload")
    ctl("enable", "--now", name + ".path")
    ctl("start", name + ".service")


def change(profile, options=None):
    """None uninstalls. Keep backups private and undo a partial write on error."""
    with locked(profile):
        return _change(profile, options)


def _change(p, opts):
    current = state(p)
    chrome = p / "chrome"
    folder = chrome / "gnome"
    prefs = p / "prefs.js"
    custom = p / "user.js"
    pref_text = prefs.read_bytes()
    if not current and (opts is None or folder.exists()):
        raise FileExistsError("chrome/gnome")
    if current and current.get("css") and digest(folder / "adwaita.css") != current["css"]:
        raise FileExistsError("adwaita.css")
    if current and any((chrome / f).is_file() and IMPORT.strip() in (chrome / f).read_bytes()
                       and IMPORT not in (chrome / f).read_bytes() for f in FILES):
        raise FileExistsError("CSS import")
    if opts and custom.exists() and any(m[1] == b"false" for m in PREF_RX.finditer(custom.read_bytes())):
        raise FileExistsError("user.js")
    if any(ord(c) < 32 for c in str(p)):
        raise ValueError("profile")
    name = "adwabird-" + hashlib.sha256(os.fsencode(p)).hexdigest()[:16]
    helper = HOME / ".local/share/adwabird-sync" / (name + ".py")
    watch, service = unit_paths(name)
    legacy = bool(current and current.get("legacy"))
    previous = LEGACY if legacy else name
    old_units = unit_paths(previous)
    live = bool(opts and opts["live"] and not opts["accent"])
    if not current or legacy:
        if any(f.exists() for f in (watch, service, helper)):
            raise FileExistsError(name)
    if legacy and old_units[1].exists() and str(folder / "tema.py") not in old_units[1].read_text():
        raise FileExistsError(LEGACY)
    if not legacy and service.exists() and str(helper) not in service.read_text():
        raise FileExistsError(name)
    managed = [prefs, *(chrome / f for f in FILES),
               *(folder / f for f in ("adwaita.css", "acento.css", "adwabird.json"))]
    if legacy:
        managed.append(folder / "tema.py")
    if live or any(f.exists() for f in old_units) or helper.exists():
        managed.extend([watch, service, helper, *old_units])
    if any(f.is_symlink() for f in [chrome, folder, *managed]):
        raise FileExistsError("Symlink")
    original = {f: f.read_bytes() if f.exists() else None for f in managed}
    match = PREF_RX.search(pref_text)
    data = current or dict(old=match[0].decode() if match else None,
                           created=[f for f in FILES if original[chrome / f] is None])
    changes = {}
    for filename in FILES:
        f = chrome / filename
        before = original[f] or b""
        if not current and IMPORT.strip() in before:
            raise FileExistsError(filename)
        if opts and IMPORT not in before:
            pos = 3 if before.startswith(b"\xef\xbb\xbf") else 0
            charset = re.match(rb'@charset\s+"[^"]+";\s*', before[pos:])
            if charset:
                pos += charset.end()
            changes[f] = before[:pos] + IMPORT + before[pos:]
        elif not opts and IMPORT in before:
            rest = before.replace(IMPORT, b"", 1)
            changes[f] = None if not rest and filename in data["created"] else rest
    if opts:
        if match:
            changes[prefs] = PREF_RX.sub(ENABLE, pref_text)
        else:
            if pref_text and not pref_text.endswith(b"\n"):
                raise ValueError("prefs.js: missing newline")
            changes[prefs] = pref_text + ENABLE + b"\n"
        changes[folder / "adwaita.css"] = render(opts)
        changes[folder / "acento.css"] = palette(opts)
        changes[folder / "adwabird.json"] = json.dumps(dict(
            format=1, options=opts, created=data["created"], old=data["old"],
            css=hashlib.sha256(changes[folder / "adwaita.css"].encode()).hexdigest()))
    else:
        if match and match[1] == b"true":
            old = data["old"]
            if old and (not PREF_RX.fullmatch(old.encode()) or "\n" in old):
                raise ValueError("adwabird.json")
            changes[prefs] = (PREF_RX.sub(lambda _: old.encode(), pref_text) if old else
                              pref_text.replace(match[0] + b"\n", b"", 1))
        for filename in ("adwaita.css", "acento.css", "adwabird.json"):
            changes[folder / filename] = None
    if legacy:
        changes[folder / "tema.py"] = None
    if any(f.exists() for f in old_units) or helper.exists():
        changes.update(dict.fromkeys(old_units))
        changes[helper] = None
    if live:
        changes[helper] = (BASE / "sync.py").read_bytes()
        target = str(GTK).replace("%", "%%")
        changes[watch] = f"""[Unit]
Description=AdwaBird color changes
[Path]
PathChanged={target}
PathChanged=%h/.config/dconf/user
[Install]
WantedBy=default.target
"""
        changes[service] = f"""[Unit]
Description=AdwaBird color synchronization
[Service]
Type=oneshot
ExecStart=/usr/bin/python3 {quote(helper)} {quote(folder)}
"""
    root = p / "adwabird-backups"
    if root.is_symlink():
        raise FileExistsError(root.name)
    root.mkdir(mode=0o700, exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=root))
    for f, content in original.items():
        if content is not None:
            atomic(backup / f.name, content)
    was_enabled = enabled(previous)
    started = False
    try:
        if was_enabled:
            stop(previous)
        for path, value in changes.items():
            if value is None:
                path.unlink(missing_ok=True)
            else:
                atomic(path, value)
        if live:
            started = True
            start(name)
        elif was_enabled:
            ctl("daemon-reload")
    except Exception:
        if started:
            with contextlib.suppress(OSError, subprocess.SubprocessError):
                stop(name)
        for f, content in original.items():
            if content is None:
                f.unlink(missing_ok=True)
            else:
                atomic(f, content)
        if was_enabled:
            start(previous)
        if not current:
            with contextlib.suppress(OSError):
                folder.rmdir()
        raise
    if not opts:
        for directory in (folder, chrome):
            with contextlib.suppress(OSError):
                directory.rmdir()
    return backup
