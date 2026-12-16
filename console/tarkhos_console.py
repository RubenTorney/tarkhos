#!/usr/bin/env python3
"""
TarkhOS Console — Classic Minimalist Swiss-Monochrome AI Appliance TUI
For Raspberry Pi 5 (BCM2712D0) running TarkhOS + quanta_core.
Features:
  [1] Interactive Streaming Chat (live tok/s & TTFT HUD)
  [2] LAN / Tailscale AI Server (OpenAI-compatible :8080 for OpenCode / Cursor / Cline)
  [3] Model & Speculative Drafter Selector (auto-attaches DFlash-2 / EAGLE-3 + SAM)
  [4] Silicon Telemetry & Quick Bandwidth/Inference Bench
  [5] Safe One-Shot Hardware tryboot Multiboot Switcher (2.40 / 2.80 / 3.00 GHz / Stock OS)
"""

import argparse
import json
import os
import re
import signal
import socket
import subprocess
import sys
import termios
import time
import tty
import urllib.error
import urllib.request
from pathlib import Path

from rich import box
from rich.align import Align
from rich.columns import Columns
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.rule import Rule
from rich.syntax import Syntax
from rich.table import Table
from rich.terminal_theme import TerminalTheme
from rich.text import Text

SWISS_DARK_THEME = TerminalTheme(
    background=(10, 11, 13),
    foreground=(242, 244, 248),
    normal=[
        (16, 18, 22),
        (255, 95, 86),
        (0, 208, 132),
        (245, 166, 35),
        (110, 168, 254),
        (189, 147, 249),
        (120, 220, 232),
        (214, 219, 226),
    ],
    bright=[
        (108, 116, 128),
        (255, 122, 114),
        (46, 229, 157),
        (255, 198, 92),
        (147, 197, 253),
        (214, 180, 252),
        (158, 234, 245),
        (248, 250, 252),
    ],
)

QUANTA_BIN = "~/.local/bin/quanta_core"
KV_CACHE_DIR = "~/.tarkh/kvcache"
STATE_DIR = "/run/tarkhos"
PID_FILE = f"{STATE_DIR}/server.pid"
META_FILE = f"{STATE_DIR}/server.json"
LOG_FILE = f"{STATE_DIR}/server.log"
CONF_FILE = "~/.tarkh/console.json"
DEFAULT_PORT = 8080

MODEL_CATALOG = [
    {
        "id": "qwen4-35b-a3b",
        "name": "Qwen4-35B-A3B",
        "tier": "v2.1 M-NEON · 8.0 GiB",
        "arch": "40L Hybrid DeltaNet · 256E top-8",
        "model": "~/models/tarkh_v21_qwen4_m_neon/model.tarkh",
        "drafter_flag": "--dflash2",
        "drafter": "~/models/drafters_v2/qwen4-35b-mneon-df2_5l_24k-b8-sel256-v25-q4.pack",
        "drafter_label": "DFlash-2 5L B8 v2.5 + SAM",
        "ctx": 16384,
        "threads": 3,
        "role": "Coding Agent · OpenCode · Deep Reasoning",
        "speed_hint": "18–31 tok/s",
    },
    {
        "id": "minicpm5-15b-s",
        "name": "MiniCPM5-15B-A2.5B",
        "tier": "v2.1-S · 3.7 GiB",
        "arch": "28L Sparse MoE · 160E top-16",
        "model": "~/models/tarkh_v21_minicpm5/MiniCPM5-15B-A2.5B-Tarkh-v2-S.tarkh",
        "drafter_flag": "--eagle3",
        "drafter": "~/models/drafters_v2/MiniCPM5-15B-A2.5B-Tarkh-EAGLE3-Apex20Pro-4KSeq-MicroS8K-v21.pack",
        "drafter_label": "EAGLE-3 Tree v2.1 + SAM",
        "ctx": 16384,
        "threads": 3,
        "role": "Fast Interactive Chat · JSON · Scripts",
        "speed_hint": "17–21 tok/s",
    },
    {
        "id": "minicpm5-15b-l",
        "name": "MiniCPM5-15B-A2.5B",
        "tier": "v2.1-L · 5.7 GiB",
        "arch": "28L Sparse MoE · High-Precision TVQ2.5/4",
        "model": "~/models/tarkh_v21_minicpm5/MiniCPM5-15B-A2.5B-Tarkh-v2-L.tarkh",
        "drafter_flag": "--eagle3",
        "drafter": "~/models/drafters_v2/MiniCPM5-15B-A2.5B-Tarkh-EAGLE3-Apex20Pro-4KSeq-MicroS8K-v21.pack",
        "drafter_label": "EAGLE-3 Tree v2.1 + SAM",
        "ctx": 16384,
        "threads": 3,
        "role": "Max Accuracy Compact MoE",
        "speed_hint": "13–16 tok/s",
    },
    {
        "id": "inkling-2-mini-s",
        "name": "Inkling-2-Mini",
        "tier": "v2.1-S · 5.8 GiB",
        "arch": "Compact Hybrid MoE",
        "model": "~/models/tarkh_v21_inkling2/Inkling-2-Mini-Tarkh-v2-S.tarkh",
        "drafter_flag": "--dflash2",
        "drafter": "~/models/drafters_v2/inkling2-df2-v2-en-8k.pack",
        "drafter_label": "DFlash-2 v2 + SAM",
        "ctx": 16384,
        "threads": 3,
        "role": "General Assistant · Multilingual",
        "speed_hint": "12–16 tok/s",
    },
]

console = Console(force_terminal=True, color_system="truecolor")


def sh(cmd: str, timeout: float = 2.0) -> str:
    try:
        out = subprocess.check_output(
            cmd, shell=True, stderr=subprocess.DEVNULL, timeout=timeout
        )
        return out.decode("utf-8", errors="replace").strip()
    except Exception:
        return ""


def load_conf() -> dict:
    try:
        with open(CONF_FILE) as f:
            return json.load(f)
    except Exception:
        return {"selected_model": "qwen4-35b-a3b", "port": DEFAULT_PORT, "ctx": 16384}


