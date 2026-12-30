#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Produce a public Pacman artifact without shipping the local machine inventory.
set -euo pipefail
cd "$(dirname "$0")/.."
dest="$(realpath -m "${1:?supply an output directory}")"
mkdir -p "$dest"
stage="$(mktemp -d)"
trap 'rm -rf -- "$stage"' EXIT
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct)}"
export PACKAGER="Mothership Glass contributors <mothership-glass@users.noreply.github.com>"
git diff --quiet
git diff --cached --quiet
git archive HEAD -- PKGBUILD LICENSE README.md CONTRIBUTING.md CREDITS.md share bin tests tools src-assistant src-files src-viewer src-overview src-webapps systemd macos docs/clipboard.md docs/dependencies.md docs/release-1.5.2.md | bsdtar -xf - -C "$stage"
cd "$stage"
PKGDEST="$stage" makepkg --check --cleanbuild --clean --noconfirm
pkg=(mothership-glass-*-x86_64.pkg.tar.zst)
[[ ${#pkg[@]} == 1 && -f "${pkg[0]}" ]]
export outfile="$dest/${pkg[0]}"
# .BUILDINFO includes absolute paths and every locally installed package. Rebuild
# the file manifest without it, preserving the makepkg payload and .PKGINFO.
mkdir public
export original="$stage/${pkg[0]}"
cd public
fakeroot -- bash -euo pipefail <<'SH'
bsdtar --no-same-owner -xpf "$original" .PKGINFO usr
export LC_ALL=C
files() { printf '.PKGINFO\0'; find usr -print0 | sort -z; }
files | bsdtar -cnf - --format=mtree \
  --options='!all,use-set,type,uid,gid,mode,time,size,sha256,link' \
  --null --files-from - | gzip -n > .MTREE
touch -d "@$SOURCE_DATE_EPOCH" .MTREE
{ printf '.MTREE\0'; files; } | bsdtar --no-fflags --no-read-sparse -cnf - --null --files-from - | zstd -q -19 -T1 -o "$outfile"
SH
cd "$dest"
sha256sum "${pkg[0]}" > SHA256SUMS
pacman -Qip "${pkg[0]}"
