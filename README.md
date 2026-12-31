<p align="center"><img src="data/io.github.AngelosVC.AdwaBird.svg" width="94" alt=""></p>
<h1 align="center">AdwaBird</h1>
<p align="center">A GNOME theme manager for Thunderbird on Linux · <a href="README.es.md">Español</a></p>

<p align="center">
  <img width="44%" src="screenshots/light.png" alt="Light appearance and profile settings">
  <img width="44%" src="screenshots/dark.png" alt="Dark appearance with live accent enabled">
</p>

Preview a color, choose a profile and apply a GNOME-inspired theme. AdwaBird styles the mail window, tabs, folders, search field, message header and compose controls. The preview uses sample shapes and never displays your mail.

## Install

Requires Linux, Python 3.10+, PyGObject, GTK 4.10+, libadwaita 1.5+ and librsvg. Tested with Thunderbird 162 on CachyOS. Thunderbird's default theme is recommended. Internal selectors may change in other versions.

Download and extract `adwabird-1.0.0.tar.gz` from [Releases](https://github.com/AngelosVC/AdwaBird/releases/latest), or clone the repository. In the extracted directory:

```sh
sh install.sh
```

Launch **AdwaBird** from GNOME or run `~/.local/bin/adwabird`. No root access is required. For a source checkout, `python3 app.py` also works.

To override the desktop language, store `es` or `en` in `~/.config/adwabird/language` and reopen the app. Delete that file to follow the desktop again.

| Distribution | Dependencies |
| --- | --- |
| Arch / CachyOS | `sudo pacman -S python-gobject gtk4 libadwaita librsvg` |
| Ubuntu 24.04 | `sudo apt install python3-gi gir1.2-adw-1 librsvg2-common` |
| Fedora | `sudo dnf install python3-gobject gtk4 libadwaita librsvg2` |

On Arch, the release also includes a package for `pacman -U` and a `PKGBUILD`. To build it locally, place the release `PKGBUILD` and tarball together and run `makepkg -si`. Choose either a system package or a local install.

## Use

1. Start Thunderbird once to create a profile. **Quit Thunderbird** before changing the theme.
2. Select your profile. AdwaBird reads `profiles.ini` in standard native and `org.mozilla.Thunderbird` Flatpak locations. Hover over the profile to check its path. Flatpak discovery is supported, but end-to-end testing was on a native installation.
3. Choose system, light or dark mode. Use GNOME colors, a custom color, or automatic detection (ChromaLeon first, then GNOME). Adjust tint, tab styling, corners and the spaces toolbar. The preview is an approximation.
4. Click **Install theme** or **Apply changes** and reopen Thunderbird. The app itself follows your desktop language (English or Spanish).

### Optional live accent

For automatic colors, turn on **Live accent** and apply. This requires a systemd user session. AdwaBird installs a per-profile `.path` unit that watches `~/.config/gtk-4.0/custom-accent.css` and the user dconf database. A short-lived Python helper writes validated colors to `chrome/gnome/acento.css`. The app can stay closed.

For already-open windows, install `AdwaBird.xpi` in Thunderbird via **Add-ons → ⚙ → Install Add-on From File**. The folder button exports the bundled extension; the same code is available under `extension/`. Thunderbird requires **full access** for the experimental stylesheet API. Only install it if you trust the code. It checks the local color file every 1.2 seconds, updates interface colors and makes no network requests. Regular styling works without the extension. Layout or preference changes still require closing Thunderbird.

## Remove or recover

- Quit Thunderbird, choose the profile, click **Uninstall theme** and confirm. This removes AdwaBird's imports, managed styles and sync service and restores the previous custom stylesheet preference. The add-on retains its permissions until removed separately in Thunderbird's Add-ons Manager.
- AdwaBird enables `toolkit.legacyUserProfileCustomizations.stylesheets`, which can activate any existing profile CSS. Review those files before installing. Existing CSS is preserved; conflicting rules can affect the result. The app refuses to overwrite unknown `chrome/gnome` directories or manually edited managed theme sheets.
- Private backups are retained in `<profile>/adwabird-backups/`. They may contain sensitive preferences. Do not upload them. With Thunderbird closed, use the relevant backup to recover specific files if necessary. Avoid restoring an entire old `prefs.js` after unrelated settings have changed.
- To remove the local **application**, run `sh install.sh --remove` in the source directory. For the Arch package use `sudo pacman -R adwabird`. Remove each theme first if you also want its synchronization stopped.

## Development

```sh
python3 -m unittest discover -s tests
python3 tests/gui.py
sh build.sh
```

The GUI test requires a display. The build produces a source archive, extension, Arch recipe with checksum and `SHA256SUMS` in `dist/`. CI builds these artifacts on pushes and pull requests.

GPL-3.0-only. Independent community project, unaffiliated with Thunderbird or GNOME.