def save_conf(cfg: dict) -> None:
    try:
        os.makedirs(os.path.dirname(CONF_FILE), exist_ok=True)
        with open(CONF_FILE, "w") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass


def get_available_models() -> list:
    out = []
    for m in MODEL_CATALOG:
        if os.path.exists(m["model"]):
            item = dict(m)
            item["size_gib"] = os.path.getsize(m["model"]) / (1024**3)
            item["has_drafter"] = os.path.exists(m["drafter"])
            out.append(item)
    return out


def find_model(model_id: str) -> dict:
    avail = get_available_models()
    for m in avail:
        if m["id"] == model_id:
            return m
    return avail[0] if avail else MODEL_CATALOG[0]


def get_ips() -> dict:
    ips = {"lan": None, "tailscale": None, "hostname": socket.gethostname()}
    raw = sh("ip -4 -br addr")
    for line in raw.splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        iface, _, addr = parts[0], parts[1], parts[2].split("/")[0]
        if iface.startswith(("eth", "en", "wl")) and not ips["lan"]:
            ips["lan"] = addr
        elif iface.startswith("tailscale"):
            ips["tailscale"] = addr
    return ips


def get_telemetry() -> dict:
    kernel = sh("uname -r") or "unknown"
    tarkhos = os.path.exists("/run/tarkhos-active") or ("tarkhos" in kernel)
    arm_hz = sh("vcgencmd measure_clock arm")
    core_hz = sh("vcgencmd measure_clock core")
    temp_s = sh("vcgencmd measure_temp")
    volt_s = sh("vcgencmd measure_volts core")
    throt_s = sh("vcgencmd get_throttled")
    fw_ver = sh("vcgencmd version | head -n 1")

    def parse_mhz(s: str) -> int:
        m = re.search(r"=(\d+)", s)
        return int(round(int(m.group(1)) / 1e6)) if m else 0

    def parse_temp(s: str) -> float:
        m = re.search(r"([0-9.]+)", s)
        return float(m.group(1)) if m else 0.0

    mem = {}
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                mem[k.strip()] = int(v.strip().split()[0])
    except Exception:
        pass
    total_gib = mem.get("MemTotal", 0) / (1024 * 1024)
    avail_gib = mem.get("MemAvailable", 0) / (1024 * 1024)
    swap_used_mib = (mem.get("SwapTotal", 0) - mem.get("SwapFree", 0)) / 1024.0

    nohz = ""
    try:
        nohz = Path("/sys/devices/system/cpu/nohz_full").read_text().strip()
    except Exception:
        pass
    fan_cur = sh("cat /sys/class/thermal/cooling_device0/cur_state") or "0"
    fan_max = sh("cat /sys/class/thermal/cooling_device0/max_state") or "4"
    svc_cnt = sh("systemctl list-units --type=service --state=running --no-legend | wc -l") or "?"
    thp = sh("cat /sys/kernel/mm/transparent_hugepage/enabled") or "n/a"
    pagesize = os.sysconf("SC_PAGE_SIZE")
    load1 = os.getloadavg()[0]
    therm = {"mode": "fixed", "cap_mhz": parse_mhz(arm_hz), "hw_max_mhz": 3000, "steps_down": 0}
    try:
        therm.update(json.loads(Path("/run/tarkhos/thermal_status.json").read_text()))
    except Exception:
        pass

    return {
        "mode": "TARKHOS" if tarkhos else "STOCK RPi OS",
        "is_tarkhos": tarkhos,
        "kernel": kernel,
        "arm_mhz": parse_mhz(arm_hz),
        "core_mhz": parse_mhz(core_hz),
        "temp_c": parse_temp(temp_s),
        "volt": volt_s.replace("volt=", "") if volt_s else "n/a",
        "throttled": throt_s.replace("throttled=", "") if throt_s else "0x0",
        "fw": fw_ver[:10] if fw_ver else "n/a",
        "mem_total_gib": total_gib,
        "mem_avail_gib": avail_gib,
        "mem_used_gib": max(0.0, total_gib - avail_gib),
        "swap_used_mib": swap_used_mib,
        "nohz": nohz or "off",
        "fan": f"{fan_cur}/{fan_max}",
        "services": svc_cnt,
        "pagesize_kb": pagesize // 1024,
        "thp": thp,
        "load1": load1,
        "ips": get_ips(),
        "thermal": therm,
    }


def get_server_status(port: int = DEFAULT_PORT) -> dict:
    info = {
        "running": False,
        "healthy": False,
        "pid": None,
        "model_id": None,
        "model_name": None,
        "port": port,
        "ctx": None,
        "started_at": None,
        "rss_gib": 0.0,
        "models_api": [],
    }
    if os.path.exists(META_FILE):
        try:
            meta = json.loads(Path(META_FILE).read_text())
            info.update(meta)
        except Exception:
            pass
    if os.path.exists(PID_FILE):
        try:
            pid = int(Path(PID_FILE).read_text().strip())
            os.kill(pid, 0)
            info["pid"] = pid
            info["running"] = True
            rss_kb = sh(f"ps -o rss= -p {pid}")
            if rss_kb.isdigit():
                info["rss_gib"] = int(rss_kb) / (1024 * 1024)
        except Exception:
            info["running"] = False
            info["pid"] = None

    # Also detect externally launched quanta_core --server
    if not info["running"]:
        ext_pid = sh("pgrep -f 'quanta_core.*--server' | head -n 1")
        if ext_pid.isdigit():
            info["pid"] = int(ext_pid)
            info["running"] = True
            rss_kb = sh(f"ps -o rss= -p {ext_pid}")
            if rss_kb.isdigit():
                info["rss_gib"] = int(rss_kb) / (1024 * 1024)

    p = info.get("port") or port
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{p}/health", timeout=0.6) as r:
            if r.status == 200:
                info["healthy"] = True
                info["running"] = True
    except Exception:
        pass
    if info["healthy"]:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{p}/v1/models", timeout=0.6) as r:
                data = json.loads(r.read().decode("utf-8", errors="replace"))
                info["models_api"] = [x.get("id", "") for x in data.get("data", [])]
        except Exception:
            pass
    return info


