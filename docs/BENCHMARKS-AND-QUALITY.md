# Complete Speed, Thermal, RAM & Model Quality Benchmarks (`TarkhOS v0.2` + `Tarkh v2.4.3`)

> **Reproducibility**: All TarkhOS v0.2 benchmarks run the identical production `quanta_core v2.4.3` binary (`--temp 0`, greedy deterministic, native `K4V4 + Adaptive BinKV-Q4 + MFlashKV-Edge v3.2 Elastic`), `QUANTA_PRELOAD=1`, `QUANTA_PROMPT_LOOKUP=1`, `QUANTA_SBC_ADAPT_THREADS=1`, pinned to tickless `CPU 1, 2, 3`, with `PowerGovernor` Mode 8 (`tarkhos-thermd` detection) and **`throttled=0x0`** verified across all 12 6-tier runs.

---

## 0. `TarkhOS v0.2` (`Tarkh v2.4.3`) Verified Live Results (`0.5K -> 256K` + Multi-Model)

### A. `Qwen4-35B-A3B` Tier M (`7.96 GiB`) 6-Tier Context Sweep (`K4V4 + AdapBinKV + MFlashKV v3.2`)

| Context Tier (KV RAM) | `Code-Edit` (`pp \| tg` · pk) | `JSON API` (`pp \| tg` · pk) | `T_pk` (`CE / JSON`) | `ARM avg` (`CE / JSON`) | `RSS_pk` / `FreeMin` / `Swap` | `JSON` Gain vs v0.1 / Stock |
|---|---:|---:|---:|---:|---:|---:|
| **`0.5K`** (`50.6 MiB`, `-22.2%`) | **`40.76 \| 31.92`** (`34.36`) | **`36.06 \| 13.30`** (`22.76`) | `75.2 / 79.6 C` | `2935 / 2623 MHz` | `8.42G / 12.42G / 0M` | `-0.2%` / `+12.0%` |
| **`16K`** (`83.1 MiB`, `-19.3%`) | **`37.63 \| 27.69`** (`31.68`) | **`34.58 \| 12.96`** (`22.03`) | `77.4 / 77.9 C` | `2880 / 2568 MHz` | `8.47G / 12.33G / 0M` | `-2.0%` / `+22.0%` |
| **`32K`** (`105.6 MiB`, `-16.2%`) | **`37.68 \| 27.10`** (`30.97`) | **`34.07 \| 13.13`** (`20.62`) | `78.5 / 78.5 C` | `2800 / 2583 MHz` | `8.49G / 12.25G / 0M` | **`+11.5%`** / `+13.6%` |
| **`64K`** (`150.6 MiB`, `-11.9%`) | **`35.25 \| 24.66`** (`28.16`) | **`32.53 \| 11.78`** (`22.10`) | `78.5 / 78.5 C` | `2700 / 2564 MHz` | `8.53G / 12.23G / 0M` | `-16.4%` / `+8.7%` |
| **`128K`** (`150.6 MiB`, `-11.9%`) | **`32.95 \| 22.61`** (`26.13`) | **`31.72 \| 11.40`** (`19.76`) | `77.4 / 78.5 C` | `2527 / 2455 MHz` | `8.53G / 12.23G / 0M` | `-3.6%` / `+38.7%` |
| **`256K`** (`241.0 MiB`, `-7.7%`) | **`30.28 \| 19.46`** (`23.04`) | **`29.24 \| 10.53`** (`17.47`) | `78.5 / 78.5 C` | `2627 / 2545 MHz` | `8.62G / 12.14G / 0M` | **`+32.3%` vs v0.1 / `+57.6%` vs Stock!** |

### B. Final `v2.4.3` RAM-Aware Zero-Write SSD Pool Sweep (`Stock RPi OS 2.40 GHz` vs `TarkhOS v0.2 Smart OC v2`)

Measured back-to-back on the exact final `quanta_core v2.4.3` binary across all 3 flagship MoE champions (`temp=0.0`, `0 MiB` swap, `100%` MFlashKV cache hit, `pread=0.00 MiB`):

