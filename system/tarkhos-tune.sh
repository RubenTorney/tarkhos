#!/usr/bin/env bash
# TarkhOS runtime hardware & OS isolation script (executed only when booting tarkhos.target).
# Runtime masks live strictly in /run (tmpfs) and vanish cleanly when rebooting back to Stock RPi OS.
set -euo pipefail

# 1. Performance cpufreq governor (tarkhos-thermd dynamically steps scaling_max_freq live)
for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
  [ -w "$g" ] && echo performance > "$g" || true
done

# 2. Preserve 16 KiB numa=fake=8 SDRAM bank interleaving (NEVER transparent_hugepage=always on BCM2712!)
[ -w /sys/kernel/mm/transparent_hugepage/enabled ] && echo madvise > /sys/kernel/mm/transparent_hugepage/enabled || true
for order in /sys/kernel/mm/transparent_hugepage/hugepages-*/enabled; do
  [ -w "$order" ] && echo never > "$order" || true
done

# 3. Eliminate swap thrashing & page-cache eviction during 8-12 GiB MoE inference
swapoff -a 2>/dev/null || true
sysctl -q -w \
  vm.swappiness=0 \
  vm.vfs_cache_pressure=10 \
  vm.dirty_ratio=40 \
  vm.dirty_background_ratio=10 \
  kernel.sched_autogroup_enabled=0 2>/dev/null || true

# 4. Runtime-mask non-inference background daemons ONLY for this TarkhOS boot (/run only)
MASK_UNITS=(
  user@1000.service
  avahi-daemon.service
  avahi-daemon.socket
  rpi-zram-writeback.timer
  dev-zram0.swap
  triggerhappy.service
  ModemManager.service
  bluetooth.service
)
for u in "${MASK_UNITS[@]}"; do
  systemctl stop "$u" 2>/dev/null || true
  systemctl mask --runtime "$u" 2>/dev/null || true
done

mkdir -p /run/tarkhos
TARKH_USER="$(id -nu 1000 2>/dev/null || echo root)"
chown "${TARKH_USER}:${TARKH_USER}" /run/tarkhos 2>/dev/null || true
date -Is > /run/tarkhos-active
