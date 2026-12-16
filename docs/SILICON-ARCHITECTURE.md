# BCM2712D0 Silicon Ceiling, Cortex-A76 PMU & Rejected Dead Ends

TarkhOS v0 was engineered strictly from hardware counters and direct silicon measurements on Raspberry Pi 5 (`Broadcom BCM2712D0`, `4× ARM Cortex-A76 r4p1`, `32-bit LPDDR4X-4267 = 17.07 GB/s` theoretical pin ceiling).

---

## 1. Breaking the `14.1 GB/s` Pi 5 RAM Wall (`16.49 GB/s` Measured)

Measured with [`bench/pi5_bw.c`](../bench/pi5_bw.c) (`256 MiB` sequential read streaming benchmark):

| Configuration | `READ 1T` | `READ 2T` | `READ 3T` | `READ 4T` | % of `17.07 GB/s` Pin Max |
|---|---:|---:|---:|---:|---:|
| Stock RPi OS (`2.40 GHz`, `core=910M`, EEPROM `2025-05`) | `13.80 GB/s` | `12.97 GB/s` | `12.35 GB/s` | `12.11 GB/s` | `80.8%` |
| + Official EEPROM `2026-05` (`SDRAM fw 4.72`, `2.40 GHz`) | `14.08 GB/s` (`+2.0%`) | `13.62 GB/s` (`+5.0%`) | `13.19 GB/s` (**`+6.8%`**) | `12.65 GB/s` (`+4.5%`) | `82.5%` |
| **`TarkhOS` + `gpu_freq=1000` (`core=1000M`) + `3.00 GHz`** | **`16.49 GB/s` (`+19.5%`)** | **`14.95 GB/s` (`+15.3%`)** | **`13.78 GB/s` (`+11.6%`)** | **`14.35 GB/s` (`+18.5%`)** | **`96.6%`!!** |

**Why `gpu_freq=1000` matters**: On BCM2712, the internal AXI/memory fabric runs off `core_freq` (`128-bit × 910 MHz = 14.56 GB/s` hard ceiling!). Raising `core_freq` from `910 → 1000 MHz` via `gpu_freq=1000` raises the internal fabric ceiling to `16.0+ GB/s`, unlocking `96.6%` of the LPDDR4X-4267 pin bandwidth.

---

## 2. Cortex-A76 Hardware PMU Profiling (`bench/a76_pmu.c`)

Direct `perf_event_open` hardware PMU telemetry during real `quanta_core` inference:

| Workload | `IPC` | Frontend Stall % | Backend Stall % | Active Compute % | `DTLB Walk / 1K inst` |
|---|---:|---:|---:|---:|---:|
| `MiniCPM5-15B-S` (`B=1` pure decode) | `1.440` | `1.7%` | `51.4%` | `46.9%` | `0.063` |
| **`MiniCPM5-15B-S` (`EAGLE-3` speculative)** | **`2.003`** | **`2.1%`** | **`38.5%`** | **`61.5%`** | **`0.037`** |

**Insight**: Speculative verification batches `5–8` tokens per weight load, shifting Raspberry Pi 5 from memory-bound (`51.4%` backend stall) to **`61.5%` active CPU compute (`IPC = 2.003`)** — which is why `3.00 GHz` + tickless `NO_HZ_FULL=1-3` delivers `+20%` to `+44%` real decode gains!

---

## 3. Verified Dead Ends & Engineering Post-Mortems (What TarkhOS Intentionally Avoids)

1. **`32 MiB` Transparent HugePages (`transparent_hugepage=always`) → `-19.6%` Bandwidth Collapse**:
   - **Cause #1 (`numa=fake=8`)**: Pi 5 stripes `16 KiB` pages across 8 fake-NUMA LPDDR4X banks; a contiguous `32 MiB` page forces `2,048` pages into a single memory bank.
   - **Cause #2 (Cortex-A76 TRM `100798_0401`)**: L1 dTLB has `48` entries supporting **`4K, 16K, 64K, 2MB, 512MB` ONLY** — `32 MiB` misses L1 dTLB entirely!
   - **Rule**: TarkhOS enforces `transparent_hugepage=madvise` with all mTHP orders `[never]`.
2. **`mTHP = 2048kB` (`2 MiB contpte`) → `-2.8%` Inference Regression**:
   - `MiniCPM5-S spec_code` dropped `16.33 → 15.88 t/s` because `DTLB walk` is already negligible (`0.037/1Ki`) on `16 KiB` pages while `2 MiB` coarsens KV/scratch bank interleaving.
3. **`SCHED_FIFO` Real-Time Priority → `-3.7%` to `-5.3%` Regression**:
   - Starves kernel housekeeping during 4-thread prefill barriers. Keep `SCHED_OTHER` + `NO_HZ_FULL=1-3` (`CPU 0` reserved for OS/IRQs/Smart OC).
4. **VideoCore VII V3D Vulkan Compute**:
   - Hardware-capped (`16 KiB` shared mem, `256` max invocations, `4 GB` VA cap) → `0.15–0.40 tok/s` vs `19–34.6 tok/s` on NEON Cortex-A76.
