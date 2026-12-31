#!/usr/bin/env python3
import locale
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk
import theme
from sync import ACCENTS, desktop, ink

APP = "io.github.AngelosVC.AdwaBird"
LANGUAGE_FILE = Path(GLib.get_user_config_dir()) / "adwabird/language"
LANGUAGE = (LANGUAGE_FILE.read_text().strip() if LANGUAGE_FILE.is_file() else
            os.getenv("LANGUAGE") or locale.getlocale()[0] or "")
SPANISH = LANGUAGE.startswith("es")


def tr(es, en):
    return es if SPANISH else en


def preview(opts, dark, auto):
    """Draw a compact mail window without accessing the user's messages."""
    accent = opts["accent"] or auto
    dark = opts["scheme"] == 2 or (opts["scheme"] == 0 and dark)
    side, view, text = ("#323236", "#202024", "#fff") if dark else ("#eeedf0", "#fff", "#242428")
    r = 7 if opts["rounded"] else 1
    x = 44 if opts["spaces"] else 9
    y = 68 if opts["tabs"] else 40
    parts = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="368" viewBox="0 0 540 184">
    <defs><clipPath id="window"><rect x="0" y="0" width="540" height="184" rx="14"/></clipPath></defs>
    <g clip-path="url(#window)" fill="{text}">
    <path fill="{side}" d="M0 0H540V184H0Z"/>
    <path fill="{view}" d="M174 {y}H540V184H174Z"/>
    <rect width="540" height="184" fill="{accent}" opacity="{.11 if opts['tint'] else 0}"/>
    <rect x="166" y="9" width="211" height="22" rx="{r*2}" opacity=".09"/>
    <g stroke="{text}" opacity=".64" stroke-width="1.6" fill="none" stroke-linecap="round">
    <path d="M17 15h13m-13 5h13m-13 5h13M453 22h8M485 16v8h-8v-8zM510 16l8 8m0-8-8 8"/>
    <circle cx="182" cy="19" r="4"/><path d="m185 22 3 3"/></g>
    <rect x="196" y="18" width="58" height="4" rx="2" opacity=".22"/>
    <path d="M0 39H540V40H0Z" opacity=".12"/>"""]
    if opts["tabs"]:
        parts.append(f'<rect x="8" y="43" width="160" height="21" rx="{r}" fill="#fff" opacity="{.14 if dark else .85}"/>')
        for i in [0, 1]:
            parts.append(f'<rect x="{49+169*i}" y="51" width="76" height="5" rx="2" opacity=".34"/>')
    if opts["spaces"]:
        parts.append(f'<path d="M36 {y}v120h1V{y}Z" opacity=".12"/>')
        for i in range(4):
            parts.append(f'<rect x="11" y="{y+12+26*i}" width="14" height="14" rx="4" fill="{accent if not i else text}" opacity="{1 if not i else .32}"/>')
    parts.append(f"""<rect x="{x}" y="{y+8}" width="{166-x}" height="23" rx="{r*2}" fill="{accent}"/>
    <path d="M{x+16} {y+19}h10m-5-5v10" stroke="{ink(accent)}" stroke-width="1.7"/>
    <rect x="{x+36}" y="{y+17}" width="52" height="5" rx="2" fill="{ink(accent)}" opacity=".82"/>
    <rect x="{x}" y="{y+38}" width="{166-x}" height="23" rx="{r}" opacity=".1"/>""")
    for i in range(4):
        top = y + 49 + i*24
        parts.append(f'<rect x="{x+11}" y="{top-5}" width="13" height="10" rx="2" opacity=".48"/><rect x="{x+32}" y="{top-2}" width="{57-i*5}" height="5" rx="2" opacity=".36"/>')
        top = y + 21 + i*38
        parts.append(f"""<circle cx="197" cy="{top}" r="10" fill="{[accent,'#7c9bc6','#cb9279','#869e74'][i]}"/>
        <rect x="216" y="{top-8}" width="{[68,89,55,72][i]}" height="6" rx="3" opacity=".57"/>
        <rect x="216" y="{top+4}" width="{[208,171,232,183][i]}" height="5" rx="2" opacity=".2"/>
        <rect x="484" y="{top-7}" width="38" height="5" rx="2" opacity=".25"/>""")
    parts.append(f'<rect x="179" y="{y+3}" width="355" height="36" rx="{r}" fill="{accent}" opacity=".18"/></g></svg>')
    return Gdk.Texture.new_from_bytes(GLib.Bytes.new("".join(parts).encode()))


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="AdwaBird", default_width=548, default_height=778)
        self.loading = True
        self.set_size_request(350, 420)
        self.paths, labels = theme.profiles()
        self.accent = desktop()
        self.overlay = Adw.ToastOverlay()
        self.set_content(self.overlay)
        view = Adw.ToolbarView()
        self.overlay.set_child(view)
        bar = Adw.HeaderBar()
        view.add_top_bar(bar)
        about = Gtk.Button(icon_name="help-about-symbolic", tooltip_text=tr("Acerca de AdwaBird", "About AdwaBird"))
        about.connect("clicked", self.about)
        bar.pack_end(about)
        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=tr("Recargar perfiles", "Reload profiles"))
        refresh.connect("clicked", self.refresh)
        bar.pack_start(refresh)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        view.set_content(scroll)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_start=20,
                      margin_end=20, margin_top=8, margin_bottom=18)
        scroll.set_child(Adw.Clamp(child=box, maximum_size=580))
        self.picture = Gtk.Picture(can_shrink=True, alternative_text=tr("Vista previa", "Preview"))
        self.picture.set_size_request(-1, 138)
        box.append(Gtk.AspectFrame(ratio=540/184, obey_child=False, child=self.picture))
        group = Adw.PreferencesGroup()
        box.append(group)
        self.profile = Adw.ComboRow(title=tr("Perfil de Thunderbird", "Thunderbird profile"),
            model=Gtk.StringList.new([labels[p][0] for p in self.paths]))
        group.add(self.profile)
        self.profile.connect("notify::selected", self.load)
        appearance = Adw.PreferencesGroup(title=tr("Apariencia", "Appearance"))
        box.append(appearance)
        self.scheme = self.combo(appearance, tr("Tema", "Theme"), [
            tr("Sistema", "System"), tr("Claro", "Light"), tr("Oscuro", "Dark")])
        self.colors = ["", *ACCENTS.values()]
        self.color = self.combo(appearance, tr("Color de acento", "Accent color"),
            [tr("Automático", "Automatic"), *(
                ["Azul", "Turquesa", "Verde", "Amarillo", "Naranja", "Rojo", "Rosa", "Morado", "Pizarra"]
                if SPANISH else [k.title() for k in ACCENTS]), tr("Personalizado", "Custom")])
        self.picker = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False), valign=Gtk.Align.CENTER)
        self.color.add_prefix(self.picker)
        self.picker.connect("notify::rgba", self.picked)
        self.switches = {}
        self.toggle(appearance, "tint", tr("Fondos tintados", "Tinted backgrounds"))
        details = Adw.ExpanderRow(title=tr("Detalles de la interfaz", "Interface details"))
        appearance.add(details)
        self.toggle(details, "tabs", tr("Pestañas estilo GNOME", "GNOME tabs"))
        self.toggle(details, "rounded", tr("Esquinas redondeadas", "Rounded corners"))
        self.toggle(details, "spaces", tr("Mostrar barra de espacios", "Show spaces toolbar"))
        live = Adw.PreferencesGroup()
        box.append(live)
        self.toggle(live, "live", tr("Color en tiempo real", "Live accent"))
        self.addon = Adw.ActionRow(title=tr("Complemento de Thunderbird", "Thunderbird add-on"))
        btn = Gtk.Button(icon_name="folder-open-symbolic", valign=Gtk.Align.CENTER,
                         tooltip_text=tr("Mostrar archivo XPI", "Show XPI file"))
        btn.connect("clicked", self.export)
        self.addon.add_suffix(btn)
        self.addon.set_activatable_widget(btn)
        live.add(self.addon)
        actions = Gtk.Box(spacing=10, homogeneous=True, margin_start=16, margin_end=16,
                          margin_top=10, margin_bottom=14)
        self.remove = Gtk.Button(label=tr("Desinstalar tema", "Uninstall theme"),
                                 css_classes=["pill", "error"])
        self.apply = Gtk.Button(css_classes=["pill", "suggested-action"])
        self.remove.connect("clicked", self.confirm)
        self.apply.connect("clicked", lambda *_: self.save(False))
        actions.append(self.remove)
        actions.append(self.apply)
        view.add_bottom_bar(actions)
        self.style = Adw.StyleManager.get_default()
        self.style.connect("notify::dark", self.update)
        self.monitor = Gio.File.new_for_path(str(theme.GTK)).monitor_file(Gio.FileMonitorFlags.NONE, None)
        self.monitor.connect("changed", self.changed)
        source = Gio.SettingsSchemaSource.get_default()
        schema = source.lookup("org.gnome.desktop.interface", True) if source else None
        if schema and schema.has_key("accent-color"):
            self.interface = Gio.Settings.new("org.gnome.desktop.interface")
            self.interface.connect("changed::accent-color", self.changed)
        self.load()

    def changed(self, *_):
        self.accent = desktop()
        self.update()

    def combo(self, group, title, items):
        row = Adw.ComboRow(title=title, model=Gtk.StringList.new(items))
        row.connect("notify::selected", self.update)
        group.add(row)
        return row

    def toggle(self, group, name, title):
        row = Adw.SwitchRow(title=title)
        row.connect("notify::active", self.update)
        self.switches[name] = row
        if isinstance(group, Adw.ExpanderRow):
            group.add_row(row)
        else:
            group.add(row)

    def refresh(self, *_):
        self.loading = True
        self.paths, labels = theme.profiles()
        self.profile.set_model(Gtk.StringList.new([labels[p][0] for p in self.paths]))
        self.accent = desktop()
        self.load()

    def load(self, *_):
        self.loading = True
        self.path = self.paths[self.profile.get_selected()] if self.paths else None
        try:
            current = theme.state(self.path) if self.path else None
            self.installed = bool(current)
            opts = current["options"] if current else theme.DEFAULTS
            self.has_addon = bool(self.path and theme.addon_active(self.path))
            self.profile.set_tooltip_text(str(self.path or ""))
            self.profile.set_subtitle((tr("Tema instalado", "Theme installed") if current else
                tr("Sin tema", "No theme installed")) if self.path else
                tr("Abre Thunderbird una vez y recarga", "Start Thunderbird once, then refresh"))
            self.scheme.set_selected(opts["scheme"])
            self.custom = opts["accent"] or self.accent
            self.color.set_selected(self.colors.index(opts["accent"]) if opts["accent"] in self.colors else len(self.colors))
            for key, row in self.switches.items():
                row.set_active(opts[key])
            self.remove.set_sensitive(bool(current))
            self.apply.set_sensitive(bool(self.path))
            self.apply.set_label(tr("Aplicar cambios", "Apply changes") if current else tr("Instalar tema", "Install theme"))
        except (OSError, ValueError, KeyError, TypeError) as error:
            self.remove.set_sensitive(False)
            self.apply.set_sensitive(False)
            self.message(str(error))
            return
        self.loading = False
        self.update()

    def picked(self, *_):
        if self.loading:
            return
        c = self.picker.get_rgba()
        self.custom = "#" + "".join(f"{round(v*255):02x}" for v in (c.red, c.green, c.blue))
        self.color.set_selected(len(self.colors))
        self.update()

    def update(self, *_):
        if self.loading:
            return
        i = self.color.get_selected()
        color = self.colors[i] if i < len(self.colors) else self.custom
        self.loading = True
        rgba = Gdk.RGBA()
        rgba.parse(color or self.accent)
        self.picker.set_rgba(rgba)
        self.loading = False
        self.switches["live"].set_sensitive(not color)
        live = self.switches["live"].get_active() and not color
        self.switches["live"].set_subtitle(
            tr("Selecciona el acento automático", "Select automatic accent") if color else
            tr("ChromaLeon y GNOME · requiere systemd", "ChromaLeon and GNOME · requires systemd"))
        self.addon.set_visible(live or self.has_addon)
        self.addon.set_subtitle(tr("Activo · gestionar en Thunderbird", "Active · manage in Thunderbird")
            if self.has_addon else tr("Abrir carpeta del XPI para instalarlo", "Open XPI folder to install"))
        self.opts = {k: row.get_active() for k, row in self.switches.items()}
        self.opts.update(scheme=self.scheme.get_selected(), accent=color, live=live)
        self.picture.set_paintable(preview(self.opts, self.style.get_dark(), self.accent))

    def message(self, text):
        dialog = Adw.AlertDialog(heading="AdwaBird", body=text)
        dialog.add_response("ok", tr("Aceptar", "OK"))
        dialog.present(self)

    def confirm(self, *_):
        title = tr("¿Desinstalar tema?", "Uninstall theme?")
        text = tr("Se quitará el tema de este perfil y se detendrá su sincronización. Tus mensajes y cuentas se conservarán.",
                  "This removes the theme from this profile and stops its sync. Messages and accounts are preserved.")
        if self.has_addon:
            text += tr(" El complemento seguirá instalado y conservará sus permisos. Puedes eliminarlo en Thunderbird → Complementos.",
                       " The add-on will remain installed with its permissions. Remove it in Thunderbird → Add-ons.")
        dialog = Adw.AlertDialog(heading=title, body=text)
        dialog.add_response("cancel", tr("Cancelar", "Cancel"))
        dialog.add_response("remove", tr("Desinstalar", "Uninstall"))
        dialog.set_response_appearance("remove", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")
        dialog.connect("response", lambda _, r: self.save(True) if r == "remove" else None)
        dialog.present(self)

    def save(self, removing):
        try:
            theme.change(self.path, None if removing else self.opts)
        except BlockingIOError:
            self.message(tr("Cierra Thunderbird y vuelve a intentarlo.", "Quit Thunderbird and try again."))
            return
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            self.message(tr("No se pudo completar el cambio. ", "Could not complete the change. ") + str(e))
            return
        self.load()
        self.overlay.add_toast(Adw.Toast(title=tr("Tema desinstalado", "Theme uninstalled") if removing
            else tr("Tema aplicado. Abre Thunderbird.", "Theme applied. Start Thunderbird.")))
        if not removing and self.opts["live"] and not self.has_addon:
            self.export()

    def export(self, *_):
        try:
            path = Path(GLib.get_user_cache_dir()) / "adwabird"
            path.mkdir(parents=True, exist_ok=True)
            xpi = path / "AdwaBird.xpi"
            with zipfile.ZipFile(xpi, "w") as package:
                for file in sorted((theme.BASE / "extension").glob("*.*")):
                    package.write(file, file.name)
            Gtk.FileLauncher(file=Gio.File.new_for_path(str(xpi))).open_containing_folder(self, None, None)
            self.message(tr("En Thunderbird abre Complementos → ⚙ → Instalar complemento desde archivo y selecciona AdwaBird.xpi. La API experimental requiere acceso completo. El código local solo lee los colores del tema y actualiza la interfaz.",
                "In Thunderbird go to Add-ons → ⚙ → Install Add-on From File and choose AdwaBird.xpi. The experiment API requires full access. The local code only reads theme colors and updates the interface.") + "\n\n" + str(xpi))
        except OSError as e:
            self.message(str(e))

    def about(self, *_):
        Adw.AboutDialog(application_name="AdwaBird", application_icon=APP, version="1.0.0",
            developer_name="AngelosVC", license_type=Gtk.License.GPL_3_0_ONLY,
            comments=tr("Temas de GNOME para Thunderbird", "GNOME themes for Thunderbird")).present(self)


if __name__ == "__main__":
    app = Adw.Application(application_id=APP)
    app.connect("activate", lambda a: (a.get_active_window() or Window(a)).present())
    sys.exit(app.run(sys.argv))
