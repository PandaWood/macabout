# A template: build-rpm.sh fills in the version and the changelog entry from
# macabout/__init__.py, the one place the version is set. Build with
# build-rpm.sh, not rpmbuild on this file.
Name:           macabout
Version:        @VERSION@
# Built with dist undefined (see build-rpm.sh), so the release RPM is named
# macabout-X.Y.Z-1.noarch.rpm and isn't tied to one Fedora release.
Release:        1%{?dist}
Summary:        About This Computer dialog, Apple-style

License:        MIT
URL:            https://github.com/PandaWood/macabout
Source0:        %{url}/archive/refs/tags/v%{version}/%{name}-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-devel
BuildRequires:  desktop-file-utils

Requires:       python3
Requires:       python3-tkinter
Requires:       pciutils
Requires:       hicolor-icon-theme
# Higher-quality distro icon scaling (PIL.ImageTk lives in -tk).
Recommends:     python3-pillow-tk
# rsvg-convert, for distro icons that only ship as SVG.
Recommends:     librsvg2-tools
# udevadm, for memory speed and type.
Recommends:     systemd-udev

%description
A Linux desktop app that displays a styled "About This Mac"-inspired
dialog showing the Linux distribution, machine model, processor, memory
and graphics.
Translates raw Linux hardware identifiers into clean marketing names.

%prep
%autosetup

%build
# Pure Python; nothing to build.

%install
# Same layout as the Arch package: the package tree lives outside the
# versioned site-packages directory (/usr/lib/python3.X/site-packages), so a
# Python minor-version bump in a Fedora upgrade doesn't orphan the install.
# The launcher sets PYTHONPATH to match. Staying out of site-packages also
# keeps rpm from pinning the package to one python(abi).
install -d %{buildroot}%{_prefix}/lib/%{name}
cp -r %{name} %{buildroot}%{_prefix}/lib/%{name}/
find %{buildroot}%{_prefix}/lib/%{name} -name __pycache__ -type d -exec rm -rf {} +
%py_byte_compile %{python3} %{buildroot}%{_prefix}/lib/%{name}/%{name}

install -Dm755 arch/macabout.sh %{buildroot}%{_bindir}/%{name}
install -Dm644 debian/usr/share/applications/macabout.desktop \
  %{buildroot}%{_datadir}/applications/%{name}.desktop
install -Dm644 %{name}/data/app-icon/%{name}.svg \
  %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/%{name}.svg

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/%{name}.desktop

%files
%license LICENSE
%doc README.md
%{_bindir}/%{name}
%{_prefix}/lib/%{name}/
%{_datadir}/applications/%{name}.desktop
%{_datadir}/icons/hicolor/scalable/apps/%{name}.svg

%changelog
@CHANGELOG@