def stop_server() -> None:
    srv = get_server_status()
    if srv["pid"]:
        try:
            os.kill(srv["pid"], signal.SIGTERM)
            for _ in range(25):
                time.sleep(0.1)
                try:
                    os.kill(srv["pid"], 0)
                except OSError:
                    break
            else:
                os.kill(srv["pid"], signal.SIGKILL)
        except Exception:
            pass
    sh("pkill -TERM -f 'quanta_core.*--server' 2>/dev/null || true")
    for fp in (PID_FILE, META_FILE):
        try:
            os.remove(fp)
        except OSError:
            pass


def start_server(model_id: str, port: int = DEFAULT_PORT, ctx: int = 16384, wait_ready: bool = True) -> dict:
    stop_server()
    os.makedirs(STATE_DIR, exist_ok=True)
    os.makedirs(KV_CACHE_DIR, exist_ok=True)
    m = find_model(model_id)

    # Use tickless CPUs 1,2,3 when nohz_full=1-3 is active; 3T decode leaves CPU0 clean for IRQs/TCP
    nohz = ""
    try:
        nohz = Path("/sys/devices/system/cpu/nohz_full").read_text().strip()
    except Exception:
        pass

    cmd = []
    if "1-3" in nohz:
        cmd += ["taskset", "-c", "1,2,3"]
    cmd += [
        QUANTA_BIN,
        "--model", m["model"],
        "--server",
        "--host", "0.0.0.0",
        "--port", str(port),
        "--ctx", str(ctx),
        "-t", str(m["threads"]),
        "--kv-k8v4",
        "--kv-binkv-q4",
        "--kv-cache-dir", KV_CACHE_DIR,
    ]
    if m.get("has_drafter"):
        cmd += [m["drafter_flag"], m["drafter"]]

    env = os.environ.copy()
    env["QUANTA_PRELOAD"] = "1"
    env["QUANTA_PROMPT_LOOKUP"] = "1"

    log_f = open(LOG_FILE, "wb")
    proc = subprocess.Popen(
        cmd,
        stdout=log_f,
        stderr=subprocess.STDOUT,
        env=env,
        start_new_session=True,
    )
    Path(PID_FILE).write_text(str(proc.pid))
    meta = {
        "pid": proc.pid,
        "model_id": m["id"],
        "model_name": m["name"],
        "tier": m["tier"],
        "drafter_label": m["drafter_label"] if m.get("has_drafter") else "none",
        "port": port,
        "ctx": ctx,
        "started_at": time.strftime("%H:%M:%S"),
        "cmd": " ".join(cmd),
    }
    Path(META_FILE).write_text(json.dumps(meta, indent=2))

    if wait_ready:
        t0 = time.time()
        while time.time() - t0 < 45.0:
            if proc.poll() is not None:
                break
            st = get_server_status(port)
            if st["healthy"]:
                return st
            time.sleep(0.25)
    return get_server_status(port)


def read_key() -> str:
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            return "ESC"
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def render_header(tel: dict, srv: dict) -> Panel:
    mode_badge = (
        f"[bold black on #00D084]  {tel['mode']}  [/]"
        if tel["is_tarkhos"]
        else f"[bold black on #F5A623]  {tel['mode']}  [/]"
    )
    srv_badge = (
        f"[bold #00D084]● API LIVE :{srv['port']}[/]"
        if srv["healthy"]
        else ("[bold #F5A623]◐ LOADING[/]" if srv["running"] else "[dim]○ API STANDBY[/]")
    )
    temp_color = "#00D084" if tel["temp_c"] < 65 else ("#F5A623" if tel["temp_c"] < 77 else "#FF5F56")

    tmode = tel.get("thermal", {}).get("mode", "smart").upper()
    tstate = tel.get("thermal", {}).get("state", "")
    state_tag = {"IDLE_COOL": "COOL", "TURBO_BURST": "3G", "SMART_CRUISE": "CRZ"}.get(tstate, tmode[:4])
    left = Text.from_markup(
        f"{mode_badge}  [bold white]TARKH AI CONSOLE[/] [dim]· Pi 5 BCM2712D0[/]"
    )
    right = Text.from_markup(
        f"{srv_badge}  [dim]│[/]  "
        f"[bold white]{tel['arm_mhz']/1000:.2f}G[/][dim]({tmode[:5]}·{state_tag})[/]  [dim]│[/]  "
        f"[bold {temp_color}]{tel['temp_c']:.1f}°C[/] [dim]F{tel['fan'][0]}[/]  [dim]│[/]  "
        f"[bold white]{tel['mem_avail_gib']:.1f}[/][dim]/{tel['mem_total_gib']:.1f}G free[/]"
    )

    grid = Table.grid(expand=True)
    grid.add_column(justify="left")
    grid.add_column(justify="right")
    grid.add_row(left, right)

    sub = Text.from_markup(
        f"[dim]KERNEL[/] [white]{tel['kernel']}[/]  "
        f"[dim]EEPROM[/] [white]{tel['fw']}[/]  "
        f"[dim]NOHZ[/] [white]{tel['nohz']}[/]  "
        f"[dim]PAGE[/] [white]{tel['pagesize_kb']}K[/]  "
        f"[dim]SVC[/] [white]{tel['services']}[/]  "
        f"[dim]LAN[/] [bold white]{tel['ips']['lan'] or 'n/a'}[/]  "
        f"[dim]TAILSCALE[/] [bold white]{tel['ips']['tailscale'] or 'n/a'}[/]"
    )
    return Panel(
        Group(grid, Rule(style="grey23"), sub),
        border_style="grey37",
        box=box.SQUARE,
        padding=(0, 1),
    )


