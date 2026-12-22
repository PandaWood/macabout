# Maintainer: Peter van der Woude <pandawoude@gmail.com>

pkgname=macabout
pkgver=1.1.0
pkgrel=1
pkgdesc='About This Computer dialog, Apple-style'
arch=('any')
url='https://github.com/PandaWood/macabout'
license=('MIT')
depends=('python' 'tk' 'pciutils' 'hicolor-icon-theme')
optdepends=(
  'python-pillow: higher-quality distro icon scaling'
  'librsvg: SVG distro icon rendering'
)
source=("$pkgname-$pkgver.tar.gz::$url/archive/refs/tags/v$pkgver.tar.gz")
# pkgver and sha256sums are stamped by .github/workflows/release.yml from the
# tag (which must match macabout/__init__.py) before the PKGBUILD is attached
# to the release and pushed to the AUR. Build with that stamped copy, not this
# template.
sha256sums=('c576dbccc913ff22cefe9f1a519478113a535a02359c420009846d52504329d9')

package() {
  cd "$srcdir/$pkgname-$pkgver"

  # The package tree deliberately lives outside the versioned site-packages
  # directory (/usr/lib/python3.X/site-packages) so that a Python minor-version
  # bump doesn't orphan the install and force a rebuild. The /usr/bin launcher
  # sets PYTHONPATH to match. Data files still resolve, because both lookups
  # (formatters.py, ui.py) are relative to Path(__file__).parent.
  install -d "$pkgdir/usr/lib/macabout"
  cp -r macabout "$pkgdir/usr/lib/macabout/"
  find "$pkgdir/usr/lib/macabout" -name __pycache__ -type d -exec rm -rf {} +
  python -m compileall -q --invalidation-mode=unchecked-hash \
    -s "$pkgdir" -p / "$pkgdir/usr/lib/macabout/macabout"

  install -Dm755 arch/macabout.sh "$pkgdir/usr/bin/macabout"
  install -Dm644 debian/usr/share/applications/macabout.desktop \
    "$pkgdir/usr/share/applications/macabout.desktop"
  install -Dm644 macabout/data/app-icon/macabout.svg \
    "$pkgdir/usr/share/icons/hicolor/scalable/apps/macabout.svg"
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
}
