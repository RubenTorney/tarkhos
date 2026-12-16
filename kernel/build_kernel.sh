#!/usr/bin/env bash
# Reproducible native Raspberry Pi 5 builder for TarkhOS kernel_tarkh.img (~18 min on Pi 5).
# Never overwrites stock kernel_2712.img or initramfs_2712!
set -euo pipefail

KERNEL_BRANCH="${KERNEL_BRANCH:-rpi-6.18.y}"
BUILD_DIR="${BUILD_DIR:-$HOME/tarkhos-kernel-build}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== 1. Installing kernel build prerequisites ==="
sudo apt-get update -qq
sudo apt-get install -y -qq git bc bison flex libssl-dev make libncurses-dev initramfs-tools

mkdir -p "$BUILD_DIR"
cd "$BUILD_DIR"
if [ ! -d linux ]; then
  echo "=== 2. Cloning raspberrypi/linux ($KERNEL_BRANCH, shallow) ==="
  git clone --depth=1 -b "$KERNEL_BRANCH" https://github.com/raspberrypi/linux.git
fi

cd linux
echo "=== 3. Applying bcm2712_defconfig + TarkhOS fragment ==="
make bcm2712_defconfig
./scripts/kconfig/merge_config.sh -m .config "$SCRIPT_DIR/tarkhos_defconfig.fragment"
make olddefconfig
scripts/config --set-str CONFIG_LOCALVERSION "-tarkhos"

echo "=== 4. Building Image & modules (-j$(nproc)) ==="
make -j"$(nproc)" Image modules

KREL="$(make -s kernelrelease)"
echo "=== 5. Installing modules & dedicated /boot/firmware/kernel_tarkh.img ($KREL) ==="
sudo make modules_install
sudo cp arch/arm64/boot/Image /boot/firmware/kernel_tarkh.img
sudo update-initramfs -c -k "$KREL" -b /tmp
sudo cp "/tmp/initrd.img-${KREL}" /boot/firmware/initramfs_tarkh
rm -f "/tmp/initrd.img-${KREL}"

echo "DONE! Stock kernel_2712.img is untouched. Boot TarkhOS safely via: sudo tarkh-boot turbo3000"
