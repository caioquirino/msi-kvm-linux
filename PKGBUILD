# Maintainer: Caio Quirino <your.email@example.com>
pkgname=msi-kvm-git
pkgver=r14.35322e0
pkgrel=1
pkgdesc="Control input switching for MSI MPG 321URX QD-OLED monitors via DDC/CI"
arch=('any')
url="https://github.com/caioquirino/msi-kvm-linux"
license=('MIT')
depends=('python' 'ddcutil' 'gtk3' 'libhandy' 'python-gobject' 'libayatana-appindicator')
makedepends=('git' 'python-setuptools')
provides=('msi-kvm')
conflicts=('msi-kvm')
source=("${pkgname}::git+file://${startdir}")
# For AUR submission, uncomment the line below and comment out the line above:
# source=("git+${url}.git")
md5sums=('SKIP')

pkgver() {
  cd "$srcdir/$pkgname"
  printf "r%s.%s" "$(git rev-list --count HEAD)" "$(git rev-parse --short HEAD)"
}

package() {
  cd "$srcdir/$pkgname"
  /usr/bin/python setup.py install --root="$pkgdir/" --optimize=1
}
