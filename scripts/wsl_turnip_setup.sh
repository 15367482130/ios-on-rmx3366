#!/bin/bash
# Install glslang-tools and run meson setup for Mesa's Vulkan driver (turnip)
set -x
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq 2>&1 | tail -2
apt-get install -y -qq glslang-tools 2>&1 | tail -3
which glslangValidator glslang || true

B=/root/work/instantnoodle-xnu/xnu-deps/build/mesa
cd $B || exit 1
export PATH=$B/venv/bin:/root/work/instantnoodle-xnu/xnu-deps/host/bin:$PATH
export PATH=$PATH:/usr/bin
which meson ninja
if [ ! -f build-turnip/build.ninja ]; then
  meson setup build-turnip mesa-25.0.7 --cross-file cross.ini -Dbuildtype=release -Dwrap_mode=nofallback -Dprefix=/hackios \
    -Dlibdir=lib -Db_ndebug=true -Dplatforms= -Dgallium-drivers= -Dvulkan-drivers=freedreno -Dfreedreno-kmds=msm \
    -Dglx=disabled -Degl=disabled -Dgbm=disabled -Dosmesa=false -Dllvm=disabled -Dshared-glapi=disabled -Dgles1=disabled \
    -Dgles2=disabled -Dopengl=false -Dzstd=disabled -Dxmlconfig=disabled -Dexpat=disabled -Dshader-cache=disabled \
    -Dvalgrind=disabled -Dlibunwind=disabled -Dglvnd=disabled -Dvideo-codecs= -Dtools= -Dgallium-vdpau=disabled \
    -Dgallium-va=disabled -Dgallium-xa=disabled -Dlmsensors=disabled -Dbuild-tests=false > turnip-setup.log 2>&1
  echo "meson rc=$?"
  tail -20 turnip-setup.log
else
  echo "build-turnip already configured"
fi