| Model & Tier (`temp=0.0`) | Stock RPi OS `2.40G` (`pp \| tg` · pk) | **`TarkhOS v0.2` (`pp \| tg` · pk)** | SSD `pwrite` (`v2.4.3` vs `v2.4.1`) | Recall & Parity |
|---|---:|---:|---:|---|
| **`Qwen4-35B` `0.5K`** (`50.6 MiB` KV, `-28.3%`) | **`32.32 \| 26.86`** (`pk 28.96`, `+6.8%` vs `v2.4.1`) | **`38.72 \| 28.58`** (cold **`40.76 \| 31.92`**) | **`0.0 MiB`** | `SHA=bcf44de027c6d373` exact |
| **`Qwen4-35B` `4.6K` 3-Needle** (`K4V4+Adap`) | `31.30 \| 12.85` (`pk 20.75`) | **`34.12 \| 12.93`** (`pk 19.99`) | **`0.0 MiB`** | **`3/3` needles**, `SHA=16a56acb2811cbc0` exact |
| **`Qwen4-35B` `16K` / `32K`** (`hot 511.3M`) | **`32.47 \| 24.91`** / **`28.02 \| 24.38`** | **`34.91 \| 25.57`** / **`33.76 \| 24.90`** | **`0.0 MiB`** (`evicts=0`, `dir=none`) | SHA exact (Stock == TarkhOS) |
| **`Qwen4-35B` `64K`** CE / JSON (`hot 511.3M`) | `31.69 \| 23.05` / `8.59` JSON | **`30.56 \| 23.30`** / **`11.81` JSON (`+37.5%`)** | **`0.0 MiB`** vs **`560.8 MiB` (`v2.4.1`)** | **`-100%` SSD wear** · SHA exact CE |
| **`Qwen4-35B` `128K` / `256K`** CE (`hot 511.8M`) | `29.21 \| 21.30` / `24.46 \| 18.07` (`8.03` JSON) | **`32.85 \| 22.01`** / **`29.82 \| 18.86`** (**`10.49` JSON**) | **`431.8M`** (`-51%`) / **`1369.3M`** (`-25%`) | **`+30.6%` 256K JSON vs Stock** · SHA exact CE |
| **`MiniCPM5-15B-S` `0.5K`** (`K4V4+Adap` / `CoPrune-12`) | `52.78 \| 27.29` / **`53.59 \| 30.83`** | **`58.87 \| 28.72`** / **`58.15 \| 31.74`** (`pk 33.78`) | **`0.0 MiB`** (`71.8 MiB` KV, `-28.1%`) | `SHA=3255ed94dfdd9c94` exact |
| **`MiniCPM5-15B-S` `4.6K` 3-Needle** (`K4V4+Adap`) | `42.77 \| 9.47` (`pk 18.64`) | **`46.28 \| 9.47`** (`pk 18.19`) | **`0.0 MiB`** | **`3/3` needles**, `SHA=c99f142ca2e0674f` exact |
| **`MiniCPM5-15B-S` `16K` / `32K`** (`hot 506.4M`) | `41.57 \| 12.56` / `35.69 \| 11.96` | **`44.14 \| 13.18`** / **`39.75 \| 12.54`** (`pk 19.59`) | **`0.0 MiB`** (`evicts=0` through `32K`!) | SHA exact (Stock == TarkhOS) |
| **`MiniCPM5-15B-S` `64K`** (`hot 506.4M`) | `35.42 \| 10.10` (`pk 14.54`) | **`36.94 \| 10.55`** (`pk 15.61`) | **`379.1 MiB`** (`-51%` vs fixed-512) | SHA exact (Stock == TarkhOS) |
| **`Inkling-2-Mini-S` `0.5K`** (Exact 3-pass) | `23.73 \| 9.17` (`pk 15.21`) | **`26.20 \| 11.81`** (`pk 16.02`, **`+28.8% tg`**) | **`0.0 MiB`** (`112.0 MiB` KV) | `SHA=6e8e660dc51c6c9f` exact |
| **`Inkling-2-Mini-S` `4.6K` 3-Needle** (Exact 3-pass) | `18.61 \| 4.99` (`pk 12.93`) | `18.54 \| 4.91` (`pk 12.46`) | **`0.0 MiB`** (`239.5 MiB` KV) | **`3/3` needles** (lossless 3-pass default) |
| **`Inkling-2-Mini-S` `16K` / `32K`** (`hot 504.4M`) | `19.37 \| 9.49` / `18.64 \| 8.67` | **`19.96 \| 9.60`** / **`19.96 \| 9.23`** (`pk 12.84`) | **`16K: 0.0 MiB`** / **`32K: 66.1 MiB` (`-85.8%`)** | `hit=100.0%`, `pread=0.00 MiB`, `sleep=0.0ms` |

