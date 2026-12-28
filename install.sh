#!/usr/bin/env bash
# TarkhOS v0.2.0 Safe Anti-Brick Multiboot Installer for Raspberry Pi 5 (16 GB + Active Cooler)
# Powered by Tarkh v2.4.3 (4D-VQ, Native K4V4, Adaptive BinKV-Q4, MFlashKV v3.2 Elastic, LoopFill)
# Stock Raspberry Pi OS config.txt, cmdline.txt, and kernel_2712.img are NEVER modified!
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"

echo "=== TarkhOS v0.2.0 Installer (Anti-Brick Hardware tryboot) ==="
if ! grep -q "Raspberry Pi 5" /proc/device-tree/model 2>/dev/null; then
  echo "WARNING: This installer targets Raspberry Pi 5 (BCM2712D0). Continuing anyway..."
fi

echo "[1/5] Compiling Zero-Reboot Smart OC v2 daemon (tarkhos-thermd) & micro-benchmarks..."
gcc -O2 -Wall "$ROOT/daemon/tarkhos_thermd.c" -o /tmp/tarkhos-thermd
gcc -O3 -march=armv8.2-a "$ROOT/bench/pi5_bw.c" -o /tmp/pi5_bw -lpthread
gcc -O2 "$ROOT/bench/a76_pmu.c" -o /tmp/a76_pmu
sudo install -m 0755 /tmp/tarkhos-thermd /usr/local/sbin/tarkhos-thermd
sudo install -m 0755 /tmp/pi5_bw /usr/local/bin/pi5_bw
sudo install -m 0755 /tmp/a76_pmu /usr/local/bin/a76_pmu
rm -f /tmp/tarkhos-thermd /tmp/pi5_bw /tmp/a76_pmu

echo "[2/5] Installing TarkhOS console, guided setup & browser wizard..."
python3 -c "import rich" 2>/dev/null || pip3 install --break-system-packages -q rich
sudo mkdir -p /usr/local/lib/tarkhos
sudo install -m 0644 "$ROOT/console/tarkhos_qr.py" /usr/local/lib/tarkhos/tarkhos_qr.py
sudo install -m 0644 "$ROOT/console/tarkhos_console.py" /usr/local/lib/tarkhos/tarkhos_console.py
sudo install -m 0755 "$ROOT/console/tarkhos_console.py" /usr/local/bin/tarkhos-console
sudo ln -sf /usr/local/bin/tarkhos-console /usr/local/bin/tarkh-console
sudo ln -sf /usr/local/bin/tarkhos-console /usr/local/bin/tarkh
sudo install -m 0755 "$ROOT/setup/tarkh-setup.sh" /usr/local/bin/tarkh-setup
sudo install -m 0755 "$ROOT/setup/tarkhos_web_setup.py" /usr/local/bin/tarkhos-web-setup
sudo install -m 0755 "$ROOT/system/tarkhos-tune.sh" /usr/local/sbin/tarkhos-tune.sh
sudo install -m 0755 "$ROOT/system/tarkh-boot" /usr/local/bin/tarkh-boot
sudo install -m 0755 "$ROOT/system/tarkh-thermal" /usr/local/bin/tarkh-thermal
sudo install -m 0755 "$ROOT/system/tarkh-status" /usr/local/bin/tarkh-status

echo "[3/5] Installing isolated tarkhos.target & systemd services (zero impact on Stock OS)..."
sudo install -m 0644 "$ROOT/system/tarkhos.target" /etc/systemd/system/tarkhos.target
sudo install -m 0644 "$ROOT/system/tarkhos-tune.service" /etc/systemd/system/tarkhos-tune.service
sudo install -m 0644 "$ROOT/system/tarkhos-thermd.service" /etc/systemd/system/tarkhos-thermd.service
sudo install -m 0644 "$ROOT/system/tarkhos-console.service" /etc/systemd/system/tarkhos-console.service
sudo mkdir -p /etc/systemd/system/tarkhos.target.wants
for u in NetworkManager.service ssh.service systemd-journald.service systemd-udevd.service systemd-logind.service systemd-timesyncd.service tarkhos-tune.service tarkhos-thermd.service tarkhos-console.service; do
  [ -e "/lib/systemd/system/$u" ] && sudo ln -sf "/lib/systemd/system/$u" "/etc/systemd/system/tarkhos.target.wants/$u"
  [ -e "/etc/systemd/system/$u" ] && sudo ln -sf "/etc/systemd/system/$u" "/etc/systemd/system/tarkhos.target.wants/$u"
done
[ -e /lib/systemd/system/tailscaled.service ] && sudo ln -sf /lib/systemd/system/tailscaled.service /etc/systemd/system/tarkhos.target.wants/tailscaled.service
sudo systemctl daemon-reload

echo "[4/5] Writing TarkhOS cmdline_tarkh.txt (preserving your existing root= partition)..."
ROOT_PART="$(awk '{for(i=1;i<=NF;i++) if($i~/^root=/) print $i}' /boot/firmware/cmdline.txt)"
echo "console=serial0,115200 console=tty1 ${ROOT_PART} rootfstype=ext4 fsck.repair=yes rootwait cfg80211.ieee80211_regdom=FR systemd.unit=tarkhos.target transparent_hugepage=madvise nohz_full=1-3 rcu_nocbs=1-3 irqaffinity=0 mitigations=off cpufreq.default_governor=performance" \
  | sudo tee /boot/firmware/cmdline_tarkh.txt >/dev/null

echo "[5/5] Next steps:"
if [ ! -f /boot/firmware/kernel_tarkh.img ]; then
  echo "  1. Build the custom PREEMPT_NONE + NO_HZ_FULL kernel (~18 min): bash kernel/build_kernel.sh"
fi
echo "  2. Update Raspberry Pi 5 EEPROM to 2026-05+ (SDRAM fw 4.72): sudo rpi-eeprom-update -a"
echo "  3. Install Tarkh v2.4.3 (quanta_core) from https://github.com/RubenTorney/tarkh"
echo "  4. Boot safely via anti-brick one-shot tryboot: sudo tarkh-boot turbo3000"
echo "     (Any normal reboot or power cycle automatically returns to your untouched Stock RPi OS!)"
