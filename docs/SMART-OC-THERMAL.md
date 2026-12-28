# Zero-Reboot `Smart OC v2`, RAM, CPU & Thermal Monitoring

<p align="center">
  <img src="../assets/tarkhos_v0_smart_oc_pmic_curve.svg" alt="BCM2712D0 PMIC Curve & Zero-Reboot Smart OC v2" width="100%" />
</p>

---

## 1. Live BCM2712D0 PMIC Characterization (`vcgencmd pmic_read_adc`)

By probing every hardware DVFS step (`1500..3000 MHz`, 16 steps in `100 MHz` increments via `/sys/devices/system/cpu/cpufreq/policy0/scaling_max_freq`), we uncovered **three critical hardware laws** of the Raspberry Pi 5 SoC:

| `scaling_max_freq` | ARM MHz | Internal `core` MHz (`arm / 3`) | `VDD_CORE_V` | Idle `VDD_CORE_A` | Idle Core Power | Role in `Smart OC v2` |
|---:|---:|---:|---:|---:|---:|---|
| **`1500 MHz`** | `1500` | `500` | **`0.751V`** | `0.53–0.57A` | **`0.40W`** | **`IDLE_COOL` (`-60%` idle power → rapid cooldown)** |
| `2000 MHz` | `2000` | `666` | `0.882V` | `0.71A` | `0.62W` | `quiet` profile floor |
| `2200 MHz` | `2200` | `733` | `0.907V` | `0.75A` | `0.68W` | Emergency brake only (`core` `-27%` vs 3.0G) |
| `2400 MHz` | `2400` | `800` | `0.937V` | `0.81A` | `0.76W` | `smart` normal cruise floor (`-30%` dynamic heat) |
| `2500 MHz` | `2500` | `833` | `0.947V` | `0.86A` | `0.81W` | Cruise step 4 |
| `2600 MHz` | `2600` | `866` | `0.962V` | `0.89A` | `0.86W` | Cruise step 3 (`-20%` dynamic heat) |
| `2700 MHz` | `2700` | `900` | `0.977V` | `0.92A` | `0.90W` | Cruise step 2 (`core ≈ stock 910 MHz`) |
| `2800 MHz` | `2800` | `933` | `0.993V` | `0.96A` | `0.96W` | Cruise step 1 (`core > stock 910 MHz`) |
| `2900 MHz` | `2900` | `966` | **`1.003V`** | `0.99A` | `1.00W` | **SKIPPED (`1.003V` identical to `3000 MHz`!)** |
| **`3000 MHz`** | `3000` | **`1000`** | **`1.003V`** | `1.01A` | `1.01W` | **`TURBO_BURST` (`16.49 GB/s` RAM!)** |

### Why Static `3.00 GHz` Fails on Long Workloads: and Why Naive Step-Down Fails Too
- **Static `3.00 GHz` (`performance`)**: Keeps `VDD_CORE_V = 1.003V` even while idle (`63.7 °C` pre-heated!) and climbs to **`85.1 °C`** under continuous `32K–256K` inference, hitting Broadcom's brutal hardware throttle cliff (**`3000 → 1500 MHz`**, cutting `core` to `500 MHz`!).
- **Naive Adaptive v1** (static ladder starting at `66.5 °C`): Dropped prematurely to `2200 MHz`, which dragged `core_freq` down to `733 MHz` (`-27%` RAM bandwidth) and sacrificed `-13%` to `-19.5%` speed unnecessarily.

---

## 2. How `tarkhos-thermd v2` (`Smart OC v2`) Works

Source: [`daemon/tarkhos_thermd.c`](../daemon/tarkhos_thermd.c). Runs as a tiny C daemon (`1.5 MiB` RSS, `CPUAffinity=0`, `0.00%` interference on tickless inference cores `CPU 1–3`) polling at **`20 Hz` (`50 ms`)**:

