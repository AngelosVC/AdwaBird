pkgname=adwabird
pkgver=1.0.0
pkgrel=1
pkgdesc="GNOME theme manager for Thunderbird"
arch=('any')
url="https://github.com/AngelosVC/AdwaBird"
license=('GPL-3.0-only')
depends=('python-gobject' 'gtk4>=4.10' 'libadwaita>=1.5' 'librsvg')
optdepends=('thunderbird: native mail client' 'systemd: live accent synchronization')
source=("$pkgname-$pkgver.tar.gz")
sha256sums=('SKIP')

package() {
    cd "$srcdir/$pkgname-$pkgver"
    PREFIX=/usr DESTDIR="$pkgdir" sh install.sh
}
