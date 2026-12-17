<p align="center">
  <img src="./assets/tarkhos_v0_hero_banner.svg" alt="TarkhOS v0 — Bare-Metal Inference OS for Tarkh v2.2 on Raspberry Pi 5" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/RubenTorney/tarkh"><img src="https://img.shields.io/badge/Inference_Engine-Tarkh_v2.2-111111?style=for-the-badge&logo=github&logoColor=white" alt="Tarkh v2.2" /></a>
  <a href="https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2"><img src="https://img.shields.io/badge/Quants-Qwen4--35B_Tarkh_Mobile_v2-18181B?style=for-the-badge&logo=huggingface&logoColor=white" alt="Qwen4-35B Quants" /></a>
  <a href="https://github.com/RubenTorney/kurhah-v2"><img src="https://img.shields.io/badge/Multi--GPU-Kurhah_v2-27272A?style=for-the-badge" alt="Kurhah v2" /></a>
  <a href="#benchmarks--quality-05k-to-256k"><img src="https://img.shields.io/badge/Qwen4--35B_Pi_5-32.3_tok/s_(34.6_pk)-2D6A4F?style=for-the-badge" alt="32.3 tok/s" /></a>
</p>

*Lire en français : [README.fr.md](./README.fr.md)*

# TarkhOS v0 — Bare-Metal Inference OS for Raspberry Pi 5

