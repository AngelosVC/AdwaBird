/* Solo se admiten colores hexadecimales; nunca se ejecuta ni se importa
 * el contenido del archivo de GTK como código. */
var acento = class extends ExtensionCommon.ExtensionAPI {
  getAPI() {
    return { acento: { iniciar: async () => this.iniciar() } };
  }

  iniciar() {
    if (this.timer) return;
    this.sheets = Cc["@mozilla.org/content/style-sheet-service;1"]
      .getService(Ci.nsIStyleSheetService);
    this.file = PathUtils.join(PathUtils.profileDir, "chrome", "gnome", "acento.css");
    this.timer = Cc["@mozilla.org/timer;1"].createInstance(Ci.nsITimer);
    this.timer.initWithCallback(() => this.actualizar(), 1200, Ci.nsITimer.TYPE_REPEATING_SLACK);
    this.actualizar();
  }

  async actualizar() {
    if (this.busy) return;
    this.busy = true;
    try {
      const stat = await IOUtils.stat(this.file);
      if (this.modified === stat.lastModified) return;
      const text = await IOUtils.readUTF8(this.file, { maxBytes: 2048 });
      if (text.includes("/* static */")) {
        this.limpiar();
        this.modified = stat.lastModified;
        return;
      }
      const color = text.match(/--g-accent:\s*(#[0-9a-f]{6});/i)?.[1];
      const ink = text.match(/--g-on-accent:\s*(black|white);/)?.[1];
      if (!this.timer || !color || !ink) return;
      const tint = text.includes(`--g-tint: ${color};`) ? color : "light-dark(#ffffff, #27272a)";
      const css = `@-moz-document url-prefix("chrome://messenger/content/"),
        url-prefix("about:3pane"), url-prefix("about:message"), url-prefix("about:addressbook") {
        :root {
          --g-accent: ${color} !important;
          --g-on-accent: ${ink} !important;
          --g-tint: ${tint} !important;
        }
      }`;
      if (css !== this.css) {
        const uri = Services.io.newURI("data:text/css;charset=utf-8," + encodeURIComponent(css));
        this.sheets.loadAndRegisterSheet(uri, this.sheets.USER_SHEET);
        this.limpiar();
        this.uri = uri;
        this.css = css;
      }
      this.modified = stat.lastModified;
    } catch (error) {
      if (error.name !== "NotFoundError" && !this.reported) {
        console.error("Thunderbird GNOME:", error);
        this.reported = true;
      }
    } finally {
      this.busy = false;
    }
  }

  limpiar() {
    if (this.uri) this.sheets.unregisterSheet(this.uri, this.sheets.USER_SHEET);
    this.uri = null;
    this.css = null;
  }

  onShutdown() {
    this.timer?.cancel();
    this.timer = null;
    this.limpiar();
  }
};
