#!/bin/bash
# Builds the Fedora package: build/macabout-VERSION-1.noarch.rpm
#
# Needs: sudo dnf install rpm-build python3-devel desktop-file-utils
# Off Fedora, run it in a container (this is what the release workflow does):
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

# The version lives only in macabout/__init__.py: stamp it into a copy of the
# spec, with a changelog entry that points at the release notes on GitHub.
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

# The spec's Source0 is GitHub's tag tarball, which unpacks to macabout-VERSION/.
# Make the same layout from the working tree, so this builds the code as it is
# now, without a tag having been published. List here anything new the spec's
# %install uses.
tar -czf "${TOP}/SOURCES/macabout-${VERSION}.tar.gz" \
  --exclude=__pycache__ \
  --transform "s,^,macabout-${VERSION}/," \
  macabout arch/macabout.sh debian/usr/share/applications/macabout.desktop LICENSE README.md

# dist is left empty: the package is noarch and its dependencies are named the
# same across Fedora releases, so one RPM serves them all.
rpmbuild -bb "${SPEC}" \
  --define "_topdir ${TOP}" \
  --define "dist %{nil}"

cp "${TOP}"/RPMS/noarch/macabout-*.rpm build/
RPM="$(basename build/macabout-*.rpm)"
echo ""
echo "Built: build/${RPM}"
echo "Install: sudo dnf install ./build/${RPM}"
