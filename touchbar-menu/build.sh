#!/bin/bash
# Build t1bridge-touchbar-menu (.deb, amd64) in a Debian 13 container.
#   bash touchbar-menu/build.sh OUTDIR        needs git and podman or docker
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$1"
out=$(cd "$1" && pwd)
version=1.0-1
maintainer=${MAINTAINER:-"Vinicius Fontanela <vfontanela@gmail.com>"}
engine=$(command -v podman || command -v docker) || { echo "needs podman or docker" >&2; exit 1; }

# The same upstream commit as touchid/build.sh.
upstream=https://github.com/standardagents/t1bridge.git
tag=v0.1.12
commit=81cbdf81026a16e02f0bea74735c6b029a8ffae2

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git clone -q --depth 1 --branch "$tag" "$upstream" "$work/t1bridge"
[[ $(git -C "$work/t1bridge" rev-parse HEAD) == "$commit" ]] ||
  { echo "upstream $tag is not the pinned commit $commit" >&2; exit 1; }
git -C "$work/t1bridge" apply "$here/renderer.patch"

"$engine" run --rm --platform linux/amd64 -e VERSION="$version" -e MAINTAINER="$maintainer" \
  -v "$work/t1bridge:/src:ro,Z" -v "$here:/menu:ro,Z" -v "$out:/out:Z" \
  docker.io/library/debian:trixie bash -euc '
    export DEBIAN_FRONTEND=noninteractive CARGO_TARGET_DIR=/build
    apt-get update -qq
    apt-get install -y -qq --no-install-recommends build-essential ca-certificates rustup >/dev/null
    rustup -q toolchain install stable --profile minimal
    rustup -q default stable
    cd /src
    cargo build --locked -q --release -p t1-touchbar --bin t1-touchbar

    root=/stage lib=/stage/usr/lib/t1bridge-touchbar-menu doc=/stage/usr/share/doc/t1bridge-touchbar-menu
    install -Dm755 -s /build/release/t1-touchbar $lib/renderer
    install -Dm755 /menu/touchbar-level.py $lib/touchbar-level.py
    install -Dm755 /menu/touchbar $root/usr/bin/touchbar
    install -Dm644 /menu/touchbar-level.service $root/usr/lib/systemd/system/touchbar-level.service
    install -Dm644 LICENSE $doc/copyright
    install -Dm644 THIRD_PARTY_NOTICES.md $doc/THIRD_PARTY_NOTICES.md
    install -Dm644 /menu/README.md $doc/README.md
    install -d $root/DEBIAN
    install -m755 /menu/debian/{postinst,prerm,postrm} $root/DEBIAN/
    mkdir -p /tmp/s/debian && cd /tmp/s && touch debian/control
    shlibs=$(dpkg-shlibdeps -O $lib/renderer 2>/dev/null | sed -n "s/^shlibs:Depends=//p")
    sed "s|@VERSION@|$VERSION|; s|@MAINTAINER@|$MAINTAINER|; s|@SHLIBS@|$shlibs|" /menu/debian/control > $root/DEBIAN/control
    dpkg-deb --root-owner-group -Zxz --build $root /out/t1bridge-touchbar-menu_${VERSION}_amd64.deb'
