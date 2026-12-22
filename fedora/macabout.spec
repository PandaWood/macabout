# Template: build with build-rpm.sh, which fills in the version and changelog.
Name:           macabout
Version:        @VERSION@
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
# Distro icon scaling
Recommends:     python3-pillow-tk
# rsvg-convert, for SVG distro icons
Recommends:     librsvg2-tools
# udevadm, for memory speed and type
Recommends:     systemd-udev

%description
A Linux desktop app that displays a styled "About This Mac"-inspired
dialog showing the Linux distribution, machine model, processor, memory
and graphics.
Translates raw Linux hardware identifiers into clean marketing names.

%prep
%autosetup

%build
# Nothing to build

%install
# Outside site-packages, so a Python upgrade doesn't orphan the install.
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