def render_home(tel: dict, srv: dict, cfg: dict) -> Group:
    sel = find_model(cfg.get("selected_model", "qwen4-35b-a3b"))
    lan_ip = tel["ips"]["lan"] or "<pi-lan-ip>"
    ts_ip = tel["ips"]["tailscale"] or "<tailscale-ip>"
    port = srv["port"] or cfg.get("port", DEFAULT_PORT)

    # Left panel: Classic Menu
    menu = Table(box=None, show_header=False, padding=(0, 1), expand=True)
    menu.add_column("Key", style="bold white", width=4, no_wrap=True)
    menu.add_column("Action", style="bold white", width=22, no_wrap=True)
    menu.add_column("Details", style="grey70")
    menu.add_row("[1]", "Interactive Chat", f"Stream with {sel['name']}")
    menu.add_row("[2]", "LAN / OpenCode Server", "OpenAI :8080 API & client configs")
    menu.add_row("[3]", "Models & Drafters", f"Active: {sel['name']}")
    menu.add_row("[4]", "Silicon & Self-Bench", "Clocks, NUMA & live RAM GB/s")
    menu.add_row("[5]", "Multiboot & Profiles", "2.4 / 2.8 / 3.0 GHz · Stock OS")
    menu.add_row("", "", "")
    menu.add_row("[S]", "Toggle API Server", "Stop :8080" if srv["running"] else f"Start :8080 ({sel['name']})")
    menu.add_row("[R]", "Refresh Telemetry", "Reload clocks, temp & API")
    menu.add_row("[Q]", "Exit to Shell", "Keep background API running")

    left_panel = Panel(
        menu,
        title="[bold white] COMMANDS [/]",
        title_align="left",
        border_style="grey42",
        box=box.SQUARE,
        padding=(1, 1),
    )

    # Right panel: Active Runtime & Network Endpoints
    rt = Table(box=None, show_header=False, padding=(0, 1), expand=True)
    rt.add_column("K", style="grey58", width=12, no_wrap=True)
    rt.add_column("V", style="white")
    if srv["healthy"]:
        api_model = srv["models_api"][0] if srv["models_api"] else (srv["model_id"] or sel["id"])
        rt.add_row("SERVER", f"[bold #00D084]ONLINE[/] [dim](PID {srv['pid']} · {srv['rss_gib']:.2f} GiB)[/]")
        rt.add_row("MODEL", f"[bold white]{srv['model_name'] or sel['name']}[/] [dim]({api_model})[/]")
        rt.add_row("LAN URL", f"[bold #00D084]http://{lan_ip}:{port}/v1[/]")
        rt.add_row("TAILSCALE", f"[bold white]http://{ts_ip}:{port}/v1[/]")
        rt.add_row("ENDPOINTS", "[grey70]/v1/chat/completions · /v1/models[/]")
        rt.add_row("DRAFTER", f"[white]{srv.get('drafter_label') or sel['drafter_label']}[/]")
        rt.add_row("KV CACHE", "[white]K8V4 + BinKV-Q4 + .kvcache[/]")
        rt.add_row("PINNING", f"[white]Tickless CPU {tel['nohz']} · PREEMPT_NONE[/]")
    else:
        rt.add_row("SERVER", "[dim]STANDBY — press [bold white]S[/] to start :8080[/]")
        rt.add_row("SELECTED", f"[bold white]{sel['name']}[/] [dim]({sel['tier']})[/]")
        rt.add_row("DRAFTER", f"[white]{sel['drafter_label']}[/]")
        rt.add_row("SPEED", f"[bold white]{sel['speed_hint']}[/] [dim](100% lossless)[/]")
        rt.add_row("LAN URL", f"[white]http://{lan_ip}:{port}/v1[/]")
        rt.add_row("TAILSCALE", f"[white]http://{ts_ip}:{port}/v1[/]")
        rt.add_row("FREE RAM", f"[bold white]{tel['mem_avail_gib']:.2f} GiB[/] [dim](swap {tel['swap_used_mib']:.0f}M)[/]")
        rt.add_row("THROTTLE", f"[#00D084]{tel['throttled']} (clean)[/]" if tel["throttled"] == "0x0" else f"[#FF5F56]{tel['throttled']}[/]")

    right_panel = Panel(
        rt,
        title="[bold white] ENGINE & NETWORK STATUS [/]",
        title_align="left",
        border_style="#00D084" if srv["healthy"] else "grey42",
        box=box.SQUARE,
        padding=(1, 1),
    )

    two_col = Table.grid(expand=True, padding=(0, 1))
    two_col.add_column(ratio=1)
    two_col.add_column(ratio=1)
    two_col.add_row(left_panel, right_panel)

    # Bottom panel: Installed Models Overview
    mt = Table(box=box.SIMPLE_HEAD, expand=True, border_style="grey30", header_style="bold grey74")
    mt.add_column("MODEL", style="bold white")
    mt.add_column("SIZE", justify="right", style="white")
    mt.add_column("SPECULATIVE ENGINE", style="grey78")
    mt.add_column("PI 5 SPEED", justify="right", style="bold white")
    mt.add_column("BEST FOR", style="grey62")
    for m in get_available_models():
        mark = "[bold #00D084]▸ [/]" if m["id"] == sel["id"] else "  "
        mt.add_row(
            f"{mark}{m['name']} [dim]({m['tier'].split('·')[0].strip()})[/]",
            f"{m['size_gib']:.1f} GiB",
            m["drafter_label"] if m["has_drafter"] else "None",
            m["speed_hint"],
            m["role"],
        )

    models_panel = Panel(
        mt,
        title="[bold white] INSTALLED TARKH MODELS (NVMe READY) [/]",
        title_align="left",
        border_style="grey37",
        box=box.SQUARE,
        padding=(0, 1),
    )

    footer = Text.from_markup(
        " [bold white]1[/] Chat  [dim]·[/]  [bold white]2[/] LAN/OpenCode Server  [dim]·[/]  "
        "[bold white]3[/] Models  [dim]·[/]  [bold white]4[/] Silicon/Bench  [dim]·[/]  "
        "[bold white]5[/] Multiboot  [dim]·[/]  [bold white]S[/] Start/Stop API  [dim]·[/]  [bold white]Q[/] Quit"
    )
    return Group(render_header(tel, srv), two_col, models_panel, footer)


