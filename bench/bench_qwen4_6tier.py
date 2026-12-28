#!/usr/bin/env python3
"""
TarkhOS EXTREME (3.00 GHz + core=1000 MHz + EEPROM 2026-05-26 + Tickless CPU 1-3)
Exact 6-Tier (0.5K -> 256K) Qwen4-35B-A3B Context Sweep with 0.5s Continuous Thermal & RAM Monitoring.
Matches exact prompts (CODE_EDIT 483 tok & JSON_API 534 tok), exact model.tarkh (7.96 GiB),
exact 6 context tiers (0.5K, 16K, 32K, 64K, 128K, 256K), exact -n 96 --temp 0.
"""
import hashlib
import json
import os
import pathlib
import re
import subprocess
import threading
import time

CODE_EDIT_PROMPT = """Refactor this Python edge telemetry module (`edge_monitor.py`) to add:
1. `ThermalGuard` dataclass with `warn_c: float = 72.0` and `abort_c: float = 80.0` thresholds
2. `check_health(self, sample: TelemetrySample) -> str` returning `"OK"`, `"WARN"`, or `"ABORT"`
3. `export_json(self) -> str` returning deterministic indented JSON of the rolling summary
Keep all existing fields, types, and methods intact. Output ONLY the complete updated Python module.

```python
from __future__ import annotations
from collections import deque
from dataclasses import dataclass, asdict
import json
from typing import Deque, Dict, List, Optional


@dataclass(frozen=True)
class TelemetrySample:
    context_tokens: int
    prefill_tps: float
    decode_tps: float
    kv_ram_mib: float
    soc_temp_c: float
    throttled: bool = False


class RollingTelemetryTracker:
    def __init__(self, window_size: int = 32) -> None:
        self.window_size = window_size
        self._samples: Deque[TelemetrySample] = deque(maxlen=window_size)

    def record(self, sample: TelemetrySample) -> None:
        self._samples.append(sample)

    def summary(self) -> Dict[str, float]:
        if not self._samples:
            return {"count": 0.0, "avg_decode_tps": 0.0, "avg_prefill_tps": 0.0, "peak_temp_c": 0.0}
        n = float(len(self._samples))
        return {
            "count": n,
            "avg_decode_tps": round(sum(s.decode_tps for s in self._samples) / n, 2),
            "avg_prefill_tps": round(sum(s.prefill_tps for s in self._samples) / n, 2),
            "peak_temp_c": round(max(s.soc_temp_c for s in self._samples), 1),
        }
```
"""

JSON_API_PROMPT = (
    "You are a senior systems engineer. Given this JSON API schema for an edge inference telemetry "
    "service, output a strict valid JSON object containing `endpoints`, `metrics`, `alerts`, and "
    "`python_client_snippet` with concise production code and exact field types. Schema fields: "
    "device_id, soc_name, ram_total_mib, ram_avail_mib, kv_ram_mib, kv_spill_mib, mflash_hit_pct, "
    "prefill_tps, decode_tps, spec_accept_pct, spec_mean_len, battery_temp_c, xo_therm_c, "
    "cpu7_max_khz, cpu2_max_khz, model_id, model_format, quant_bpw, ctx_tokens, ctx_max. "
    "Constraints: zero prose outside JSON, deterministic keys, include a 20-line typed Python "
    "dataclass and rolling P95 latency helper inside `python_client_snippet`. "
    "Context telemetry log excerpt: "
    + " ".join(
        f"sample_{i:02d}={{ctx:{(i+1)*1024},pp:{68.5 - i*0.2:.1f},tg:{22.4 - i*0.1:.1f},kv_mib:{80+i*2},hit:100.0}}"
        for i in range(8)
    )
    + " Now emit the complete JSON response:\n```json\n{\n"
)

HOME = str(pathlib.Path.home())
BIN = f"{HOME}/.local/bin/quanta_core"
MODEL = f"{HOME}/models/tarkh_v21_qwen4_m_neon/model.tarkh"
PLE = f"{HOME}/models/tarkh/qwen4_ple.tarkh"
PACK = f"{HOME}/models/drafters_v2/qwen4-35b-mneon-df2_5l_24k-b8-sel256-v25-q4.pack"

TIERS = [
    ("0.5K",   8192,      0, False),
    ("16K",  131072,  15872, True),
    ("32K",  131072,  32256, True),
    ("64K",  131072,  65024, True),
    ("128K", 131072, 128000, True),
    ("256K", 262144, 256000, True),
]

PROMPTS = {
    "codeedit": ("/tmp/pi5_tarkhos_codeedit_prompt.txt", CODE_EDIT_PROMPT),
    "json_api": ("/tmp/pi5_tarkhos_json_prompt.txt", JSON_API_PROMPT),
}


