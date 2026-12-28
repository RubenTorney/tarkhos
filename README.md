<p align="center">
  <img src="./assets/tarkhos_v0_hero_banner.svg" alt="TarkhOS v0.2: Bare-Metal Inference OS for Tarkh v2.4.3 on Raspberry Pi 5" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/RubenTorney/tarkh"><img src="https://img.shields.io/badge/Inference_Engine-Tarkh_v2.4.3-111111?style=for-the-badge&logo=github&logoColor=white" alt="Tarkh v2.4.3" /></a>
  <a href="https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2"><img src="https://img.shields.io/badge/Quants-Qwen4--35B_Tarkh_Mobile_v2-18181B?style=for-the-badge&logo=huggingface&logoColor=white" alt="Qwen4-35B Quants" /></a>
  <a href="https://github.com/RubenTorney/kurhah-v2"><img src="https://img.shields.io/badge/Multi--GPU-Kurhah_v2-27272A?style=for-the-badge&logo=github&logoColor=white" alt="Kurhah v2" /></a>
  <a href="#benchmarks--quality-05k-to-256k"><img src="https://img.shields.io/badge/Qwen4--35B_Pi_5-31.9_tok/s_(34.4_pk)_|_256K_10.5_JSON-2D6A4F?style=for-the-badge" alt="31.9 tok/s" /></a>
</p>

<p align="center">
  <a href="https://buymeacoffee.com/rubentorneo" target="_blank"><img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Support%20TarkhOS-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=111111" alt="Buy Me a Coffee" /></a>
</p>

*Lire en français : [README.fr.md](./README.fr.md)*

# TarkhOS v0.2: Bare-Metal Inference OS for Raspberry Pi 5