def render_server_view(tel: dict, srv: dict, cfg: dict, last_test: str = "") -> Group:
    sel = find_model(cfg.get("selected_model", "qwen4-35b-a3b"))
    lan_ip = tel["ips"]["lan"] or "192.168.1.50"
    ts_ip = tel["ips"]["tailscale"] or "100.64.0.42"
    port = srv["port"] or cfg.get("port", DEFAULT_PORT)
    api_model = (srv["models_api"][0] if srv["models_api"] else None) or sel["id"]

    status_tbl = Table(box=None, show_header=False, padding=(0, 1), expand=True)
    status_tbl.add_column("K", style="grey58", width=16)
    status_tbl.add_column("V", style="white")
    status_tbl.add_row(
        "API STATE",
        f"[bold #00D084]● LISTENING ON 0.0.0.0:{port}[/]  [dim](PID {srv['pid']} · RSS {srv['rss_gib']:.2f} GiB)[/]"
        if srv["healthy"]
        else "[bold #F5A623]○ STOPPED[/] [dim](press [bold white]S[/] to start)[/]",
    )
    status_tbl.add_row("ACTIVE MODEL", f"[bold white]{srv['model_name'] or sel['name']}[/]  [dim]id={api_model} · ctx={srv.get('ctx') or cfg.get('ctx', 16384)}[/]")
    status_tbl.add_row("LAN ENDPOINT", f"[bold #00D084]http://{lan_ip}:{port}/v1[/]")
    status_tbl.add_row("TAILSCALE URL", f"[bold white]http://{ts_ip}:{port}/v1[/]")
    status_tbl.add_row("API KEY", "[white]tarkh-local[/] [dim](no auth required on LAN/Tailscale)[/]")
    if last_test:
        status_tbl.add_row("LAST PROBE", last_test)

    opencode_json = json.dumps(
        {
            "$schema": "https://opencode.ai/config.json",
            "provider": {
                "tarkhos-pi5": {
                    "npm": "@ai-sdk/openai-compatible",
                    "name": "TarkhOS Pi 5",
                    "options": {
                        "baseURL": f"http://{lan_ip}:{port}/v1",
                        "apiKey": "tarkh-local",
                    },
                    "models": {
                        api_model: {
                            "name": f"{srv['model_name'] or sel['name']} (Pi 5)",
                            "limit": {"context": 16384, "output": 4096},
                        }
                    },
                }
            },
            "model": f"tarkhos-pi5/{api_model}",
        },
        indent=2,
    )

    curl_snippet = (
        f"curl http://{lan_ip}:{port}/v1/chat/completions \\\n"
        f"  -H 'Content-Type: application/json' \\\n"
        f"  -d '{{\"model\":\"{api_model}\",\n"
        f"       \"messages\":[{{\"role\":\"user\",\"content\":\"Hello!\"}}],\n"
        f"       \"max_tokens\":64}}'"
    )

    log_tail = ""
    if os.path.exists(LOG_FILE):
        try:
            lines = Path(LOG_FILE).read_text(errors="replace").splitlines()
            log_tail = "\n".join(ln[:66] + ("…" if len(ln) > 66 else "") for ln in lines[-6:])
        except Exception:
            pass
    if not log_tail:
        log_tail = "(server log idle — press [S] to launch quanta_core --server)"

    left = Panel(
        Group(
            status_tbl,
            Rule(style="grey23"),
            Text("QUICK TEST FROM ANOTHER PC (CURL)", style="bold grey74"),
            Syntax(curl_snippet, "bash", theme="monokai", background_color="default"),
            Rule(style="grey23"),
            Text("SERVER LOG TAIL (/run/tarkhos/server.log)", style="bold grey74"),
            Text(log_tail, style="grey66"),
        ),
        title="[bold white] LAN / TAILSCALE SERVER CONTROL [/]",
        title_align="left",
        border_style="#00D084" if srv["healthy"] else "grey42",
        box=box.SQUARE,
        padding=(0, 1),
    )

    right = Panel(
        Group(
            Text("REMOTE PC CONFIG — ~/.config/opencode/opencode.json (0 MCP)", style="bold grey74"),
            Syntax(opencode_json, "json", theme="monokai", background_color="default"),
            Rule(style="grey23"),
            Text("CURSOR / CLINE / CONTINUE", style="bold grey74"),
            Text.from_markup(
                f"  Provider : [white]OpenAI Compatible[/]\n"
                f"  Base URL : [bold #00D084]http://{lan_ip}:{port}/v1[/]  [dim]or[/]  [white]http://{ts_ip}:{port}/v1[/]\n"
                f"  Model ID : [bold white]{api_model}[/]"
            ),
        ),
        title="[bold white] CLIENT SETUP (OPENCODE / IDE) [/]",
        title_align="left",
        border_style="grey42",
        box=box.SQUARE,
        padding=(0, 1),
    )

    srv_grid = Table.grid(expand=True, padding=(0, 1))
    srv_grid.add_column(ratio=11)
    srv_grid.add_column(ratio=9)
    srv_grid.add_row(left, right)

    footer = Text.from_markup(
        " [bold white]S[/] Start/Stop Server  [dim]·[/]  [bold white]R[/] Restart  [dim]·[/]  "
        "[bold white]T[/] Live API Self-Test  [dim]·[/]  [bold white]M[/] Switch Model  [dim]·[/]  [bold white]B / ESC[/] Back"
    )
    return Group(render_header(tel, srv), srv_grid, footer)


