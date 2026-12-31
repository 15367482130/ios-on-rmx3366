#!/bin/bash
set -e
groupadd -r nixbld 2>/dev/null || true
for i in $(seq 1 10); do
    id nixbld$i >/dev/null 2>&1 || \
        useradd -c 'Nix build user' -d /var/empty -g nixbld -G nixbld -M -N -r -s /usr/sbin/nologin nixbld$i
done
INST=$(echo /tmp/nix-binary-tarball-unpack.*/unpack/nix-2.36.1-x86_64-linux/install)
echo "installer: $INST"
sh "$INST" --no-daemon 2>&1 | tail -15
if [ -f /etc/profile.d/nix.sh ]; then . /etc/profile.d/nix.sh; fi
nix --version
nix-shell --version
