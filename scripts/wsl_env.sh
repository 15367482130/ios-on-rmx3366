# Source before any work in WSL: Nix + Windows host proxy
export http_proxy=http://172.31.144.1:7890
export https_proxy=http://172.31.144.1:7890
export THEOS=/root/theos
. /etc/profile.d/nix.sh
