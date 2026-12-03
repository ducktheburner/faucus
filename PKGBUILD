# Maintainer: ducktheburner
pkgname=faucus
pkgver=0.1.0
pkgrel=1
pkgdesc="Lock keyboard and mouse for a set time to stay focused (Space and arrow keys stay usable)"
arch=('any')
url="https://github.com/ducktheburner/faucus"
license=('MIT')
depends=('python' 'python-evdev' 'tk' 'sudo')
install=faucus.install
source=('faucus.py' 'faucus.desktop' 'faucus.svg' 'faucus.png' 'LICENSE')
sha256sums=('SKIP' 'SKIP' 'SKIP' 'SKIP' 'SKIP')

package() {
  install -Dm755 faucus.py "$pkgdir/usr/bin/faucus"
  install -Dm644 faucus.desktop "$pkgdir/usr/share/applications/faucus.desktop"
  install -Dm644 faucus.svg "$pkgdir/usr/share/icons/hicolor/scalable/apps/faucus.svg"
  install -Dm644 faucus.png "$pkgdir/usr/share/icons/hicolor/256x256/apps/faucus.png"
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
  echo uinput | install -Dm644 /dev/stdin "$pkgdir/usr/lib/modules-load.d/faucus.conf"
}