> **By [Ruben Torney](https://rubentorney.com)** · Built to transform [**`Tarkh v2.2`**](https://github.com/RubenTorney/tarkh) and the [**`Tarkh v2` quantized MoE models**](https://huggingface.co/RTorney) into a bare-metal-speed Raspberry Pi 5 local AI appliance — pushing **`Qwen4-35B-A3B` (`7.96 GiB`)** up to **`32.32 tok/s` sustained (`34.60 tok/s` peak)** across **`0.5K → 256K` context** with **`0` swap**, **`<= 79.0 °C` max**, and **`100%` SHA-256 bit-exact output parity**.

---

## Why TarkhOS?

Standard Raspberry Pi OS ships 60+ background services, a desktop compositor, preemptive kernel ticks, swap/zram contention, and a static `910 MHz` internal fabric that leaves **20–44% of real inference performance on the table** and triggers `9,000+` major page faults when loading an `8 GiB` 35B MoE model.

**TarkhOS v0** is an ultra-minimal, **anti-brick hardware multiboot (`tryboot`)** operating environment built specifically around **`quanta_core` (`Tarkh v2.2`)** on **Raspberry Pi 5 (`BCM2712D0`, `16 GiB`, Active Cooler)**:

1. **Custom Bare-Metal Compute Kernel (`6.18-tarkhos+`)**: `PREEMPT_NONE`, `NO_HZ_FULL=1-3`, `RCU_NOCB_CPU=1-3`, `irqaffinity=0`, `16 KiB` interleaved pages (`numa=fake=8`), `transparent_hugepage=madvise`, stripped of DRM/Audio/BT/Wi-Fi. Boots **11 services / 150 tasks** (vs 60+ / 1,111), freeing **`15.68 GiB` RAM at boot (`+4.5 GiB`, `0 B` swap)** and slashing context switches by **`-91.4%`**.
2. **BCM2712D0 Silicon & Fabric Unlock (`16.49 GB/s` — `96.6%` of Physical Pin Ceiling)**: Combines the official `2026-05` EEPROM (SDRAM fw `4.72` + background refresh) with `gpu_freq=1000` (`core_freq 910 → 1000 MHz`), shattering the widely assumed `14.1 GB/s` Pi 5 RAM wall up to **`16.49 GB/s` (1T)** and **`13.78 GB/s` (3T)**.
3. **Zero-Reboot `Smart OC v2` (`tarkhos-thermd`)**: A `1.5 MiB` RSS C daemon pinned to housekeeping `CPU 0` (`20 Hz` sensor fusion) that drops idle power by **`-60%` (`1500 MHz @ 0.751V`)** between turns, snaps to **`3000 MHz / core 1000 MHz`** in `< 50 ms` on prompt arrival, and uses a predictive PD controller (`T_pred = T_ema + 1.2 · dT/dt`) on the PMIC-optimal ladder (skipping the voltage-inefficient `2900 MHz @ 1.003V` plateau!) to lock sustained loads strictly **`<= 79.0 °C`** — eliminating Broadcom's brutal `85 °C → 1500 MHz` throttle cliff with **zero reboot**.
4. **Classic Swiss-Monochrome AI Appliance Console (`tarkh`)**: Interactive streaming chat (`TTFT / tok/s / °C` HUD) + 1-key **LAN / Tailscale OpenAI-compatible `:8080` server** with copy-ready **`opencode.json` (0-MCP)**, Cursor, Cline, Continue, and `curl` configs so any laptop on your network can code directly against your Pi 5!
5. **100% Non-Destructive Anti-Brick Multiboot (`tryboot`)**: Uses Raspberry Pi 5's native hardware one-shot `tryboot` flag. Your Stock Raspberry Pi OS (`config.txt`, `cmdline.txt`, `kernel_2712.img`) is **never modified** — a normal reboot or power cycle automatically returns to Stock OS.

---

## Built on `Tarkh v2.2` & `RTorney` Tarkh v2 Quants

TarkhOS v0 runs the official [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh) engine (`quanta_core v2.2`, `0-ULP` lossless `DFlash-2` / `EAGLE-3` / `SAM` speculative decoding + `MFlashKV-Edge v2` `0.5K → 256K` KV compression) with zero-pruning `TARKH001` quants hosted on Hugging Face:

| Model Family (`0%` Pruned, Exact Full Vocab) | Recommended Pi 5 Quant | Active Size | Hugging Face Repository | Quality vs BF16 (`4-Bench Avg` / `GSM8K` / `HumanEval` / `Tool-Call`) |
|---|---|---:|---|---|
| **`Qwen4-35B-A3B`** *(Coding Agent Flagship)* | `Tarkh v2.1-M` (`M-NEON`) + `DFlash-2 B=8 v2.5` | **`7.96 GiB`** | [**`RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2) | **`94.8%` BF16** (`70.31%` avg · `72.5%` GSM8K · `61.6%` HumanEval · **`16/16 = 100%` Tool-Call!**) |
| **`Qwen4-35B-A3B`** *(High-Precision 16 GB)* | `Tarkh v2.1-L` (`TVQ3 + TVQ2.5`) | **`11.33 GiB`** | [**`RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2) | **`98.0%` BF16** (`72.67%` avg · `83.0%` GSM8K · `72.6%` HumanEval · **`16/16 = 100%` Tool-Call!**) |
| **`MiniCPM5-15B-A2.5B`** *(Ultra-Fast Compact)* | `Tarkh v2.1-S` / `v2.1-L` + `EAGLE-3 Tree` | **`3.66 / 5.65 GiB`** | [**`RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2) | **`91.1%` / `96.8%` BF16** (`66.60%` avg, beats `IQ2_M` `+0.7 pp`) |
| **`Inkling-2-Mini`** *(26B 3-Loop MoE)* | `Tarkh v2.1-S` / `v2.1-L` + `DFlash-2` | **`5.79 / 9.36 GiB`** | [**`RTorney/Inkling-2-Mini-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/Inkling-2-Mini-Tarkh-Mobile-v2) | **`93.0%` / `98.8%` BF16** (`74.02%` avg, beats `UD-IQ2_XXS` `+1.0 pp`) |

---

## Benchmarks & Quality (`0.5K` to `256K`)

### 1. `Qwen4-35B-A3B` Multi-Context Speed, Temperature & RAM Monitoring (`0.5K → 256K`)

<p align="center">
  <img src="./assets/tarkhos_v0_qwen4_context_scaling.svg" alt="TarkhOS v0 Qwen4-35B 0.5K to 256K Speed, Temp & RAM Scaling" width="100%" />
</p>

| Context Tier (KV RAM) | Stock RPi OS `2.40G` (`Code-Edit` \| `JSON`) | Fixed `3.00G` (`T_pk` \| `Cliff`) | **`TarkhOS Smart OC v2`** (`Code-Edit` avg/pk \| `JSON` avg/pk) | **`Smart OC v2` Peak Temp & ARM Avg** | **RAM `RSS_pk` / `FreeMin` / `Swap`** | **Gain vs Stock OS** |
|---|---:|---:|---:|---:|---:|---:|
| **`0.5K`** (`65 MiB`) | `23.03` \| `11.87 t/s` | `83.4 °C` ⚠️ | **`32.32` / `34.60`** \| **`13.33` / `22.13 t/s`** | **`75.2–78.5 °C`** · `2933 MHz` | `8.44G` / `12.27G` / **`0M`** | **`+40.3%` CE \| `+12.3%` JSON** |
| **`16K`** (`103 MiB`) | `24.44` \| `10.62 t/s` | `84.5 °C` ⚠️ | **`28.97` / `32.85`** \| **`13.22` / `21.98 t/s`** | **`77.9–78.5 °C`** · `2896 MHz` | `8.49G` / `12.27G` / **`0M`** | **`+18.5%` CE \| `+24.5%` JSON** |
| **`32K`** (`126 MiB`) | `22.35` \| `11.56 t/s` | `85.1 °C` ❌ **`1500M`** | **`26.96` / `30.87`** \| **`11.78` / `23.05 t/s`** | **`78.5 °C`** (`0` cliff!) · `2765 MHz` | `8.51G` / `12.29G` / **`0M`** | **`+20.6%` CE \| `-6.6 °C` vs Fix** |
| **`64K`** (`171 MiB`) | `22.57` \| `10.84 t/s` | `84.5 °C` ⚠️ | **`24.93` / `28.47`** \| **`14.09` / `21.27 t/s`** | **`78.5–79.0 °C`** · `2702 MHz` | `8.56G` / `12.21G` / **`0M`** | **`+10.5%` CE \| `+30.0%` JSON** |
| **`128K`** (`171 MiB`) | `20.44` \| `8.22 t/s` | `85.1 °C` ❌ **`1500M`** | **`22.74` / `25.86`** \| **`11.83` / `18.97 t/s`** | **`78.5 °C`** (`0` cliff!) · `2597 MHz` | `8.56G` / `12.21G` / **`0M`** | **`+11.3%` CE \| `+43.9%` JSON** |
| **`256K`** (`261 MiB`) | `17.62` \| `6.68 t/s` | `84.5 °C` ⚠️ | **`19.46` / `22.96`** \| **`7.96` / `16.12 t/s`** | **`77.9–78.5 °C`** · `2486 MHz` | `8.64G` / `12.10G` / **`0M`** | **`+10.4%` CE \| `+19.2%` JSON** |

> **100% Lossless Bit-Exact Guarantee**: Across every model and benchmark, TarkhOS produces **identical SHA-256 token outputs** to Stock Raspberry Pi OS (`temp=0.0`). Zero approximations, zero pruning, zero quality degradation.

### 2. Isolated Gain Breakdown (Pure OS Alone vs Full Silicon Unlock)

<p align="center">
  <img src="./assets/tarkhos_v0_os_vs_silicon_gains.svg" alt="Isolated Ablation: Stock RPi OS vs Pure TarkhOS 2.4G vs TarkhOS Full" width="100%" />
</p>

### 3. Zero-Reboot `Smart OC v2` — Measured BCM2712D0 PMIC `V/f/core` Physics

<p align="center">
  <img src="./assets/tarkhos_v0_smart_oc_pmic_curve.svg" alt="BCM2712D0 PMIC V/f/core Curve & Zero-Reboot Smart OC v2 PD Loop" width="100%" />
</p>

---

## Live TarkhOS AI Console Screenshots (Captured Directly on Raspberry Pi 5)

| Home Dashboard (`Smart OC v2` + Live `:8080`) | LAN / Tailscale OpenAI Server (OpenCode 0-MCP Ready) |
|---|---|
| ![Home Dashboard](./assets/console_01_home_dashboard.png) | ![LAN OpenCode Server](./assets/console_02_lan_opencode_server.png) |

| Live Streaming Chat (`Qwen4-35B-A3B`) | Silicon Audit, Smart OC v2 & Live `16.48 GB/s` RAM Bench |
|---|---|
| ![Live Chat](./assets/console_03_live_chat_qwen4.png) | ![Silicon Bench](./assets/console_04_silicon_bench.png) |

---

## 5-Minute Quick Start (Raspberry Pi 5 16 GB + Active Cooler)

```bash
# 1. Update Raspberry Pi 5 bootloader EEPROM to 2026-05+ (SDRAM fw 4.72 + background refresh)
sudo rpi-eeprom-update -a && sudo reboot

# 2. Clone TarkhOS v0 and run the non-destructive tryboot installer
git clone https://github.com/RubenTorney/tarkhos.git
cd tarkhos
bash install.sh

# 3. Build the dedicated bare-metal kernel (~18 min native on Pi 5; never touches kernel_2712.img)
bash kernel/build_kernel.sh

# 4. Boot safely into TarkhOS (one-shot hardware tryboot — Stock RPi OS stays 100% untouched!)
sudo tarkh-boot turbo3000

# 5. Inside TarkhOS: launch the classic AI console or adjust Smart OC live with ZERO reboot
tarkh                          # Interactive chat + LAN/Tailscale OpenAI :8080 server + RAM bench
tarkh-thermal status           # Live temp, state (IDLE_COOL/TURBO_BURST/SMART_CRUISE), ARM/core MHz, PMIC V/A
tarkh-thermal quiet            # Switch live (<1 ms, 0 reboot) to whisper-quiet < 72 °C 24/7 mode
tarkh-thermal smart            # Switch live back to default Smart OC v2 (3.00G burst + 78.5 °C cruise)
sudo tarkh-boot stock          # Return anytime to Stock Raspberry Pi OS
```

---

## Complete Documentation

- [**Installation, EEPROM & Anti-Brick Multiboot Tutorial (`docs/INSTALL-TRYBOOT.md`)**](./docs/INSTALL-TRYBOOT.md)
- [**Zero-Reboot `Smart OC v2`, RAM, CPU & Thermal Monitoring (`docs/SMART-OC-THERMAL.md`)**](./docs/SMART-OC-THERMAL.md)
- [**Full Speed, Thermal, RAM & Model Quality Benchmarks (`docs/BENCHMARKS-AND-QUALITY.md`)**](./docs/BENCHMARKS-AND-QUALITY.md)
- [**BCM2712D0 Silicon Ceiling, Cortex-A76 PMU & Rejected Dead Ends (`docs/SILICON-ARCHITECTURE.md`)**](./docs/SILICON-ARCHITECTURE.md)

---

## Ecosystem by Ruben Torney

- [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh) — `Tarkh v2.2` inference engine (Android, iOS, macOS, Linux, Raspberry Pi 5)
- [**`RubenTorney/kurhah-v2`**](https://github.com/RubenTorney/kurhah-v2) — Simplified C++20/CUDA `DeepSeek-V4.1-Flash-1214` engine (`44.4–59.7 tok/s` on `2× RTX 3090`)
- [**`RTorney` on Hugging Face**](https://huggingface.co/RTorney) — Official `Tarkh v2` & `Kurhah TKEX` quantized models

## License

Apache License 2.0 — Copyright © 2026 **Ruben Torney** ([rubentorney.com](https://rubentorney.com)).
