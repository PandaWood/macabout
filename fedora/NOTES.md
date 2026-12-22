# Fedora packaging notes (internal)

Working notes for the Fedora package. The README and the landing page
(`docs/index.html`, redesigned for 1.1.0) both list Fedora as supported.

## What's in place

| File | Purpose |
|---|---|
| `fedora/macabout.spec` | RPM recipe. noarch, installs to `/usr/lib/macabout` with the same launcher as Arch (`arch/macabout.sh`) |
| `build-rpm.sh` | Builds `build/macabout-VERSION-1.noarch.rpm` from the working tree (`make build-rpm`) |
| `install.sh` | New `fedora` family: downloads the release `.noarch.rpm`, runs `sudo dnf install -y` on it |
| `.github/workflows/ci.yml` | Checks the packaging files are version templates; new `rpm` job builds and rpmlints in a `fedora:latest` container |
| `.github/workflows/release.yml` | Builds the RPM in a `fedora:latest` container and attaches it to the release; release notes gain a Fedora section |

Design choices:

- **One RPM for every Fedora release.** It's built with `dist` empty, so the
  file is `macabout-1.1.0-1.noarch.rpm`, not `…fc45…`. Dependencies are
  named the same across releases.
- **Not in site-packages**, same reasoning as the PKGBUILD: a Python bump in a
  Fedora upgrade would otherwise orphan the files. It also means rpm doesn't
  add a `python(abi) = 3.x` requirement, so a Fedora upgrade never blocks on
  macabout. The `.pyc` files are compiled for the build machine's Python and
  are simply ignored by any other version.
- **Dependencies:** requires `python3`, `python3-tkinter`, `pciutils`.
  Recommends `python3-pillow-tk` (icon scaling), `librsvg2-tools`
  (`rsvg-convert`, SVG icons), `systemd-udev` (`udevadm`, memory speed/type).
  Recommends are installed by default with dnf, as with apt.

## Building it yourself

On Fedora (including Asahi Remix):

```bash
sudo dnf install rpm-build python3-devel desktop-file-utils
./build-rpm.sh                  # or: make build-rpm
sudo dnf install ./build/macabout-*.noarch.rpm
```

`build-rpm.sh` tars the working tree into the layout of GitHub's tag tarball,
so it builds uncommitted changes and doesn't need a published tag or git.
If the spec's `%install` starts using a new file, add it to the `tar` list in
`build-rpm.sh`.

On any other distro, or without installing build tools on the host:

```bash
podman run --rm -v "$PWD:/src:Z" -w /src fedora:latest bash -c \
  'dnf install -y rpm-build python3-devel desktop-file-utils && ./build-rpm.sh'
```

Lint with `rpmlint build/rpm/SPECS/macabout.spec build/macabout-*.noarch.rpm`
(the spec as built, with its version filled in). The two
expected warnings are `only-non-binary-in-usr-lib` (deliberate layout, above)
and `no-manual-page-for-binary`.

Uninstall: `sudo dnf remove macabout`.

## What was verified (2026-12-21, aarch64, Fedora 45 containers)

- `build-rpm.sh` builds cleanly; rpmlint shows 0 errors.
- Installing the RPM in a fresh container pulls in all the required and
  recommended dependencies.
- `macabout` and `macabout --mock` run under Xvfb with no errors.
- Re-installing the same version is a no-op (exit 0); `dnf remove` leaves
  nothing in `/usr/lib/macabout`.
- `install.sh` end to end, as a normal user with sudo, against a locally served
  fake release, with `ID=fedora-asahi-remix ID_LIKE=fedora`: detects Fedora,
  installs, re-runs cleanly, and stops with a message on an atomic desktop.
- `shellcheck` is clean on `install.sh` and `build-rpm.sh`.
- Version stamping: the `.rpm` (Fedora container) and `.deb` (Debian
  container) both come out at the version in `macabout/__init__.py`, and the
  release workflow's `sed` fills in the PKGBUILD template.

