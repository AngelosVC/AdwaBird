import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sync
import theme


class ThemeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.profile = self.home / "mail box"
        self.chrome = self.profile / "chrome"
        self.chrome.mkdir(parents=True)
        self.prefs = self.profile / "prefs.js"
        self.initial = b'user_pref("example", 1);\n'
        self.prefs.write_bytes(self.initial)
        self.opts = dict(theme.DEFAULTS, accent="#88aaff")
        for obj, key, value in [
            (theme, "HOME", self.home), (theme, "UNITS", self.home / "units"),
            (theme, "ctl", lambda *a: None), (sync, "desktop", lambda: "#112233"),
        ]:
            mock = patch.object(obj, key, value)
            mock.start()
            self.addCleanup(mock.stop)

    def test_find_profiles(self):
        for root in (self.home, self.home / ".var/app/org.mozilla.Thunderbird"):
            base = root / ".thunderbird"
            (base / "abc").mkdir(parents=True)
            (base / "abc/prefs.js").touch()
            (base / "profiles.ini").write_text("[Profile0]\nPath=abc\nName=work\n[Install1]\nDefault=abc\n")
        paths, labels = theme.profiles(self.home)
        self.assertEqual(len(paths), 2)
        self.assertTrue(all(labels[p][1] for p in paths))

    def test_install_update_remove(self):
        f = self.chrome / "userChrome.css"
        css = b'@charset "UTF-8";\nbody {color: red;}\n'
        f.write_bytes(css)
        backup = theme.change(self.profile, self.opts)
        self.assertEqual((backup / "userChrome.css").read_bytes(), css)
        f.write_bytes(f.read_bytes() + b"/* new */")
        theme.change(self.profile, dict(self.opts, tint=False, tabs=False, scheme=1, rounded=False, spaces=False))
        self.assertEqual(f.read_bytes().count(theme.IMPORT), 1)
        sheet = (self.chrome / "gnome/adwaita.css").read_text()
        self.assertNotIn("@SCHEME@", sheet)
        self.assertNotIn("var(--g-tint)", sheet)
        self.assertNotIn(".tabmail-tab", sheet)
        self.assertIn("color-scheme: light !important", sheet)
        self.prefs.write_bytes(self.prefs.read_bytes() + b'// later\n')
        theme.change(self.profile)
        self.assertEqual(f.read_bytes(), css + b"/* new */")
        self.assertEqual(self.prefs.read_bytes(), self.initial + b'// later\n')
        self.assertFalse((self.chrome / "userContent.css").exists())
        self.assertFalse((self.chrome / "gnome").exists())

    def test_preexisting_preference(self):
        for value in (b"true", b"false"):
            before = self.initial + theme.ENABLE.replace(b"true", value) + b"\n"
            self.prefs.write_bytes(before)
            theme.change(self.profile, self.opts)
            self.assertIn(theme.ENABLE, self.prefs.read_bytes())
            theme.change(self.profile)
            self.assertEqual(self.prefs.read_bytes(), before)

    def test_lock(self):
        with subprocess.Popen([sys.executable, "-c",
                "import sys,fcntl;f=open(sys.argv[1],'a');fcntl.lockf(f,fcntl.LOCK_EX);print(1,flush=True);input()",
                self.profile / ".parentlock"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
            self.assertTrue(proc.stdout.readline())
            with self.assertRaises(BlockingIOError):
                theme.change(self.profile, self.opts)
            proc.communicate(input=b'\n')

    def test_foreign_files(self):
        (self.chrome / "gnome").mkdir()
        with self.assertRaises(FileExistsError):
            theme.change(self.profile, self.opts)
        (self.chrome / "gnome").rmdir()
        (self.chrome / "userContent.css").symlink_to(self.prefs)
        with self.assertRaises(FileExistsError):
            theme.change(self.profile, self.opts)
        self.assertEqual(self.prefs.read_bytes(), self.initial)

    def test_modified_sheet(self):
        theme.change(self.profile, self.opts)
        (self.chrome / "gnome/adwaita.css").write_text("/* changes */")
        with self.assertRaises(FileExistsError):
            theme.change(self.profile)

    def test_sync(self):
        theme.change(self.profile, dict(self.opts, accent="", live=True))
        self.assertEqual(len(list(theme.UNITS.glob("*.path"))), 1)
        self.assertIn("#112233", (self.chrome / "gnome/acento.css").read_text())
        theme.change(self.profile)
        self.assertFalse(list(theme.UNITS.glob("*")))

    def test_rollback(self):
        with patch.object(theme, "start", side_effect=OSError):
            with self.assertRaises(OSError):
                theme.change(self.profile, dict(self.opts, accent="", live=True))
        self.assertEqual(self.prefs.read_bytes(), self.initial)
        self.assertFalse((self.chrome / "userChrome.css").exists())
        self.assertFalse(theme.state(self.profile))

    def test_colors(self):
        self.assertEqual(sync.ink("#000000"), "white")
        self.assertEqual(sync.ink("#ffffff"), "black")
        with self.assertRaises(ValueError):
            sync.palette(dict(self.opts, accent="red;"))

    def test_legacy(self):
        folder = self.chrome / "gnome"
        folder.mkdir()
        (self.profile / "gnome-backup").mkdir()
        (self.profile / "gnome-backup/prefs.js").write_bytes(self.initial)
        self.prefs.write_bytes(self.initial + theme.ENABLE + b"\n")
        for f in theme.FILES:
            (self.chrome / f).write_bytes(theme.IMPORT)
        (folder / "tema.py").touch()
        (folder / "adwaita.css").touch()
        theme.UNITS.mkdir()
        watch, service = theme.unit_paths(theme.LEGACY)
        watch.touch()
        service.write_text(str(folder / "tema.py"))
        hashes = ["21cb999650faf36c87845bef2a60f5d455bdb53cac08a45e1c50258e05538235",
                  "b086960337787dded58a535d65eb1252de5a00404d7e32bec7e6b7987b60a549"]
        with patch.object(theme, "digest", side_effect=hashes):
            theme.change(self.profile)
        self.assertEqual(self.prefs.read_bytes(), self.initial)
        self.assertFalse(watch.exists())
        self.assertFalse(folder.exists())