def sh(cmd: list[str]) -> str:
    try:
        return subprocess.check_output(cmd, stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return ""


def temp_c() -> float:
    m = re.search(r"([0-9.]+)", sh(["vcgencmd", "measure_temp"]))
    return float(m.group(1)) if m else 0.0


def clock_mhz(blk: str = "arm") -> int:
    m = re.search(r"=(\d+)", sh(["vcgencmd", "measure_clock", blk]))
    return int(round(int(m.group(1)) / 1e6)) if m else 0


def fan_state() -> int:
    try:
        return int(pathlib.Path("/sys/class/thermal/cooling_device0/cur_state").read_text().strip())
    except Exception:
        return -1


def mem_snapshot() -> tuple[float, float, float]:
    # Returns (mem_total_gib, mem_avail_gib, swap_used_mib)
    d = {}
    for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
        k, v = line.split(":", 1)
        d[k.strip()] = int(v.strip().split()[0])
    tot = d.get("MemTotal", 0) / (1024 * 1024)
    avail = d.get("MemAvailable", 0) / (1024 * 1024)
    swap_used = (d.get("SwapTotal", 0) - d.get("SwapFree", 0)) / 1024.0
    return tot, avail, swap_used


def proc_rss_gib(pid: int) -> tuple[float, float]:
    # Returns (VmRSS GiB, VmHWM GiB)
    try:
        txt = pathlib.Path(f"/proc/{pid}/status").read_text()
        rss_m = re.search(r"VmRSS:\s+(\d+)\s+kB", txt)
        hwm_m = re.search(r"VmHWM:\s+(\d+)\s+kB", txt)
        rss = int(rss_m.group(1)) / (1024 * 1024) if rss_m else 0.0
        hwm = int(hwm_m.group(1)) / (1024 * 1024) if hwm_m else rss
        return rss, hwm
    except Exception:
        return 0.0, 0.0


def run_monitored(cmd: list[str], env: dict) -> tuple[int, str, float, dict]:
    t_start = temp_c()
    mem_tot, avail_start, swap_start = mem_snapshot()
    samples_temp = [t_start]
    samples_arm = [clock_mhz("arm")]
    samples_fan = [fan_state()]
    min_avail = avail_start
    max_swap = swap_start
    peak_rss = 0.0
    peak_hwm = 0.0
    stop_ev = threading.Event()

    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def sampler():
        nonlocal min_avail, max_swap, peak_rss, peak_hwm
        while not stop_ev.is_set():
            tc = temp_c()
            if tc > 0:
                samples_temp.append(tc)
            am = clock_mhz("arm")
            if am > 0:
                samples_arm.append(am)
            fs = fan_state()
            if fs >= 0:
                samples_fan.append(fs)
            _, av, sw = mem_snapshot()
            if av < min_avail:
                min_avail = av
            if sw > max_swap:
                max_swap = sw
            # Check both proc and child quanta_core if launched via taskset
            rss, hwm = proc_rss_gib(proc.pid)
            if rss > peak_rss:
                peak_rss = rss
            if hwm > peak_hwm:
                peak_hwm = hwm
            stop_ev.wait(0.35)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    out, _ = proc.communicate()
    stop_ev.set()
    th.join(timeout=1.5)
    dt = time.monotonic() - t0
    t_end = temp_c()
    samples_temp.append(t_end)
    throt = sh(["vcgencmd", "get_throttled"]).replace("throttled=", "")

    mon = {
        "temp_start_c": round(t_start, 1),
        "temp_peak_c": round(max(samples_temp), 1),
        "temp_avg_c": round(sum(samples_temp) / len(samples_temp), 1),
        "temp_end_c": round(t_end, 1),
        "arm_mhz_min": min(samples_arm),
        "arm_mhz_avg": int(round(sum(samples_arm) / len(samples_arm))),
        "core_mhz": clock_mhz("core"),
        "fan_max": max(samples_fan),
        "throttled": throt,
        "proc_rss_peak_gib": round(max(peak_rss, peak_hwm), 2),
        "sys_mem_total_gib": round(mem_tot, 2),
        "sys_mem_avail_min_gib": round(min_avail, 2),
        "sys_mem_used_peak_gib": round(mem_tot - min_avail, 2),
        "swap_used_max_mib": round(max_swap, 1),
        "n_samples": len(samples_temp),
    }
    return proc.returncode, out, dt, mon


def main() -> None:
    pathlib.Path(f"{HOME}/mflash_tmp").mkdir(parents=True, exist_ok=True)
    for _, (pf, txt) in PROMPTS.items():
        pathlib.Path(pf).write_text(txt)

    env = {
        "PATH": "/usr/local/bin:/usr/bin:/bin",
        "TMPDIR": f"{HOME}/mflash_tmp",
        "QUANTA_PROMPT_LOOKUP": "1",
        "QUANTA_PRELOAD": "1",
        "QUANTA_PRELOAD_SYNC": "1",
        "QUANTA_SBC_ADAPT_THREADS": "1",
    }

    print(f"=== SYSTEM PRE-CHECK ===", flush=True)
    print(f"Kernel: {sh(['uname', '-r'])} | EEPROM: {sh(['vcgencmd', 'version']).splitlines()[0]}", flush=True)
    print(f"ARM: {clock_mhz('arm')} MHz | CORE: {clock_mhz('core')} MHz | Temp: {temp_c():.1f}C | Throt: {sh(['vcgencmd', 'get_throttled'])}", flush=True)
    tot, avail, sw = mem_snapshot()
    print(f"RAM: {avail:.2f}/{tot:.2f} GiB avail | Swap: {sw:.1f} MiB", flush=True)

    # Full page-cache warmup for Qwen4-35B (majflt=0)
    print("Warming Qwen4-35B into page cache...", flush=True)
    subprocess.run([
        "taskset", "-c", "1,2,3", BIN, "--model", MODEL, "--ple-file", PLE, "-t", "4", "-c", "4096", "--kv-k8v4",
        "--dflash2", PACK, "--moe-spec-budget", "0", "--temp", "0", "-n", "4",
        "--repeats", "1", "--prompt-file", PROMPTS["codeedit"][0],
    ], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3)

    out_data = {
        "captured_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kernel": sh(["uname", "-r"]),
        "eeprom": sh(["vcgencmd", "version"]).splitlines()[0],
        "arm_mhz": clock_mhz("arm"),
        "core_mhz": clock_mhz("core"),
        "binary": BIN,
        "model": MODEL,
        "pack": PACK,
        "results": {},
    }
    out_path = pathlib.Path(f"{HOME}/tarkhos-bench/qwen4_tarkhos3000_6tier_monitored.json")

    for wname in ["codeedit", "json_api"]:
        pfile = PROMPTS[wname][0]
        out_data["results"][wname] = {}
        print(f"\n=== TARKHOS EXTREME 3.00 GHz · QWEN4-35B 6-TIER [{wname}] ===", flush=True)
        for label, ctx_sz, seed_pos, use_mflash in TIERS:
            # Brief cooldown between runs if above 64 C
            for _ in range(10):
                if temp_c() <= 64.0:
                    break
                time.sleep(1.5)
            cmd = [
                "taskset", "-c", "1,2,3",
                BIN, "--model", MODEL, "--ple-file", PLE,
                "-t", "4", "-c", str(ctx_sz), "--kv-k4v4", "--kv-binkv-adaptive",
                "--dflash2", PACK, "--moe-spec-budget", "0",
                "--lookup-max-t", "32", "--temp", "0", "-n", "96",
                "--repeats", "1", "--prompt-file", pfile,
            ]
            if use_mflash:
                cmd += ["--kv-mflash"]
            if seed_pos > 0:
                cmd += ["--bench-kv-pos", str(seed_pos)]

            rc, stdout, dt, mon = run_monitored(cmd, env)
            run_lines = [ln for ln in stdout.splitlines() if "pp=" in ln and "tg=" in ln]
            last = run_lines[-1] if run_lines else ""
            pp_m = re.search(r"pp=([0-9.]+)\s*tok/s", last)
            tg_m = re.search(r"tg=([0-9.]+)\s*tok/s", last)
            pk_m = re.search(r"peak=([0-9.]+)", last)
            kv_m = re.search(r"kv=([0-9.]+)\s*MiB", last)
            ver_m = re.search(r"ver=([0-9.]+)ms/rd", last)
            acc_m = re.search(r"acc=([0-9]+/[0-9]+)\s*\(([0-9.]+)%\)", last)
            ml_m = re.search(r"mean_len=([0-9.]+)", last)
            maj_m = re.findall(r"majflt=(\d+)", last)
            maj_total = sum(int(x) for x in maj_m) if maj_m else 0

            entry = {
                "ctx_size": ctx_sz, "seed_pos": seed_pos, "rc": rc,
                "elapsed_s": round(dt, 2),
                "pp_tps": float(pp_m.group(1)) if pp_m else None,
                "tg_tps": float(tg_m.group(1)) if tg_m else None,
                "peak_tps": float(pk_m.group(1)) if pk_m else None,
                "kv_ram_mib": float(kv_m.group(1)) if kv_m else None,
                "ver_ms_rd": float(ver_m.group(1)) if ver_m else None,
                "acc_pct": float(acc_m.group(2)) if acc_m else None,
                "mean_len": float(ml_m.group(1)) if ml_m else None,
                "majflt": maj_total,
                "monitor": mon,
                "run_line": last,
            }
            out_data["results"][wname][label] = entry
            print(
                f"  [{wname:8s} {label:4s}] pp={entry['pp_tps']:5.2f} tg={entry['tg_tps']:5.2f} (pk={entry['peak_tps']:5.2f}) "
                f"ml={entry['mean_len']} kv={entry['kv_ram_mib']}M RSS_pk={mon['proc_rss_peak_gib']:.2f}G "
                f"FreeMin={mon['sys_mem_avail_min_gib']:.2f}G T={mon['temp_start_c']}->{mon['temp_peak_c']}C "
                f"ARM={mon['arm_mhz_min']}M Fan={mon['fan_max']}/4 Throt={mon['throttled']} maj={maj_total} ({dt:.1f}s)",
                flush=True,
            )
            out_path.write_text(json.dumps(out_data, indent=2))

    print("\n=== DONE_QWEN4_TARKHOS3000_6TIER ===", flush=True)


if __name__ == "__main__":
    main()