On the real Asahi host (2026-12-22, MacBook Pro 13" M1): `dnf install` of the
RPM upgrades a 1.0.11 build to 1.1.0, `rpm -V` is clean, and the window opens
and shows the right details.

Not verified:

- The GitHub Actions jobs themselves; they only run on push/tag.
- RHEL, Rocky, Alma: their `ID_LIKE` contains `fedora`, so the installer takes
  the Fedora path. RHEL 9's Python is 3.9 and `python3-pillow-tk` is in EPEL
  only (it's a Recommends, so it's skipped rather than failing).

## App icon

`macabout/data/app-icon/macabout.svg` is the source. All three packages install
it to `/usr/share/icons/hicolor/scalable/apps/` for the menu entry; the window
loads the PNGs beside it, since Tk 8.6 can't read SVG. After changing the SVG,
re-render each PNG (128, 48, 32, 16):
`rsvg-convert -w 48 -h 48 macabout.svg -o macabout-48.png`. The Arch package
hasn't been built with it yet, only syntax-checked.

## Asahi Linux

Packaging needs no Asahi-specific changes:

- The RPM is noarch, so it installs on aarch64 as-is.
- Asahi Remix sets `ID=fedora-asahi-remix`, `ID_LIKE=fedora`; the installer
  matches on `ID_LIKE`.
- The distro icon resolves: `LOGO=fedora-logo-icon` is found in
  `/usr/share/icons/hicolor/256x256/apps/`.

The app shows an Apple Silicon Mac the way macOS (Big Sur/Monterey layout)
does. On a MacBook Pro 13" M1 (2020) running Asahi Remix 45:

```
Fedora Linux Asahi Remix
Version 45
MacBook Pro (13-inch, M1, 2020)

  Chip  Apple M1
Memory  16 GB
```

How (`linux_collectors.py`, `formatters.py`, `ui.py`):

- **Model:** Asahi fills DMI `product_name` with the identifier
  (`MacBookPro17,1`), but `/proc/device-tree/model` has the marketing name
  (`Apple MacBook Pro (13-inch, M1, 2020)`). An `Apple …` device-tree model
  now wins over DMI, with the `Apple ` prefix dropped.
- **Chip:** read from `/proc/device-tree/compatible`, whose SoC id maps to
  the chip (`apple,t8103` → Apple M1; table `_APPLE_SOCS` covers the M1 and
  M2 families, which is what Asahi supports). For an id not in the table, the
  chip is taken from the model name, which always carries it on Apple Silicon
  (`Mac mini (M4, 2024)`). Before this it showed lscpu's core names,
  `8-Core Apple Icestorm-M1 + Firestorm-M1`.
- **Layout:** when the processor is an Apple M-series chip, the row is
  labelled `Chip` and there's no `Graphics` row (the GPU is part of the chip;
  macOS doesn't list it). The copy-to-clipboard text follows. This also
  applies when macabout runs on macOS on Apple Silicon, which showed
  `Processor Apple M1` / `Graphics Apple M1` before.
- **HiDPI:** text scales with the display's DPI but the window's pixel sizes
  don't, so on the MacBook's own screen (168 dpi) the copy button was drawn
  over the version label. The space below the rows now grows with the label's
  height. The containers run at normal DPI, so check layout changes on a real
  HiDPI screen too.
- **Memory:** no speed/type, because there's no DMI memory table on Apple
  Silicon. macOS shows only the size there too, so this already matched.

Intel Macs still show the DMI identifier (`MacBookPro9,2`): there's no
device tree on x86 to get the marketing name from. Showing it would take a
lookup table of identifiers, like `gpu_lookup.json`.

## Releasing

1. Set the version in `macabout/__init__.py`. Nothing else holds it:
   `debian/DEBIAN/control`, `arch/PKGBUILD` and `fedora/macabout.spec` say
   `@VERSION@`, filled in by `build.sh`, `build-rpm.sh` and the release
   workflow. `build-rpm.sh` also writes the spec's changelog: one entry
   pointing at the GitHub release notes.
2. Tag and push as usual. The release now carries `macabout-X.Y.Z-1.noarch.rpm`.

**Ordering:** `pages.yml` deploys `install.sh` to the site as soon as it
lands on main. If the new installer goes live before a release with an `.rpm`
exists, Fedora users get "Could not find an .rpm in the latest release". So
push the tag right after merging (the release workflow redeploys the site too).

## Still to do

- README "What macabout shows" table: the Machine model and Processor rows
  should mention the device tree (Apple Silicon), and a note that Apple
  Silicon shows `Chip` and no `Graphics` row, as macOS does.
- README: Fedora is now named where the README says which distros are
  supported (quick-install line, compatibility table, "Running from source"
  intro). Still apt-only there: the from-source package line. The Fedora
  equivalent is `sudo dnf install python3-tkinter python3-pip pciutils`
  (there's no `python3-venv` package on Fedora; venv ships with `python3`).
- Pre-existing, not Fedora-specific: the README's from-source steps run
  `make test` after `make dev`, but `make dev` only installs
  `requirements.txt`, and pytest is in `requirements-dev.txt`, so `make test`
  fails with "No module named pytest". Either `make dev` installs the dev
  requirements or the README adds the extra pip step.
- Optional, later:
  - A **COPR** repo (`dnf copr enable pandawood/macabout`), the Fedora
    counterpart of the AUR, so updates arrive through `dnf upgrade`. The spec
    is already COPR-ready: Source0 points at the GitHub tag tarball.
  - **Atomic desktops** (Silverblue, Kinoite, Bazzite): the installer
    currently prints `rpm-ostree install` instructions instead of installing.
  - The RPM isn't GPG-signed (nor is the `.deb`), so dnf prints "skipped
    OpenPGP checks". COPR would sign it.