---

## 1. Historical `TarkhOS v0.1` (`Tarkh v2.2`) 4-Way `0.5K -> 256K` Baseline (`Qwen4-35B-A3B`)

Measured on Raspberry Pi 5 (`BCM2712D0`, `16 GiB`, Active Cooler) using [`bench/bench_qwen4_6tier.py`](../bench/bench_qwen4_6tier.py) and `DFlash-2 5L B=8 v2.5 + SAM` + `MFlashKV-Edge v2`:

### A. `Code-Edit` (`483 → 96 tok`)

| Context (KV RAM) | Stock OS `2.40G` (`tg` \| `pp`) | Fixed `3.00G` (`tg`/pk \| `T_pk`) | Adaptive v1 (`tg` \| `T_pk`) | **`Smart OC v2`** (`tg`/pk \| `pp` \| `T_pk` \| `ARM avg`) | RAM `RSS_pk` / `FreeMin` / `Swap` | Gain `Smart OC` vs Stock |
|---|---:|---:|---:|---:|---:|---:|
| **`0.5K`** (`65 MiB`) | `23.03` \| `28.96` | `18.34`/21.60 \| `72.5°C` | `27.33` \| `76.3°C` | **`32.32`/34.60** \| `41.94` \| **`75.2°C`** \| `2933M` | `8.44G` / `12.27G` / `0M` | **`+40.3% tg` \| `+44.8% pp`** |
| **`16K`** (`103 MiB`) | `24.44` \| `30.51` | `30.21`/34.38 \| `75.7°C` | `24.33` \| `75.7°C` | **`28.97`/32.85** \| `39.71` \| **`77.9°C`** \| `2896M` | `8.49G` / `12.27G` / `0M` | **`+18.5% tg` \| `+30.2% pp`** |
| **`32K`** (`126 MiB`) | `22.35` \| `27.12` | `29.04`/32.92 \| `79.0°C` | `23.91` \| `75.7°C` | **`26.96`/30.87** \| `37.47` \| **`78.5°C`** \| `2765M` | `8.51G` / `12.29G` / `0M` | **`+20.6% tg` \| `+38.2% pp`** |
| **`64K`** (`171 MiB`) | `22.57` \| `29.59` | `27.58`/31.01 \| `80.7°C` ⚠️ | `24.08` \| `76.8°C` | **`24.93`/28.47** \| `35.28` \| **`79.0°C`** \| `2702M` | `8.56G` / `12.21G` / `0M` | **`+10.5% tg` \| `+19.2% pp`** |
| **`128K`** (`171 MiB`) | `20.44` \| `28.01` | `25.40`/29.16 \| `81.8°C` ⚠️ | `20.74` \| `76.3°C` | **`22.74`/25.86** \| `33.80` \| **`78.5°C`** \| `2597M` | `8.56G` / `12.21G` / `0M` | **`+11.3% tg` \| `+20.7% pp`** |
| **`256K`** (`261 MiB`) | `17.62` \| `25.93` | `21.63`/25.04 \| `82.9°C` ⚠️ | `18.63` \| `75.7°C` | **`19.46`/22.96** \| `30.16` \| **`77.9°C`** \| `2486M` | `8.64G` / `12.10G` / `0M` | **`+10.4% tg` \| `+16.3% pp`** |

### B. `JSON API` (`534 → 96 tok`, Sustained Neural Stress)

