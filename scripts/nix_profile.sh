# Nix single-user profile
if [ -e /nix/var/nix/profiles/default/etc/profile.d/nix.sh ]; then
    . /nix/var/nix/profiles/default/etc/profile.d/nix.sh
else
    export PATH="/nix/var/nix/profiles/default/bin:$PATH"
fi
