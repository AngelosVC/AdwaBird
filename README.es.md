<p align="center"><img src="data/io.github.AngelosVC.AdwaBird.svg" width="94" alt=""></p>
<h1 align="center">AdwaBird</h1>
<p align="center">Personaliza Thunderbird en GNOME · <a href="README.md">English</a></p>

<p align="center">
  <img width="44%" src="screenshots/dark.png" alt="Tema oscuro y botón Desinstalar tema">
  <img width="44%" src="screenshots/light.png" alt="Tema claro y selector de color">
</p>

AdwaBird aplica un diseño inspirado en GNOME a las pestañas, las carpetas, el buscador, la cabecera de los mensajes y la ventana de redacción. La vista previa utiliza figuras de ejemplo y no muestra tu correo.

## Instalación

Necesitas Linux, Python 3.10 o posterior, PyGObject, GTK 4.10+, Libadwaita 1.5+ y librsvg. Probado con Thunderbird 162 en CachyOS. Se recomienda el tema predeterminado de Thunderbird. Los selectores internos pueden cambiar entre versiones.

| Distribución | Dependencias |
| --- | --- |
| Arch / CachyOS | `sudo pacman -S python-gobject gtk4 libadwaita librsvg` |
| Ubuntu 24.04 | `sudo apt install python3-gi gir1.2-adw-1 librsvg2-common` |
| Fedora | `sudo dnf install python3-gobject gtk4 libadwaita librsvg2` |

Descarga y descomprime `adwabird-1.0.0.tar.gz` desde [Versiones](https://github.com/AngelosVC/AdwaBird/releases/latest) o clona el repositorio. Dentro de la carpeta ejecuta:

```sh
sh install.sh
```

Abre **AdwaBird** desde GNOME o con `~/.local/bin/adwabird`. También puedes probarlo con `python3 app.py`. La interfaz está disponible en español e inglés según el idioma del escritorio.

Para elegir otro idioma, guarda `es` o `en` en `~/.config/adwabird/language` y vuelve a abrir la aplicación. Elimina ese archivo para seguir otra vez el idioma del escritorio.

En Arch puedes elegir el paquete de la versión para instalar con `pacman -U` en lugar de la instalación local. Para compilarlo, guarda el `PKGBUILD` de la versión junto al archivo `.tar.gz` y ejecuta `makepkg -si`.

## Configurar el tema

1. Abre Thunderbird una vez para crear el perfil. **Cierra Thunderbird** antes de aplicar cambios.
2. Elige el perfil. Se buscan las ubicaciones habituales de instalaciones nativas y de Flatpak (`org.mozilla.Thunderbird`). Pasa el puntero sobre el perfil para comprobar su ruta. Las pruebas de integración se realizaron en la versión nativa.
3. Selecciona el modo del sistema, claro u oscuro. El acento automático usa ChromaLeon si está disponible y, en su defecto, el color de GNOME. También puedes elegir un color fijo. Ajusta los fondos, las pestañas, las esquinas y la barra de espacios. La vista previa es aproximada.
4. Pulsa **Instalar tema** o **Aplicar cambios** y abre Thunderbird.

### Color en tiempo real

Con el acento automático, activa **Color en tiempo real** y aplica los cambios. Se necesita una sesión de usuario de systemd. Una unidad `.path` por perfil vigila `~/.config/gtk-4.0/custom-accent.css` y la base de datos de dconf. Cuando cambian, un pequeño programa escribe los colores en `chrome/gnome/acento.css`. Puedes cerrar AdwaBird.

Para actualizar ventanas que ya estén abiertas, instala `AdwaBird.xpi` desde **Thunderbird → Complementos → ⚙ → Instalar complemento desde archivo**. El botón de carpeta de AdwaBird exporta el archivo. Su código se encuentra en `extension/`. Thunderbird exige **acceso completo** por la API experimental de estilos. Instálalo únicamente si confías en el código. Comprueba el archivo local de colores cada 1,2 segundos, aplica los colores a la interfaz y no realiza solicitudes de red. El tema básico funciona sin complemento. Los cambios de distribución y preferencias requieren cerrar Thunderbird.

## Desinstalación y copias

- Cierra Thunderbird, selecciona el perfil, pulsa **Desinstalar tema** y confirma. Se eliminan las importaciones, los estilos administrados y la sincronización de ese perfil. Se recupera el valor anterior de la preferencia de estilos. El complemento conserva sus permisos hasta que lo elimines desde Complementos en Thunderbird.
- Al activar `toolkit.legacyUserProfileCustomizations.stylesheets`, también se habilitan otros estilos CSS del perfil. Revísalos antes de instalar. AdwaBird conserva los estilos existentes, que pueden afectar al resultado. Si detecta una carpeta `chrome/gnome` desconocida o cambios manuales en el tema administrado, evita sobrescribirlos.
- Las copias privadas se guardan en `<perfil>/adwabird-backups/`. Pueden contener preferencias sensibles. No las publiques. Para recuperar un archivo, cierra Thunderbird y busca la copia correspondiente. Evita reemplazar `prefs.js` completo si has cambiado otros ajustes desde entonces.
- Para quitar la **aplicación** local ejecuta `sh install.sh --remove` desde el código fuente. Para el paquete Arch usa `sudo pacman -R adwabird`. Desinstala antes los temas de cada perfil si también quieres detener su sincronización.

## Desarrollo

```sh
python3 -m unittest discover -s tests
python3 tests/gui.py
sh build.sh
```

La prueba gráfica requiere una pantalla. `dist/` contiene el archivo de instalación, el complemento, la receta de Arch con su suma de verificación y `SHA256SUMS`.

GPL-3.0-only. Proyecto comunitario independiente de Thunderbird y GNOME.