| Context (KV RAM) | Stock OS `2.40G` (`tg` \| `pp`) | Fixed `3.00G` (`tg` \| `T_pk` \| `minM`) | Adaptive v1 (`tg` \| `T_pk`) | **`Smart OC v2`** (`tg`/pk \| `pp` \| `T_pk` \| `ARM avg`) | Gain `Smart OC` vs Stock *(vs Fixed)* |
|---|---:|---:|---:|---:|---:|
| **`0.5K`** (`65 MiB`) | `11.87` \| `33.42` | `15.00` \| `83.4°C` ⚠️ \| `2856M` | `12.79` \| `76.8°C` | **`13.33`/22.13** \| `37.87` \| **`78.5°C`** \| `2580M` | **`+12.3%`** *(`-4.9°C`)* |
| **`16K`** (`103 MiB`) | `10.62` \| `27.32` | `13.00` \| `84.5°C` ⚠️ \| `2801M` | `11.36` \| `76.3°C` | **`13.22`/21.98** \| `35.07` \| **`78.5°C`** \| `2527M` | **`+24.5%`** *(**`+1.7%` vs Fixed**, `-6.0°C`)* |
| **`32K`** (`126 MiB`) | `11.56` \| `29.67` | `13.15` \| `85.1°C` ❌ **`1500M`** | `12.76` \| `76.3°C` | **`11.78`/23.05** \| `33.10` \| **`78.5°C`** \| `2585M` | **`+1.9%`** *(`-6.6°C`, 0 cliff!)* |
| **`64K`** (`171 MiB`) | `10.84` \| `28.06` | `12.85` \| `84.5°C` ⚠️ \| `2746M` | `11.65` \| `75.7°C` | **`14.09`/21.27** \| `33.64` \| **`78.5°C`** \| `2538M` | **`+30.0%`** *(**`+9.6%` vs Fixed**, `-6.0°C`)* |
| **`128K`** (`171 MiB`) | `8.22` \| `25.42` | `10.88` \| `85.1°C` ❌ **`1500M`** | `9.47` \| `75.7°C` | **`11.83`/18.97** \| `31.98` \| **`78.5°C`** \| `2501M` | **`+43.9%`** *(**`+8.7%` vs Fixed**, `-6.6°C`)* |
| **`256K`** (`261 MiB`) | `6.68` \| `24.98` | `10.01` \| `84.5°C` ⚠️ \| `2801M` | `8.59` \| `76.3°C` | **`7.96`/16.12** \| `28.81` \| **`78.5°C`** \| `2460M` | **`+19.2%`** *(`-6.0°C`, 0 cliff!)* |

---

## 2. Isolated OS-Only vs Full TarkhOS Ablation (`Qwen4-35B` & `MiniCPM5-15B`)

All 7 canonical workloads verified **100% SHA-256 bit-exact** between Stock OS and TarkhOS (`temp=0.0`):

