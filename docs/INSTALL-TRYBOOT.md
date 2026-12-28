# Installation, EEPROM Upgrade & Anti-Brick Multiboot Tutorial (`tryboot`)

> **Hardware Target**: Raspberry Pi 5 (`16 GiB` recommended for `Qwen4-35B-A3B`; `8 GiB` works with `MiniCPM5-15B-A2.5B` & `Inkling-2-Mini-S`), Official Active Cooler, NVMe SSD (PCIe Gen 2/3).

---

## 1. Prerequisites & Bootloader EEPROM Upgrade (`+6.8%` Pure RAM Bandwidth)

Before installing TarkhOS, upgrade your Raspberry Pi 5 bootloader EEPROM to **`2026-05` or newer** so you unlock Broadcom SDRAM firmware `4.72`, `2712d0` background SDRAM refresh, and `iommu_dma_numa_policy=interleave`:

```bash
# Check current EEPROM date
vcgencmd version

# Update to latest stable EEPROM
sudo apt-get update && sudo apt-get install -y rpi-eeprom
sudo rpi-eeprom-update -a
sudo reboot
```

Verify after reboot:
```bash
vcgencmd version
# Expected: 2026/05/26 or newer
```

---

## 2. Install `Tarkh v2.4.3` (`quanta_core`) & Download Quants

TarkhOS v0.2 accelerates [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh) (`quanta_core v2.4.3`, featuring ARM64 4D-VQ 0-ULP kernels, native `K4V4 + Adaptive BinKV-Q4 + MFlashKV-Edge v3.2 Elastic`, and automatic `tarkhos-thermd` detection in `PowerGovernor`) and Ruben Torney's quantized MoE models from Hugging Face:

```bash
# Build quanta_core v2.4.3 natively on Raspberry Pi 5 (Cortex-A76 DOTPROD + FP16)
git clone https://github.com/RubenTorney/tarkh.git ~/tarkh
cd ~/tarkh
g++ -std=c++20 -O3 -mcpu=cortex-a76 -fno-math-errno -fno-trapping-math -flto=4 \
    -Iquanta_core quanta_core/main.cpp -o ~/.local/bin/quanta_core -lpthread -ldl

# Download Qwen4-35B-A3B (7.96 GiB Tier M-NEON + DFlash-2 B=8 v2.5 drafter)
pip3 install --break-system-packages -q huggingface_hub
huggingface-cli download RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2 \
  --local-dir ~/models/tarkh_v21_qwen4_m_neon
```

You can also download compact/high-precision companions:
- [`RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2`](https://huggingface.co/RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2) (`3.66 GiB` S / `5.65 GiB` L)
- [`RTorney/Inkling-2-Mini-Tarkh-Mobile-v2`](https://huggingface.co/RTorney/Inkling-2-Mini-Tarkh-Mobile-v2) (`5.79 GiB` S / `9.36 GiB` L)

---

## 3. Install TarkhOS v0.2 (100% Non-Destructive)

For beginners, run the **interactive guided setup wizard** (auto-checks Pi 5 8 GB vs 16 GB RAM, Active Cooler, EEPROM date, fetches prebuilt `quanta_core` with native compile fallback, and lets you pick a starter model in 1 step):

```bash
git clone https://github.com/RubenTorney/tarkhos.git ~/tarkhos
cd ~/tarkhos
bash setup/tarkh-setup.sh        # Add --lang fr for French, or --check-only for hardware audit only
```

*(Prefer the raw non-interactive installer? Run `bash install.sh` directly.)*

What `install.sh` installs (without touching `/boot/firmware/config.txt`, `cmdline.txt`, or `kernel_2712.img`):
- `/usr/local/sbin/tarkhos-thermd`: Zero-reboot `Smart OC v2` closed-loop C daemon (`1.5 MiB` RSS)
- `/usr/local/bin/tarkhos-console` (aliased `tarkh-console` & `tarkh`): Classic Swiss-Monochrome AI Console with 6 languages (`en, fr, es, de, zh, ja`), **`[H]` Beginner Checklist & FAQ**, scannable terminal QR codes (`tarkhos_qr.py`), automatic `K4V4 + Adaptive BinKV-Q4 + MFlashKV v3.2` wiring on `Qwen4-35B` and `MiniCPM5-15B`, and lossless exact 3-pass default on `Inkling-2-Mini`
- `/usr/local/bin/tarkh-setup` & `/usr/local/bin/tarkhos-web-setup`: Guided CLI setup wizard + zero-dependency browser onboarding UI (`http://<pi-ip>:8090`) so beginners can pick models, start `:8080`, scan QR codes, and test chat without SSH
- `/usr/local/bin/tarkh-boot`, `tarkh-thermal`, `tarkh-status`, `pi5_bw`, `a76_pmu`
- `/etc/systemd/system/tarkhos.target` & companion units (`tarkhos-tune`, `tarkhos-thermd`, `tarkhos-console`): active **only** when booting with `systemd.unit=tarkhos.target`
- `/boot/firmware/cmdline_tarkh.txt`: dedicated kernel cmdline preserving your exact `root=` UUID/PARTUUID

---

## 4. Build the Dedicated Compute Kernel (`kernel_tarkh.img`)

```bash
cd ~/tarkhos
bash kernel/build_kernel.sh
```
- Takes ~18 minutes natively on Raspberry Pi 5 (`-j4`).
- Produces `/boot/firmware/kernel_tarkh.img` (`~11 MiB`) and `/boot/firmware/initramfs_tarkh` (`~17 MiB`).
- Never modifies stock `kernel_2712.img` or `initramfs_2712`.

---

## 5. Safe Anti-Brick Hardware Multiboot (`tryboot`)

Raspberry Pi 5's bootloader supports a hardware one-shot `tryboot` flag (`reboot "0 tryboot"`): on that single reboot, firmware loads `/boot/firmware/tryboot.txt` instead of `config.txt`. **If anything ever hangs, crashes, or loses power, the next reboot automatically boots your untouched Stock Raspberry Pi OS.**

```bash
sudo tarkh-boot tarkhos     # TarkhOS 2.40 GHz Silent (pure OS gain, zero OC)
sudo tarkh-boot turbo       # TarkhOS 2.80 GHz + core=1000 MHz
sudo tarkh-boot turbo3000   # TarkhOS EXTREME 3.00 GHz + core=1000 MHz + Smart OC v2 (Recommended!)
sudo tarkh-boot stock       # Return immediately to Stock Raspberry Pi OS
```

Verify you are inside TarkhOS:
```bash
tarkh-status
tarkh-thermal status
```

---

## 6. Connect OpenCode, Cursor, Cline or Continue from Another PC on Your LAN

Launch `tarkh` on the Pi 5, press **`[2]`** (`LAN / OpenCode Server`), and start `:8080`. Then configure your laptop/desktop:

```json
// ~/.config/opencode/opencode.json (0-MCP pure fast local coding)
{
  "$schema": "https://opencode.ai/config.json",
  "provider": {
    "tarkhos-pi5": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "TarkhOS Pi 5",
      "options": {
        "baseURL": "http://192.168.1.50:8080/v1",
        "apiKey": "tarkh-local"
      },
      "models": {
        "quanta-local": {
          "name": "Qwen4-35B-A3B (Pi 5)",
          "limit": { "context": 16384, "output": 4096 }
        }
      }
    }
  },
  "model": "tarkhos-pi5/quanta-local"
}
```
Replace `192.168.1.50` with your Pi 5's LAN or Tailscale IP shown in the `tarkh` header bar.
