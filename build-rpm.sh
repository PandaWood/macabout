#!/bin/bash
# Builds the Fedora package: build/macabout-VERSION-1.noarch.rpm
#
# Needs: sudo dnf install rpm-build python3-devel desktop-file-utils
# Off Fedora, use a container:
#   podman run --rm -v "$PWD:/src:Z" -w /src fedora:latest bash -c \
#     'dnf install -y rpm-build python3-devel desktop-file-utils && ./build-rpm.sh'
set -euo pipefail

cd "$(dirname "$0")"

if ! command -v rpmbuild >/dev/null 2>&1; then
  echo "rpmbuild not found. Install it with:"
  echo "  sudo dnf install rpm-build python3-devel desktop-file-utils"
  exit 1
fi

meta() {
  python3 -c "import sys; sys.path.insert(0, '.'); import macabout; print(macabout.$1)"
}
VERSION="$(meta __version__)"
TOP="${PWD}/build/rpm"
SPEC="${TOP}/SPECS/macabout.spec"

rm -rf "${TOP}" build/macabout-*.rpm
mkdir -p "${TOP}/SOURCES" "${TOP}/SPECS"

# Fill in the spec's version and changelog.
for placeholder in @VERSION@ @CHANGELOG@; do
  grep -q "${placeholder}" fedora/macabout.spec || {
    echo "fedora/macabout.spec must contain ${placeholder}; set the version in macabout/__init__.py"
    exit 1
  }
done
CHANGELOG="* $(LC_ALL=C date -u +'%a %b %d %Y') $(meta __author__) <$(meta __email__)> - ${VERSION}-1
- Release notes: https://github.com/PandaWood/macabout/releases/tag/v${VERSION}"
VERSION="${VERSION}" CHANGELOG="${CHANGELOG}" python3 -c '
import os, sys
spec = open(sys.argv[1]).read()
spec = spec.replace("@VERSION@", os.environ["VERSION"]).replace("@CHANGELOG@", os.environ["CHANGELOG"])
open(sys.argv[2], "w").write(spec)
' fedora/macabout.spec "${SPEC}"

# Same layout as GitHub's tag tarball (Source0), but from the working tree.
# Add any new file the spec's %install uses.
tar -czf "${TOP}/SOURCES/macabout-${VERSION}.tar.gz" \
  --exclude=__pycache__ \
  --transform "s,^,macabout-${VERSION}/," \
  macabout arch/macabout.sh debian/usr/share/applications/macabout.desktop LICENSE README.md

# Empty dist: one RPM serves every Fedora release.
rpmbuild -bb "${SPEC}" \
  --define "_topdir ${TOP}" \
  --define "dist %{nil}"

cp "${TOP}"/RPMS/noarch/macabout-*.rpm build/
RPM="$(basename build/macabout-*.rpm)"
echo ""
echo "Built: build/${RPM}"
echo "Install: sudo dnf install ./build/${RPM}"
