"""Smoke test the real buttons against a disposable, isolated profile."""
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app

app.Adw.init()
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    (p / "prefs.js").touch()
    with patch.object(app.theme, "profiles", return_value=([p], {p: ("Demo", True)})):
        w = app.Window(None)
        w.present()
        w.color.set_selected(1)
        w.apply.emit("clicked")
        assert w.remove.get_sensitive()
        w.remove.emit("clicked")
        dialog = w.get_visible_dialog()
        assert dialog.get_default_response() == "cancel"
        dialog.emit("response", "remove")
        assert not w.remove.get_sensitive()
        assert not (p / "chrome/gnome").exists()
        w.destroy()