1. **Sensor Fusion (`50 ms`)**:
   - Reads per-core utilization of inference cores **`cpu1, cpu2, cpu3`** directly from `/proc/stat`.
   - Reads `/sys/class/thermal/thermal_zone0/temp`, computes EMA `T_ema`, 1.0 s thermal velocity `dT/dt`, and 1.2 s lookahead **`T_pred = T_ema + 1.2 · clamp(dT/dt, 0..3.0)`**.
2. **3-Phase Closed-Loop State Machine**:
   - **`IDLE_COOL`**: When `CPU 1–3` are idle (`< 14%` avg) for `1.5 s`, drops `scaling_max_freq` to **`1500 MHz @ 0.751V` (`0.40W`)**. The Active Cooler dumps heat rapidly toward `~50 °C`, pre-charging a large cold thermal reservoir for the next prompt.
   - **`TURBO_BURST`**: The instant a prompt arrives (`util_123 >= 14%` or `util_max >= 24%`), snaps within **`<= 50 ms`** straight to **`3000 MHz / core 1000 MHz`** (`16.49 GB/s`) and holds it unconditionally below `74.7 °C`.
   - **`SMART_CRUISE`**: Under continuous long-context stress, steps smoothly across the PMIC-optimal ladder **`[3000, 2800, 2700, 2600, 2500, 2400]`** (skipping `2900 MHz`), holding `T_peak <= 79.0 °C` (**strictly below Broadcom's `80.0 °C` soft-throttle limit**). Automatically steps back UP as soon as `T <= 75.8 °C` and `dT/dt <= +0.20 °C/s`.

---

## 3. Live Zero-Reboot Controls & Telemetry Monitoring

Switch profiles anytime in `< 1 ms` with **zero reboot**:

```bash
# Live mode switching (CLI or press [T] inside `tarkh` console -> [4] Silicon & Self-Bench)
tarkh-thermal smart    # Default: 3.00G burst + 1.50G@0.751V idle cool + <= 79°C PD cruise
tarkh-thermal quiet    # 24/7 silent server: 2.70G burst + 1.50G idle cool + <= 72°C cruise
tarkh-thermal max      # Max burst: 3.00G pinned (no idle drop) + 79.6°C anti-cliff guard
tarkh-thermal status   # Live JSON + PMIC V/A + ARM/core clocks + throttle register
```

### Real-Time RAM, CPU & Thermal Monitoring (`TarkhOS v0.2` + `Tarkh v2.4.3`)
- **Zero-Conflict Engine Coordination (`PowerGovernor` Mode 8)**: Starting in `Tarkh v2.4.3`, `quanta_core` automatically detects `/run/tarkhos/thermal_status.json` (plus fresh `mtime <= 10 s`) and yields active DVFS regulation to `tarkhos-thermd`, raising its own user-space backstop to `79.3 C` (`sleep=0.0ms`, `shed=0` on normal runs) so the engine never double-throttles against `Smart OC v2` while still protecting extreme multi-minute `4.6K` prefill runs from Broadcom's `80.0 C` soft-throttle threshold.
- **JSON Telemetry (`/run/tarkhos/thermal_status.json`, refreshed every `250 ms` + on every state transition)**:
  ```json
  {"mode":"smart","state":"TURBO_BURST","temp_c":58.7,"peak_temp_c":79.0,"t_pred_c":59.1,"dT_dt":0.12,"util_123":98,"cap_mhz":3000,"core_mhz":1000,"avg_active_mhz":2658,"burst_top_pct":25.0,"steps_down":84,"idle_cools":19}
  ```
- **Continuous Benchmark Monitor (`bench/bench_qwen4_6tier.py`)**: Samples `VmRSS`, `VmHWM`, `MemAvailable`, `SwapUsed`, `temp_c`, `arm_mhz`, `fan_state`, and `majflt` every `350 ms` across all 6 context tiers (`0.5K -> 256K`), proving flat RAM (`8.36 -> 8.62 GiB`, `>= 12.14 GiB` free, `0.0 MiB` swap), **`-7.7%` to `-22.2%` lower KV RAM** (`50.6 -> 241.0 MiB` via native `K4V4 + Adaptive BinKV-Q4`), and **`throttled=0x0`** on 12/12 runs.
