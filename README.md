# macabout

`macabout` presents your Linux machine's hardware in the same format as macOS ("About this Mac...")

If you're on a re-purposed Mac and need to see a simple system summary, this makes complete sense.

| Kubuntu | CachyOS | Fedora Asahi Remix |
|:---:|:---:|:---:|
| <img src="img/macabout-kubuntu-dark.png" width="300" alt="macabout on Kubuntu"> | <img src="img/macabout-cachyos-dark.png" width="300" alt="macabout on CachyOS"> | <img src="img/macabout-fedora-dark.png" width="300" alt="macabout on Fedora Asahi Remix"> |

## Installing on Linux

### Quick install (one-line)

This detects & installs the package for the running distro (debian, arch or fedora based)

```bash
curl -sSL https://pandawood.github.io/macabout/install.sh | bash
```

## Compatibility

macabout reads system information from standard Linux interfaces and therefore works on any modern Linux distro (or macOS). Only the **packaging** is distro-specific:

| Distro family                        | What the installer does                      |
|--------------------------------------|----------------------------------------------|
| Debian, Ubuntu, Mint, Zorin…         | Installs the `.deb`                          |
| Arch, CachyOS, Manjaro, EndeavourOS… | Builds the `PKGBUILD`                        |
| Fedora…                              | Installs the `.rpm`                          |
| openSUSE, …                          | Not packaged - run from source (see below)   |


BTW macabout originally installed a sudoers rule so `dmidecode` could run and show the serial number - but I decided it would be simpler just to leave the serial number out.

## Why?
I use old Macs with Linux installed and system-info is not presented in the same way; so I found it slightly annoying to understand exactly what Mac I have. Just annoying enough to crack out Claude Code and finally do something useful with it, for probably 10% of users ;-)

Having a Mac isn't compulsory for `macabout` to work - it's compatible with any hardware, but might not make as much sense.

## What macabout shows

| Field | Source | Example output |
|---|---|---|
| Distro name | `/etc/os-release` (`NAME`) | Zorin OS |
| Version | `/etc/os-release` (`VERSION`, parenthesised suffix stripped) | Version 17.1 |
| Machine model | `/sys/class/dmi/id/product_name` (unlabelled line; hidden if absent or OEM placeholder), Macs named from bundled `mac_models.json` | MacBook Pro (13-inch, Mid 2012) |
| Processor model | `/proc/cpuinfo` (`model name`), cleaned up by family | Intel Xeon W |
| Processor speed | `/proc/cpuinfo` (`@ X.Y GHz` in model name) | 3.2 GHz |
| Core count | `/proc/cpuinfo` - unique `(physical id, core id)` pairs | 8-Core |
| Memory size | `/proc/meminfo` (`MemTotal`), nearest GB | 8 GB |
| Memory speed/type | `udevadm info` of the DMI device (`MEMORY_DEVICE_*`) | 1600 MHz DDR3 |
| Graphics | `lspci -nn` PCI ID → bundled `gpu_lookup.json`; falls back to parsed `lspci` name + AMD sysfs VRAM | Radeon Pro Vega 56 8 GB |


## Running from source (devs or deviants)

This is also the path for anyone not on a Debian, Arch or Fedora distro... Replace `apt` command with your package manager's equivalent.

```bash
git clone https://github.com/PandaWood/macabout.git
cd macabout
sudo apt install python3-tk python3-venv python3-pip pciutils
make dev
source .venv/bin/activate
make test            # optional: run the test suite
python3 -m macabout
```

## Developing on macOS

If you're on MacOS and don't have a linux machine nearby and desperate to work on it...
You'll need to install **tkinter** separately, as with most Linux distros, because it doesn't ship with Python on macOS. Install both via Homebrew, matching the version numbers:

```bash
brew install python@3.14
brew install python-tk@3.14
```
Then setup/run:

```bash
make dev
source .venv/bin/activate
make mock     # static Zorin OS sample data (good for UI work)
make run      # real macOS system calls
```

## Distro icon

The icon is fetched from the system's own branding, which varies, so we came up with these checks, in this order:

1. A bundled PNG at `macabout/data/icons/{distro_id}.png`
2. Otherwise the system's own icon, tried by name in this order:
   - `LOGO=` field in `/etc/os-release` (explicit XDG icon name - most authoritative)
   - `distributor-logo` (FreeDesktop standard, present on most distros)
   - `distributor-logo-{id}`, `{id}-logo`, `{id}` (fallback guesses)
3. A brand-colored circle with the distro's initial letter

To add an icon for a distro, put a PNG named `{distro_id}.png` (200×200px) into `macabout/data/icons/`. 

## Graphics card lookup table

Graphics card names are resolved via `macabout/data/gpu_lookup.json`, keyed by PCI vendor:device ID (eg `"8086:0a26"`).