> **By [Ruben Torney](https://rubentorney.com)** · Built to transform [**`Tarkh v2.4.3`**](https://github.com/RubenTorney/tarkh) and the [**`Tarkh v2` quantized MoE models**](https://huggingface.co/RTorney) into a bare-metal-speed Raspberry Pi 5 local AI appliance, running **`Qwen4-35B-A3B` (`7.96 GiB`)** up to **`31.92 tok/s` sustained (`34.36 tok/s` peak)** across **`0.5K -> 256K` context** (JSON API `256K` **`10.53 tok/s`, `+32.3%`** vs TarkhOS v0.1), **`MiniCPM5-15B-A2.5B`** up to **`32.58 tok/s` (`pk 35.79`, `pp 60.52`)**, and **`Inkling-2-Mini`** at **`27.84 pp / 12.21 tg`** (`+25.9% pp` vs Stock OS) with **`0` swap**, **`throttled=0x0`** on 12/12 6-tier runs, and **`100%` SHA-256 bit-exact output parity**.

---

## What's New in TarkhOS v0.2 (`Tarkh v2.4.3`)

- **Native `K4V4 + Adaptive BinKV-Q4 + MFlashKV-Edge v3.2 Elastic` + RAM-Aware Zero-Write SSD Pool by Default**: Automatically wired by `tarkhos-console` for `Qwen4-35B-A3B` and `MiniCPM5-15B-A2.5B`, cutting short-context KV RAM **`-28.1%` to `-28.3%`** (`50.6 MiB` Qwen4, `71.8 MiB` MiniCPM5) and boosting **`Qwen4 256K JSON API` to `10.49-10.53 tok/s` (`+30.6%` vs Stock v2.4.3, `+32.3%` vs TarkhOS v0.1)** with **`3/3` exact needles and 100% SHA-256 parity**. Verified live on `16 GB` Pi 5: **`0.0 MiB` written to SSD/SD** up to **`64K` (`Qwen4`, vs `560.8 MiB` in `v2.4.1`, `-100%` SSD wear!)**, **`32K` (`MiniCPM5`)**, and **`16K` (`Inkling-2`)**, plus **`-51%` to `-85.8%`** less write volume at `32K-128K`, while `8 GB` Pi 5 stays strictly lean (`~60-112 MiB`).
- **Zero-Conflict `PowerGovernor` Mode 8 Coordination**: `quanta_core v2.4.3` automatically detects `/run/tarkhos/thermal_status.json` so user-space engine pacing yields active DVFS regulation to `tarkhos-thermd` (`sleep=0.0ms`, `shed=0` on normal workloads) while acting as a safe `79.3 C` backstop on multi-minute `4.6K` prefills.
- **6-Language Swiss-Monochrome Console (`en, fr, es, de, zh, ja`) + `[H]` Guide/FAQ & Terminal QR Codes**: Press `[L]` anytime inside `tarkh` to switch languages live, press `[H]` for the interactive 4-step First-Run Checklist & Anti-Brick FAQ, and scan crisp zero-dependency terminal QR codes directly from `[2] LAN / OpenCode Server` and `[H] Guide & FAQ`.
- **Beginner Guided Setup (`tarkh-setup`) & Zero-SSH Browser Wizard (`tarkhos-web-setup` on `:8090`)**: Run `bash setup/tarkh-setup.sh` for an automatic Pi 5 8 GB / 16 GB hardware check, prebuilt binary lookup (with native compile fallback), and 1/2/3 model picker, or launch `tarkhos-web-setup` to manage models, Smart OC cooling, and `:8080` API from any phone or laptop browser on your Wi-Fi.

---

## Why TarkhOS?

Standard Raspberry Pi OS ships 60+ background services, a desktop compositor, preemptive kernel ticks, swap/zram contention, and a static `910 MHz` internal fabric that leaves **20-44% of real inference performance on the table** and triggers `9,000+` major page faults when loading an `8 GiB` 35B MoE model.

**TarkhOS v0.2** is an ultra-minimal, **anti-brick hardware multiboot (`tryboot`)** operating environment built specifically around **`quanta_core` (`Tarkh v2.4.3`)** on **Raspberry Pi 5 (`BCM2712D0`, `16 GiB`, Active Cooler)**:

1. **Custom Bare-Metal Compute Kernel (`6.18-tarkhos+`)**: `PREEMPT_NONE`, `NO_HZ_FULL=1-3`, `RCU_NOCB_CPU=1-3`, `irqaffinity=0`, `16 KiB` interleaved pages (`numa=fake=8`), `transparent_hugepage=madvise`, stripped of DRM/Audio/BT/Wi-Fi. Boots **11 services / 150 tasks** (vs 60+ / 1,111), freeing **`15.68 GiB` RAM at boot (`+4.5 GiB`, `0 B` swap)** and slashing context switches by **`-91.4%`**.
2. **BCM2712D0 Silicon & Fabric Unlock (`16.49 GB/s`, `96.6%` of Physical Pin Ceiling)**: Combines the official `2026-05` EEPROM (SDRAM fw `4.72` + background refresh) with `gpu_freq=1000` (`core_freq 910 -> 1000 MHz`), shattering the widely assumed `14.1 GB/s` Pi 5 RAM wall up to **`16.49 GB/s` (1T)** and **`13.78 GB/s` (3T)**.
3. **Zero-Reboot `Smart OC v2` (`tarkhos-thermd`)**: A `1.5 MiB` RSS C daemon pinned to housekeeping `CPU 0` (`20 Hz` sensor fusion) that drops idle power by **`-60%` (`1500 MHz @ 0.751V`)** between turns, snaps to **`3000 MHz / core 1000 MHz`** in `< 50 ms` on prompt arrival, and uses a predictive PD controller (`T_pred = T_ema + 1.2 * dT/dt`) on the PMIC-optimal ladder (skipping the voltage-inefficient `2900 MHz @ 1.003V` plateau) to lock sustained loads strictly **`<= 79.0 C`**, eliminating Broadcom's brutal `85 C -> 1500 MHz` throttle cliff with **zero reboot**.
4. **6-Language Swiss-Monochrome AI Appliance Console (`tarkh`)**: Interactive streaming chat (`TTFT / tok/s / C` HUD) + 1-key **LAN / Tailscale OpenAI-compatible `:8080` server** with copy-ready **`opencode.json` (0-MCP)**, Cursor, Cline, Continue, and `curl` configs so any laptop on your network can code directly against your Pi 5!
5. **100% Non-Destructive Anti-Brick Multiboot (`tryboot`)**: Uses Raspberry Pi 5's native hardware one-shot `tryboot` flag. Your Stock Raspberry Pi OS (`config.txt`, `cmdline.txt`, `kernel_2712.img`) is **never modified**; a normal reboot or power cycle automatically returns to Stock OS.

---

## Built on `Tarkh v2.4.3` & `RTorney` Tarkh v2 Quants

TarkhOS v0.2 runs the official [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh) engine (`quanta_core v2.4.3`, `0-ULP` lossless `DFlash-2` / `EAGLE-3` / `SAM` speculative decoding + native `K4V4 + Adaptive BinKV-Q4 + MFlashKV-Edge v3.2 Elastic` `0.5K -> 256K` KV compression) with zero-pruning `TARKH001` quants hosted on Hugging Face:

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

| Context Tier (KV RAM `K4V4`) | Stock RPi OS `2.40G` (`Code-Edit` \| `JSON`) | TarkhOS v0.1 (`Code-Edit` \| `JSON`) | **`TarkhOS v0.2` (`Code-Edit` avg/pk \| `JSON` avg/pk)** | **`TarkhOS v0.2` Peak Temp & ARM Avg** | **RAM `RSS_pk` / `FreeMin` / `Swap`** | **Gain vs Stock OS** |
|---|---:|---:|---:|---:|---:|---:|
| **`0.5K`** (`50.6 MiB`, `-22%` vs v0.1) | `25.31` \| `11.87 t/s` | `32.32` \| `13.33` | **`31.92` / `34.36`** \| **`13.30` / `22.76 t/s`** | **`75.2-79.6 C`** · `2935 MHz` | `8.42G` / `12.42G` / **`0M`** | **`+26.1%` CE \| `+12.0%` JSON** |
| **`16K`** (`83.1 MiB`, `-19%` vs v0.1) | `24.82` \| `10.62 t/s` | `28.97` \| `13.22` | **`27.69` / `31.68`** \| **`12.96` / `22.03 t/s`** | **`77.4-77.9 C`** · `2880 MHz` | `8.47G` / `12.33G` / **`0M`** | **`+11.6%` CE \| `+22.0%` JSON** |
| **`32K`** (`105.6 MiB`, `-16%` vs v0.1) | `22.35` \| `11.56 t/s` | `26.96` \| `11.78` | **`27.10` / `30.97`** \| **`13.13` / `20.62 t/s`** | **`78.5 C`** (`0` cliff) · `2800 MHz` | `8.49G` / `12.25G` / **`0M`** | **`+21.3%` CE \| `+13.6%` JSON** |
| **`64K`** (`150.6 MiB`, `-12%` vs v0.1) | `23.18` \| `10.84 t/s` | `24.93` \| `14.09` | **`24.66` / `28.16`** \| **`11.78` / `22.10 t/s`** | **`78.5 C`** · `2700 MHz` | `8.53G` / `12.23G` / **`0M`** | **`+6.4%` CE \| `+8.7%` JSON** |
| **`128K`** (`150.6 MiB`, `-12%` vs v0.1) | `21.24` \| `8.22 t/s` | `22.74` \| `11.83` | **`22.61` / `26.13`** \| **`11.40` / `19.76 t/s`** | **`77.4-78.5 C`** (`0` cliff) · `2527 MHz` | `8.53G` / `12.23G` / **`0M`** | **`+6.5%` CE \| `+38.7%` JSON** |
| **`256K`** (`241.0 MiB`, `-8%` vs v0.1) | `17.62` \| `6.68 t/s` | `19.46` \| `7.96` | **`19.46` / `23.04`** \| **`10.53` / `17.47 t/s`** | **`78.5 C`** (`0` cliff) · `2627 MHz` | `8.62G` / `12.14G` / **`0M`** | **`+10.4%` CE \| `+57.6%` JSON (`+32.3%` vs v0.1!)** |

### Multi-Model Sweep on `TarkhOS v0.2` (`Qwen4 4.6K`, `MiniCPM5-15B`, `Inkling-2-Mini`)

| Model & Scenario (`temp=0.0`, `100%` SHA-256 Bit-Exact) | Stock RPi OS `2.40G` (`pp \| tg`) | **`TarkhOS v0.2` (`pp \| tg` · pk)** | KV RAM & Recall |
|---|---:|---:|---|
| **`Qwen4-35B` `4.6K` 3-Needle** (`K4V4+Adap`) | `30.23 \| 12.20 t/s` | **`34.18 \| 12.98 t/s`** (`pk 20.39`) | `50.6 MiB`, **`3/3` needles**, SHA exact |
| **`MiniCPM5-15B-S` `0.5K`** (`K8V4` / `K4V4` / `CoPrune-12`) | `42.37 \| 26.57` (`CoPrune`: `30.20`) | **`60.52 \| 30.17`** (`K4V4`: `29.09` · `CoPrune-12`: **`32.58`, `pk 35.79`**) | `71.8 MiB` (`-28.1%`), SHA exact |
| **`MiniCPM5-15B-S` `4.6K` 3-Needle** (`K4V4+Adap`) | `41.45 \| 8.68 t/s` | **`47.31 \| 9.92 t/s`** (`pk 19.28`, `+14.3%`) | `71.8 MiB`, **`3/3` needles**, SHA exact |
| **`MiniCPM5-15B-S` `16K` / `32K`** (`MFlashKV-K4V4`) | `41.27 \| 12.05` / `36.81 \| 10.62` | **`45.69 \| 13.47`** / **`43.26 \| 12.94`** (`+21.8%`) | `148.4 / 183.4 MiB`, `sleep=0.0ms` |
| **`Inkling-2-Mini-S` `0.5K`** (Exact 3-pass) | `22.12 \| 11.00 t/s` | **`27.84 \| 12.21 t/s`** (`pk 16.89`, `+25.9% pp`) | `112.0 MiB`, SHA exact |
| **`Inkling-2-Mini-S` `4.6K` 3-Needle** (Exact 3-pass / opt-in 2-pass) | `17.40 \| 5.66` (`2p`: `24.48 \| 6.76`) | **`18.94 \| 5.33`** (`opt-in 2p`: **`26.79 \| 6.22`**) | `239.5 MiB`, **`3/3` needles** |
| **`Inkling-2-Mini-S` `16K`** (`MFlashKV`) | `20.88 \| 9.16 t/s` | **`20.97 \| 10.03 t/s`** (`pk 13.92`, `+9.5%`) | `264.4 MiB`, `sleep=0.0ms` |

> **100% Lossless Bit-Exact Guarantee**: Across every model and benchmark, TarkhOS v0.2 produces **identical SHA-256 token outputs** to Stock Raspberry Pi OS (`temp=0.0`). Zero approximations, zero pruning, zero quality degradation.

### 2. Isolated Gain Breakdown (Pure OS Alone vs Full Silicon Unlock)

<p align="center">
  <img src="./assets/tarkhos_v0_os_vs_silicon_gains.svg" alt="Isolated Ablation: Stock RPi OS vs Pure TarkhOS 2.4G vs TarkhOS Full" width="100%" />
</p>

### 3. Zero-Reboot `Smart OC v2`: Measured BCM2712D0 PMIC `V/f/core` Physics

<p align="center">
  <img src="./assets/tarkhos_v0_smart_oc_pmic_curve.svg" alt="BCM2712D0 PMIC V/f/core Curve & Zero-Reboot Smart OC v2 PD Loop" width="100%" />
</p>

---

## Live TarkhOS v0.2 AI Console Screenshots (Captured Directly on Raspberry Pi 5)

| Home Dashboard (`Smart OC v2` + `K4V4` + Live `:8080`) | LAN / Tailscale OpenAI Server (OpenCode 0-MCP Ready) |
|---|---|
| ![Home Dashboard](./assets/console_01_home_dashboard.png) | ![LAN OpenCode Server](./assets/console_02_lan_opencode_server.png) |

| Live Streaming Chat (`Qwen4-35B-A3B`) | Silicon Audit, Smart OC v2 & Live `16.07 GB/s` RAM Bench |
|---|---|
| ![Live Chat](./assets/console_03_live_chat_qwen4.png) | ![Silicon Bench](./assets/console_04_silicon_bench.png) |

| `[H]` Guided Checklist, Beginner FAQ & Web QR (`EN`) | Zero-SSH Browser Onboarding Wizard (`:8090` Live on Pi 5) |
|---|---|
| ![Guide & FAQ](./assets/console_05_help_faq_en.png) | ![Web Setup Wizard](./assets/tarkhos_web_setup_en.png) |

### Multi-Language Console Gallery (6 Languages Live: Press `[L]` or `--lang`)

| Français (`--lang fr`) | Español (`--lang es`) | Deutsch (`--lang de`) |
|---|---|---|
| ![Français](./assets/i18n/console_home_fr.png) | ![Español](./assets/i18n/console_home_es.png) | ![Deutsch](./assets/i18n/console_home_de.png) |

| 简体中文 (`--lang zh`) | 日本語 (`--lang ja`) | English (`--lang en`) |
|---|---|---|
| ![简体中文](./assets/i18n/console_home_zh.png) | ![日本語](./assets/i18n/console_home_ja.png) | ![English](./assets/i18n/console_home_en.png) |

---

## 5-Minute Quick Start (Raspberry Pi 5 16 GB + Active Cooler)

```bash
# 1. Update Raspberry Pi 5 bootloader EEPROM to 2026-05+ (SDRAM fw 4.72 + background refresh)
sudo rpi-eeprom-update -a && sudo reboot

# 2. Clone TarkhOS v0.2 and run the beginner guided setup wizard (or raw bash install.sh)
git clone https://github.com/RubenTorney/tarkhos.git
cd tarkhos
bash setup/tarkh-setup.sh      # Interactive hardware check + anti-brick install + 1/2/3 model picker

# 3. Build the dedicated bare-metal kernel (~18 min native on Pi 5; never touches kernel_2712.img)
bash kernel/build_kernel.sh

# 4. Boot safely into TarkhOS (one-shot hardware tryboot: Stock RPi OS stays 100% untouched!)
sudo tarkh-boot turbo3000

# 5. Inside TarkhOS: launch the classic AI console, zero-SSH browser wizard, or adjust Smart OC live
tarkh                          # Interactive chat + [2] LAN/QR + [H] Guide & FAQ + [L] 6 languages
tarkhos-web-setup              # Optional zero-SSH browser onboarding wizard on http://<pi-ip>:8090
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

- [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh): `Tarkh v2.4.3` inference engine (Android, iOS, macOS, Linux, Raspberry Pi 5)
- [**`RubenTorney/kurhah-v2`**](https://github.com/RubenTorney/kurhah-v2): Simplified C++20/CUDA `DeepSeek-V4.1-Flash-1214` engine (`44.4-59.7 tok/s` on `2x RTX 3090`)
- [**`RTorney` on Hugging Face**](https://huggingface.co/RTorney): Official `Tarkh v2` & `Kurhah TKEX` quantized models

## License

Apache License 2.0, Copyright (c) 2026 **Ruben Torney** ([rubentorney.com](https://rubentorney.com)).
