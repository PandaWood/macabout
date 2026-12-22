#!/bin/sh
# Used by the Arch and Fedora packages, which install outside site-packages.
PYTHONPATH=/usr/lib/macabout exec python3 -m macabout "$@"