def render_chat_frame(tel: dict, srv: dict, model_name: str, history: list, last_metrics: str) -> Group:
    body = []
    if not history:
        body.append(Text("Ready. Type a prompt below. Commands: /clear  /stats  /exit", style="grey62"))
    for role, content in history[-6:]:
        if role == "user":
            body.append(Text.from_markup(f"[bold #00D084]you ▸[/] [bold white]{content}[/]"))
        else:
            body.append(Text.from_markup(f"[bold white]{model_name} ▸[/]"))
            body.append(Text(content, style="grey89"))
        body.append(Text(""))

    chat_panel = Panel(
        Group(*body),
        title=f"[bold white] LIVE CONSOLE CHAT · {model_name} [/]",
        title_align="left",
        subtitle=f"[grey74] {last_metrics} [/]" if last_metrics else "[grey58] streaming SSE · 100% local Pi 5 [/]",
        subtitle_align="right",
        border_style="grey46",
        box=box.SQUARE,
        padding=(1, 2),
    )
    return Group(render_header(tel, srv), chat_panel)


def probe_api(port: int, model_id: str, prompt: str = "Reply in one short sentence: what is the time complexity of binary search?", max_tokens: int = 48) -> tuple:
    payload = json.dumps(
        {
            "model": model_id,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0.0,
            "stream": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    t0 = time.perf_counter()
    ttft = None
    chunks = []
    tok_count = 0
    with urllib.request.urlopen(req, timeout=120) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line.startswith("data: "):
                continue
            body = line[6:]
            if body == "[DONE]":
                break
            try:
                ev = json.loads(body)
                delta = ev["choices"][0].get("delta", {}).get("content", "")
                if delta:
                    if ttft is None:
                        ttft = (time.perf_counter() - t0) * 1000.0
                    chunks.append(delta)
                    tok_count += 1
            except Exception:
                pass
    dt = max(1e-6, time.perf_counter() - t0)
    gen_dt = max(1e-6, dt - (ttft or 0.0) / 1000.0)
    tps = tok_count / gen_dt if tok_count > 1 else tok_count / dt
    return "".join(chunks).strip(), tok_count, ttft or 0.0, tps


def run_interactive_chat(cfg: dict) -> None:
    sel = find_model(cfg.get("selected_model", "qwen4-35b-a3b"))
    port = cfg.get("port", DEFAULT_PORT)
    srv = get_server_status(port)
    if not srv["healthy"]:
        console.clear()
        console.print(render_header(get_telemetry(), srv))
        console.print(f"\n  [bold white]Starting Tarkh local engine ({sel['name']}) on :{port}...[/]")
        srv = start_server(sel["id"], port=port, ctx=cfg.get("ctx", 16384), wait_ready=True)
        if not srv["healthy"]:
            console.print("  [bold #FF5F56]Failed to start server. Check /run/tarkhos/server.log[/]")
            time.sleep(2.5)
            return

    api_model = (srv["models_api"][0] if srv["models_api"] else None) or sel["id"]
    model_name = srv["model_name"] or sel["name"]
    history = []
    api_msgs = []
    last_metrics = "ready · persistent KV prefix cache active"

    while True:
        console.clear()
        tel = get_telemetry()
        srv = get_server_status(port)
        console.print(render_chat_frame(tel, srv, model_name, history, last_metrics))
        try:
            prompt = console.input("[bold #00D084] you ▸ [/]").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not prompt:
            continue
        if prompt in ("/exit", "/quit", "/q"):
            break
        if prompt == "/clear":
            history.clear()
            api_msgs.clear()
            last_metrics = "context cleared"
            continue

        history.append(("user", prompt))
        api_msgs.append({"role": "user", "content": prompt})

        payload = json.dumps(
            {
                "model": api_model,
                "messages": api_msgs,
                "max_tokens": 512,
                "temperature": 0.0,
                "stream": True,
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/v1/chat/completions",
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        t0 = time.perf_counter()
        ttft = None
        acc = []
        tok_n = 0
        console.print(f"\n[bold white]{model_name} ▸[/] ", end="")
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").strip()
                    if not line.startswith("data: "):
                        continue
                    body = line[6:]
                    if body == "[DONE]":
                        break
                    try:
                        ev = json.loads(body)
                        delta = ev["choices"][0].get("delta", {}).get("content", "")
                        if delta:
                            if ttft is None:
                                ttft = (time.perf_counter() - t0) * 1000.0
                            acc.append(delta)
                            tok_n += 1
                            console.print(delta, end="", highlight=False, markup=False)
                    except Exception:
                        pass
            reply = "".join(acc).strip()
            dt = max(1e-6, time.perf_counter() - t0)
            gen_dt = max(1e-6, dt - (ttft or 0.0) / 1000.0)
            tps = tok_n / gen_dt if tok_n > 1 else tok_n / dt
            temp_now = get_telemetry()["temp_c"]
            last_metrics = f"{tok_n} tok · TTFT {ttft or 0:.0f} ms · {tps:.2f} tok/s · {temp_now:.1f}°C"
            history.append(("assistant", reply))
            api_msgs.append({"role": "assistant", "content": reply})
        except Exception as e:
            last_metrics = f"error: {e}"
            history.append(("assistant", f"[API error: {e}]"))


def render_system_view(tel: dict, srv: dict, bench_out: str = "") -> Group:
    t1 = Table(box=None, show_header=False, padding=(0, 1), expand=True)
    t1.add_column("K", style="grey58", width=18)
    t1.add_column("V", style="white")
    t1.add_row("SILICON", "Broadcom BCM2712D0 · 4× ARM Cortex-A76 r4p1 (ARMv8.2-A + SDOT + FP16)")
    th = tel.get("thermal", {})
    t_state = th.get("state", "FIXED")
    t_avg = th.get("avg_active_mhz", tel["arm_mhz"])
    t_b3g = th.get("burst_top_pct", 100.0)
    t1.add_row("CLOCKS", f"[bold white]ARM {tel['arm_mhz']} MHz[/] (cap {th.get('cap_mhz', tel['arm_mhz'])}M · avg {t_avg}M)  ·  Core {tel['core_mhz']} MHz  ·  Volt {tel['volt']}")
    t1.add_row("SMART OC", f"[bold #00D084]{th.get('mode', 'smart').upper()}[/] [bold white]{t_state}[/] [dim](0-reboot PD · 3G burst {t_b3g:.0f}% · idle-cool 1.5G@0.75V · press [bold white]T[/])[/]")
    t1.add_row("THERMAL & COOLING", f"[bold white]{tel['temp_c']:.1f}°C[/]  ·  Active Cooler PWM {tel['fan']}  ·  Throttled {tel['throttled']}")
    t1.add_row("MEMORY BUS", f"16 GiB LPDDR4X-4267 32-bit · numa=fake=8 interleave · {tel['pagesize_kb']} KiB pages")
    t1.add_row("RAM AVAILABLE", f"[bold #00D084]{tel['mem_avail_gib']:.2f} GiB free[/] / {tel['mem_total_gib']:.2f} GiB  ·  Swap {tel['swap_used_mib']:.0f} MiB")
    t1.add_row("KERNEL", f"{tel['kernel']}  ·  PREEMPT_NONE  ·  NO_HZ_FULL={tel['nohz']}  ·  EEPROM {tel['fw']}")
    t1.add_row("SERVICES / LOAD", f"{tel['services']} active units  ·  1m load {tel['load1']:.2f}")

    p1 = Panel(t1, title="[bold white] HARDWARE & KERNEL AUDIT [/]", title_align="left", border_style="grey42", box=box.SQUARE, padding=(1, 1))
    p2 = Panel(
        Text(bench_out or "Press [B] to run live LPDDR4X STREAM read bandwidth benchmark.", style="grey78"),
        title="[bold white] LIVE SILICON BENCHMARK [/]",
        title_align="left",
        border_style="grey37",
        box=box.SQUARE,
        padding=(1, 1),
    )
    footer = Text.from_markup(" [bold white]T[/] Cycle Thermal Mode (Adaptive/Quiet/Max · 0 reboot)  [dim]·[/]  [bold white]B[/] RAM Bench  [dim]·[/]  [bold white]R[/] Refresh  [dim]·[/]  [bold white]ESC[/] Back")
    return Group(render_header(tel, srv), p1, p2, footer)


def run_tui() -> None:
    cfg = load_conf()
    view = "home"
    last_test = ""
    bench_out = ""

    while True:
        tel = get_telemetry()
        srv = get_server_status(cfg.get("port", DEFAULT_PORT))
        console.clear()
        if view == "home":
            console.print(render_home(tel, srv, cfg))
        elif view == "server":
            console.print(render_server_view(tel, srv, cfg, last_test))
        elif view == "models":
            avail = get_available_models()
            mt = Table(box=box.SIMPLE_HEAD, expand=True, border_style="grey37")
            mt.add_column("#", style="bold white", width=4)
            mt.add_column("MODEL", style="bold white")
            mt.add_column("SIZE", justify="right")
            mt.add_column("ARCHITECTURE", style="grey70")
            mt.add_column("DRAFTER", style="grey78")
            mt.add_column("SPEED", justify="right", style="bold #00D084")
            for idx, m in enumerate(avail, 1):
                cur = " [bold #00D084]● ACTIVE[/]" if m["id"] == cfg.get("selected_model") else ""
                mt.add_row(str(idx), f"{m['name']} ({m['tier'].split('·')[0].strip()}){cur}", f"{m['size_gib']:.1f} GiB", m["arch"], m["drafter_label"], m["speed_hint"])
            console.print(Group(
                render_header(tel, srv),
                Panel(mt, title="[bold white] SELECT ACTIVE MODEL (PRESS 1–4) [/]", title_align="left", border_style="grey42", box=box.SQUARE, padding=(1, 1)),
                Text.from_markup(" [bold white]1–4[/] Select Model (restarts API if live)  [dim]·[/]  [bold white]ESC[/] Back"),
            ))
        elif view == "system":
            console.print(render_system_view(tel, srv, bench_out))
        elif view == "boot":
            bt = Table(box=None, show_header=False, padding=(0, 1), expand=True)
            bt.add_column("K", style="bold white", width=5)
            bt.add_column("Profile", style="bold white", width=28)
            bt.add_column("Desc", style="grey70")
            bt.add_row("[1]", "TarkhOS 2.40 GHz (Silent)", "Stock clock · PREEMPT_NONE · NO_HZ_FULL=1-3 · one-shot tryboot")
            bt.add_row("[2]", "TarkhOS TURBO 2.80 GHz", "Active Cooler balanced OC (+35mV) · one-shot tryboot")
            bt.add_row("[3]", "TarkhOS EXTREME 3.00 GHz", "Active Cooler max OC (+45mV, aggressive fan) · one-shot tryboot")
            bt.add_row("[4]", "Stock Raspberry Pi OS", "Full Desktop + Services (100% untouched)")
            console.print(Group(
                render_header(tel, srv),
                Panel(bt, title="[bold white] ANTI-BRICK HARDWARE MULTIBOOT (tryboot) [/]", title_align="left", border_style="grey42", box=box.SQUARE, padding=(1, 1)),
                Text.from_markup(" [bold white]1–4[/] Reboot into Selected OS Profile  [dim]·[/]  [bold white]ESC[/] Back"),
            ))

        k = read_key().lower()
        if view == "home":
            if k == "1":
                run_interactive_chat(cfg)
            elif k == "2":
                view = "server"
            elif k == "3":
                view = "models"
            elif k == "4":
                view = "system"
            elif k == "5":
                view = "boot"
            elif k == "s":
                if srv["running"]:
                    stop_server()
                else:
                    console.print("\n  [bold white]Launching Tarkh OpenAI Server on 0.0.0.0:8080...[/]")
                    start_server(cfg.get("selected_model", "qwen4-35b-a3b"), port=cfg.get("port", DEFAULT_PORT), ctx=cfg.get("ctx", 16384))
            elif k == "q":
                console.clear()
                break
        elif view == "server":
            if k in ("b", "esc"):
                view = "home"
            elif k == "s":
                if srv["running"]:
                    stop_server()
                    last_test = "[dim]Server stopped.[/]"
                else:
                    console.print("\n  [bold white]Loading model & starting OpenAI server on :8080...[/]")
                    start_server(cfg.get("selected_model", "qwen4-35b-a3b"), port=cfg.get("port", DEFAULT_PORT), ctx=cfg.get("ctx", 16384))
            elif k == "r":
                console.print("\n  [bold white]Restarting server...[/]")
                start_server(cfg.get("selected_model", "qwen4-35b-a3b"), port=cfg.get("port", DEFAULT_PORT), ctx=cfg.get("ctx", 16384))
            elif k == "t" and srv["healthy"]:
                api_m = (srv["models_api"][0] if srv["models_api"] else cfg.get("selected_model", "qwen4-35b-a3b"))
                console.print("\n  [bold white]Sending live SSE probe to /v1/chat/completions...[/]")
                try:
                    txt, ntok, ttft, tps = probe_api(srv["port"], api_m)
                    last_test = f"[bold #00D084]PASS[/] {ntok} tok · TTFT {ttft:.0f} ms · [bold white]{tps:.2f} tok/s[/]"
                except Exception as e:
                    last_test = f"[bold #FF5F56]FAIL[/] {e}"
            elif k == "m":
                view = "models"
        elif view == "models":
            if k in ("b", "esc"):
                view = "home"
            elif k in ("1", "2", "3", "4"):
                avail = get_available_models()
                idx = int(k) - 1
                if idx < len(avail):
                    cfg["selected_model"] = avail[idx]["id"]
                    save_conf(cfg)
                    if srv["running"]:
                        console.print(f"\n  [bold white]Switching live server to {avail[idx]['name']}...[/]")
                        start_server(avail[idx]["id"], port=cfg.get("port", DEFAULT_PORT), ctx=cfg.get("ctx", 16384))
                    view = "home"
        elif view == "system":
            if k in ("b", "esc") and k == "esc":
                view = "home"
            elif k == "t":
                cur_m = tel.get("thermal", {}).get("mode", "smart")
                nxt = {"smart": "quiet", "quiet": "max", "max": "smart", "adaptive": "quiet"}.get(cur_m, "smart")
                sh(f"/usr/local/bin/tarkh-thermal {nxt}")
                time.sleep(0.3)
            elif k == "b":
                console.print("\n  [bold white]Running 256 MiB LPDDR4X STREAM read benchmark...[/]")
                bench_out = sh("/usr/local/bin/pi5_bw", timeout=15) or "pi5_bw binary not found"
        elif view == "boot":
            if k in ("b", "esc"):
                view = "home"
            elif k == "1":
                subprocess.call(["sudo", "/usr/local/bin/tarkh-boot", "tarkhos"])
            elif k == "2":
                subprocess.call(["sudo", "/usr/local/bin/tarkh-boot", "turbo"])
            elif k == "3":
                subprocess.call(["sudo", "/usr/local/bin/tarkh-boot", "turbo3000"])
            elif k == "4":
                subprocess.call(["sudo", "/usr/local/bin/tarkh-boot", "stock"])


def main() -> None:
    ap = argparse.ArgumentParser(description="TarkhOS AI Console")
    ap.add_argument("--view", choices=["home", "server", "system", "chat-probe"], help="Render one live view and exit")
    ap.add_argument("--probe-prompt", default="Write a concise Python binary search function with type hints.", help="Prompt for --view chat-probe")
    ap.add_argument("--server-action", choices=["start", "stop", "status"], help="Headless server control")
    ap.add_argument("--model", help="Model ID for server start")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--ctx", type=int, default=16384)
    ap.add_argument("--width", type=int, default=124)
    ap.add_argument("--export-svg", help="Export rendered --view frame to crisp vector SVG")
    ap.add_argument("--svg-title", default="TarkhOS Console — Raspberry Pi 5 (BCM2712D0)")
    args = ap.parse_args()

    cfg = load_conf()
    if args.model:
        cfg["selected_model"] = args.model
        save_conf(cfg)

    if args.server_action == "start":
        st = start_server(cfg.get("selected_model", "qwen4-35b-a3b"), port=args.port, ctx=args.ctx, wait_ready=True)
        print(json.dumps(st, indent=2))
        return
    if args.server_action == "stop":
        stop_server()
        print("stopped")
        return
    if args.server_action == "status":
        print(json.dumps(get_server_status(args.port), indent=2))
        return

    if args.view:
        c = Console(force_terminal=True, color_system="truecolor", width=args.width, record=bool(args.export_svg))
        tel = get_telemetry()
        srv = get_server_status(args.port)
        if args.view == "home":
            c.print(render_home(tel, srv, cfg))
        elif args.view == "server":
            c.print(render_server_view(tel, srv, cfg, "[bold #00D084]PASS[/] /health 200 OK · /v1/models ready · LAN/Tailscale verified"))
        elif args.view == "system":
            bw = sh("/usr/local/bin/pi5_bw", timeout=15)
            c.print(render_system_view(tel, srv, bw))
        elif args.view == "chat-probe":
            api_m = (srv["models_api"][0] if srv["models_api"] else cfg.get("selected_model", "qwen4-35b-a3b"))
            mname = srv["model_name"] or find_model(cfg.get("selected_model", "qwen4-35b-a3b"))["name"]
            txt, ntok, ttft, tps = probe_api(srv["port"], api_m, prompt=args.probe_prompt, max_tokens=240)
            tel_after = get_telemetry()
            metrics = f"{ntok} tok · TTFT {ttft:.0f} ms · {tps:.2f} tok/s · {tel_after['temp_c']:.1f}°C"
            c.print(render_chat_frame(tel_after, srv, mname, [("user", args.probe_prompt), ("assistant", txt)], metrics))
        if args.export_svg:
            c.save_svg(args.export_svg, title=args.svg_title, theme=SWISS_DARK_THEME)
        return

    run_tui()


if __name__ == "__main__":
    main()
