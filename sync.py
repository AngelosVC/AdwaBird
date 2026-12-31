"""Generate a small, validated color sheet from desktop settings."""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ACCENTS = {
    "blue": "#3584e4", "teal": "#2190a4", "green": "#3a944a",
    "yellow": "#c88800", "orange": "#ed5b00", "red": "#e62d42",
    "pink": "#d56199", "purple": "#9141ac", "slate": "#6f8396",
}
GTK = Path.home() / ".config/gtk-4.0/custom-accent.css"


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if path.is_symlink():
        raise ValueError(f"Symlink: {path.name}")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data.encode() if isinstance(data, str) else data)
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def desktop():
    if GTK.is_file():
        match = re.search(r"@define-color\s+accent_bg_color\s+(#[\da-fA-F]{6});", GTK.read_text())
        if match:
            return match[1]
    try:
        name = subprocess.check_output(
            ["gsettings", "get", "org.gnome.desktop.interface", "accent-color"],
            text=True, stderr=subprocess.DEVNULL, timeout=2).strip("'\n ")
    except (OSError, subprocess.SubprocessError):
        name = "blue"
    return ACCENTS.get(name, ACCENTS["blue"])


def ink(color):
    channels = [int(color[i:i+2], 16) / 255 for i in (1, 3, 5)]
    lum = sum(w * (c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
              for w, c in zip((.2126, .7152, .0722), channels))
    return "black" if lum > .179 else "white"


def palette(options):
    color = options["accent"] or desktop()
    if not re.fullmatch("#[0-9a-fA-F]{6}", color):
        raise ValueError("Invalid RGB")
    tint = color if options["tint"] else "light-dark(#ffffff, #27272a)"
    return f"""/* {'live' if options['live'] else 'static'} */
@-moz-document url-prefix("chrome://messenger/content/"), url-prefix("about:3pane"),
url-prefix("about:message"), url-prefix("about:addressbook") {{
:root {{
  --g-accent: {color};
  --g-on-accent: {ink(color)};
  --g-tint: {tint};
}}
}}
"""


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    settings = json.loads((folder / "adwabird.json").read_text())["options"]
    if settings["live"] and not settings["accent"]:
        atomic(folder / "acento.css", palette(settings))