| Benchmark (`100%` SHA-256 Identical) | Stock RPi OS (`2.40G`) | **`TarkhOS` Pure OS (`2.40G`, 0 OC)** | `TarkhOS TURBO 2.80G` | **`TarkhOS EXTREME 3.00G + core=1000`** | Total Gain vs Stock |
|---|---:|---:|---:|---:|---:|
| **`MiniCPM5-15B-S` `B=1`** (`pp` / `tg`) | `23.54` / `10.89 t/s` | `58.05` / `12.24 t/s` | `64.53` / `12.22 t/s` | **`67.59` / `13.29 t/s`** | **`+187% pp` \| `+22.0% tg`** |
| **`MiniCPM5-15B-S` `spec_code`** | `54.12` / `14.83 t/s` | `57.34` / `16.63 t/s` | `64.20` / `17.32 t/s` | **`68.92` / `17.75 t/s`** | **`+27.3% pp` \| `+19.7% tg`** |
| **`MiniCPM5-15B-S` `spec_json`** | `54.27` / `15.55 t/s` | `58.87` / `17.30 t/s` | `65.17` / `18.40 t/s` | **`67.76` / `18.83 t/s`** | **`+24.9% pp` \| `+21.1% tg`** |
| **`MiniCPM5-15B-S` `spec_edit`** | `55.27` / `13.77 t/s` | `58.02` / `15.50 t/s` | `64.61` / `16.37 t/s` | **`67.88` / `16.90 t/s`** | **`+22.8% pp` \| `+22.7% tg`** |
| **`Qwen4-35B` `B=1`** (`pp` / `tg`) | `21.73` / `6.65 t/s` | `38.99` / `7.24 t/s` | `40.10` / `9.10 t/s` | **`42.33` / `9.20 t/s`** | **`+94.8% pp` \| `+38.3% tg`** |
| **`Qwen4-35B` `spec_code`** | `29.78` / `14.93 t/s` | `38.33` / `17.61 t/s` | `42.71` / `18.85 t/s` | **`45.41` / `19.76 t/s`** (`pk 26.7`) | **`+52.5% pp` \| `+32.4% tg`** |
| **`Qwen4-35B` `spec_edit`** | `27.73` / `14.05 t/s` | `39.27` / `16.22 t/s` | `43.37` / `17.40 t/s` | **`42.47` / `17.07 t/s`** (`pk 31.13`) | **`+53.2% pp` \| `+36.1% peak`** |

---

## 3. Model Quality Benchmarks (`Tarkh v2.1 / v2.2` Quants Running on TarkhOS)

Because TarkhOS guarantees **`100%` SHA-256 bit-exact output parity** with `quanta_core` on every platform, every model retains its exact audited benchmark accuracy from [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh):

| Model Family & Tier (`0%` Pruned, Exact Full Vocab) | Active Size | Target Pi 5 | 4-Bench Avg | % of BF16 | GSM8K (`200`) | HumanEval (`164`) | Teacher-Forced `WT2 PPL` | **16-Task Tool-Call** |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| *Reference: `Qwen4-35B-A3B` BF16 / Q8_0* | *55.87 GiB* | *Server* | *74.18%* | *100.0%* | *91.00%* | *84.76%* | *7.175* | *-* |
| **`Qwen4-35B-Tarkh-v2.1-M`** *(Pi 5 Recommended)* | **`7.96 GiB`** | **Pi 5 16 GB** | `70.31%` | **`94.8%`** | `72.50%` | **`61.59%`** | **`7.435`** | **`16/16 (100.0%)`** |
| **`Qwen4-35B-Tarkh-v2.1-L`** *(Max Precision Pi 5)* | **`11.33 GiB`** | **Pi 5 16 GB** | **`72.67%`** | **`98.0%`** | **`83.00%`** | **`72.56%`** | `7.833` | **`16/16 (100.0%)`** |
| **`Qwen4-35B-Tarkh-v2.1-XL`** *(Desktop/24G+)* | `14.84 GiB` | 24–32 GB | **`73.60%`** | **`99.2%`** | **`85.50%`** | **`81.71%`** | `7.486` | **`16/16 (100.0%)`** |
| **`MiniCPM5-15B-Tarkh-v2.1-S`** *(Pi 5 8 GB)* | **`3.66 GiB`** | **Pi 5 8–16 GB** | `62.69%` | `91.1%` | - | - | `11.335` | `12/16` *(v2.0)* |
| **`MiniCPM5-15B-Tarkh-v2.1-L`** *(beats `IQ2_M` +0.7 pp)* | **`5.65 GiB`** | **Pi 5 8–16 GB** | **`66.60%`** | **`96.8%`** | - | - | **`10.263`** | - |
| **`Inkling-2-Tarkh-v2.1-S`** *(Pi 5 8–16 GB)* | **`5.79 GiB`** | **Pi 5 8–16 GB** | **`69.72%`** | `93.0%` | - | - | `8.105` | `14/16` *(v2.0)* |
| **`Inkling-2-Tarkh-v2.1-L`** *(beats `UD-IQ2_XXS` +1.0 pp)* | **`9.36 GiB`** | **Pi 5 16 GB** | **`74.02%`** | **`98.8%`** | - | - | **`7.405`** | - |
