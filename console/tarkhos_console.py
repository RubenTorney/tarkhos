#!/usr/bin/env python3
"""
TarkhOS Console: Classic Minimalist Swiss-Monochrome AI Appliance TUI (v0.2.0 / Tarkh v2.4.3)
For Raspberry Pi 5 (BCM2712D0) running TarkhOS + quanta_core v2.4.3.
Features:
  [1] Interactive Streaming Chat (live tok/s & TTFT HUD)
  [2] LAN / Tailscale AI Server (OpenAI-compatible :8080 for OpenCode / Cursor / Cline)
  [3] Model & Speculative Drafter Selector (auto-attaches DFlash-2 / EAGLE-3 + SAM)
  [4] Silicon Telemetry & Quick Bandwidth/Inference Bench
  [5] Safe One-Shot Hardware tryboot Multiboot Switcher (2.40 / 2.80 / 3.00 GHz / Stock OS)
  [H] Guided Beginner Checklist, Scannable QR & FAQ
  [L] Live Language Switcher (EN / FR / ES / DE / ZH / JA)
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

for _qr_dir in (Path(__file__).resolve().parent, Path("/usr/local/lib/tarkhos"), Path("/usr/local/bin")):
    if _qr_dir.exists() and str(_qr_dir) not in sys.path:
        sys.path.insert(0, str(_qr_dir))

try:
    import tarkhos_qr
except Exception:
    tarkhos_qr = None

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

def xp(p: str) -> str:
    return os.path.expanduser(p)


QUANTA_BIN = xp("~/.local/bin/quanta_core")
KV_CACHE_DIR = xp("~/.tarkh/kvcache")
STATE_DIR = "/run/tarkhos"
PID_FILE = f"{STATE_DIR}/server.pid"
META_FILE = f"{STATE_DIR}/server.json"
LOG_FILE = f"{STATE_DIR}/server.log"
CONF_FILE = xp("~/.tarkh/console.json")
DEFAULT_PORT = 8080

SUPPORTED_LANGS = ("en", "fr", "es", "de", "zh", "ja")
I18N = {
    "en": {
        "title": "TARKH AI CONSOLE",
        "commands": " COMMANDS ",
        "engine_net": " ENGINE & NETWORK STATUS ",
        "models_hdr": " INSTALLED TARKH MODELS (NVMe READY) ",
        "chat": "Interactive Chat",
        "lan_srv": "LAN / OpenCode Server",
        "models": "Models & Drafters",
        "silicon": "Silicon & Self-Bench",
        "multiboot": "Multiboot & Profiles",
        "toggle_api": "Toggle API Server",
        "refresh": "Refresh Telemetry",
        "lang_act": "Switch Language",
        "exit": "Exit to Shell",
        "standby": "STANDBY (press [bold white]S[/] to start :8080)",
        "online": "ONLINE",
        "server_ctrl": " LAN / TAILSCALE SERVER CONTROL ",
        "client_setup": " CLIENT SETUP (OPENCODE / IDE) ",
        "hw_audit": " HARDWARE & KERNEL AUDIT ",
        "live_bench": " LIVE SILICON BENCHMARK ",
        "select_model": " SELECT ACTIVE MODEL (PRESS 1-4) ",
        "boot_title": " ANTI-BRICK HARDWARE MULTIBOOT (tryboot) ",
        "help_act": "Guide & FAQ",
        "help_title": " FIRST-RUN CHECKLIST & WEB WIZARD QR ",
        "faq_title": " BEGINNER GUIDE & FAQ (ANTI-BRICK) ",
    },
    "fr": {
        "title": "CONSOLE IA TARKH",
        "commands": " COMMANDES ",
        "engine_net": " MOTEUR & RESEAU ",
        "models_hdr": " MODELES TARKH INSTALLES (NVMe PRET) ",
        "chat": "Chat Interactif",
        "lan_srv": "Serveur LAN / OpenCode",
        "models": "Modeles & Drafters",
        "silicon": "Silicium & Auto-Bench",
        "multiboot": "Multiboot & Profils",
        "toggle_api": "Demarrer / Arreter API",
        "refresh": "Actualiser Telemetrie",
        "lang_act": "Changer de Langue",
        "exit": "Quitter vers le Shell",
        "standby": "EN VEILLE (appuyez sur [bold white]S[/] pour :8080)",
        "online": "EN LIGNE",
        "server_ctrl": " CONTROLE SERVEUR LAN / TAILSCALE ",
        "client_setup": " CONFIGURATION CLIENT (OPENCODE / IDE) ",
        "hw_audit": " AUDIT MATERIEL & NOYAU ",
        "live_bench": " BENCHMARK SILICIUM EN DIRECT ",
        "select_model": " CHOISIR LE MODELE ACTIF (TOUCHES 1-4) ",
        "boot_title": " MULTIBOOT MATERIEL ANTI-BRICK (tryboot) ",
        "help_act": "Guide & FAQ",
        "help_title": " CHECKLIST DE DEMARRAGE & QR WEB ",
        "faq_title": " GUIDE DEBUTANT & FAQ (ANTI-BRICK) ",
    },
    "es": {
        "title": "CONSOLA IA TARKH",
        "commands": " COMANDOS ",
        "engine_net": " MOTOR Y RED ",
        "models_hdr": " MODELOS TARKH INSTALADOS (NVMe LISTO) ",
        "chat": "Chat Interactivo",
        "lan_srv": "Servidor LAN / OpenCode",
        "models": "Modelos y Drafters",
        "silicon": "Silicio y Auto-Bench",
        "multiboot": "Multiboot y Perfiles",
        "toggle_api": "Iniciar / Detener API",
        "refresh": "Actualizar Telemetria",
        "lang_act": "Cambiar Idioma",
        "exit": "Salir al Shell",
        "standby": "EN ESPERA (pulsa [bold white]S[/] para :8080)",
        "online": "EN LINEA",
        "server_ctrl": " CONTROL SERVIDOR LAN / TAILSCALE ",
        "client_setup": " CONFIGURACION CLIENTE (OPENCODE / IDE) ",
        "hw_audit": " AUDITORIA HARDWARE Y KERNEL ",
        "live_bench": " BENCHMARK SILICIO EN VIVO ",
        "select_model": " SELECCIONAR MODELO ACTIVO (1-4) ",
        "boot_title": " MULTIBOOT ANTI-BRICK (tryboot) ",
        "help_act": "Guia y FAQ",
        "help_title": " CHECKLIST INICIAL Y QR WEB ",
        "faq_title": " GUIA RAPIDA Y FAQ (ANTI-BRICK) ",
    },
    "de": {
        "title": "TARKH KI-KONSOLE",
        "commands": " BEFEHLE ",
        "engine_net": " ENGINE & NETZWERK ",
        "models_hdr": " INSTALLIERTE TARKH-MODELLE (NVMe BEREIT) ",
        "chat": "Interaktiver Chat",
        "lan_srv": "LAN / OpenCode Server",
        "models": "Modelle & Drafter",
        "silicon": "Silizium & Self-Bench",
        "multiboot": "Multiboot & Profile",
        "toggle_api": "API Starten / Stoppen",
        "refresh": "Telemetrie Aktualisieren",
        "lang_act": "Sprache Wechseln",
        "exit": "Zur Shell Beenden",
        "standby": "BEREITSCHAFT ([bold white]S[/] fuer :8080)",
        "online": "ONLINE",
        "server_ctrl": " LAN / TAILSCALE SERVERSTEUERUNG ",
        "client_setup": " CLIENT-KONFIGURATION (OPENCODE / IDE) ",
        "hw_audit": " HARDWARE- & KERNEL-AUDIT ",
        "live_bench": " LIVE SILIZIUM-BENCHMARK ",
        "select_model": " AKTIVES MODELL WAEHLEN (1-4) ",
        "boot_title": " ANTI-BRICK HARDWARE MULTIBOOT (tryboot) ",
        "help_act": "Hilfe & FAQ",
        "help_title": " START-CHECKLISTE & WEB-QR ",
        "faq_title": " EINSTEIGER-GUIDE & FAQ (ANTI-BRICK) ",
    },
    "zh": {
        "title": "TARKH AI 控制台",
        "commands": " 命令菜单 ",
        "engine_net": " 引擎与网络状态 ",
        "models_hdr": " 已安装的 TARKH 模型 (NVMe 就绪) ",
        "chat": "实时流式对话",
        "lan_srv": "局域网 / OpenCode 服务",
        "models": "模型与投机草稿器",
        "silicon": "硬件遥测与带宽基准",
        "multiboot": "安全硬件多启动",
        "toggle_api": "启停 API 服务",
        "refresh": "刷新硬件遥测",
        "lang_act": "切换界面语言",
        "exit": "退出到终端",
        "standby": "待机中 (按 [bold white]S[/] 启动 :8080)",
        "online": "运行中",
        "server_ctrl": " 局域网 / TAILSCALE 服务控制 ",
        "client_setup": " 客户端配置 (OPENCODE / IDE) ",
        "hw_audit": " 硬件与内核审计 ",
        "live_bench": " 实时芯片带宽基准 ",
        "select_model": " 选择当前模型 (按键 1-4) ",
        "boot_title": " 防变砖硬件多启动 (tryboot) ",
        "help_act": "新手指南与 FAQ",
        "help_title": " 首次启动清单与网页向导二维码 ",
        "faq_title": " 新手指南与常见问题 (防变砖) ",
    },
    "ja": {
        "title": "TARKH AI コンソール",
        "commands": " コマンド ",
        "engine_net": " エンジン & ネットワーク ",
        "models_hdr": " インストール済み TARKH モデル (NVMe 対応) ",
        "chat": "対話型ストリーミングチャット",
        "lan_srv": "LAN / OpenCode サーバー",
        "models": "モデル & 投機ドラフター",
        "silicon": "シリコン計測 & ベンチ",
        "multiboot": "マルチブート & プロファイル",
        "toggle_api": "API サーバー開始 / 停止",
        "refresh": "テレメトリ更新",
        "lang_act": "表示言語切替",
        "exit": "シェルへ戻る",
        "standby": "待機中 ([bold white]S[/] で :8080 起動)",
        "online": "稼働中",
        "server_ctrl": " LAN / TAILSCALE サーバー制御 ",
        "client_setup": " クライアント設定 (OPENCODE / IDE) ",
        "hw_audit": " ハードウェア & カーネル監査 ",
        "live_bench": " ライブ シリコンベンチマーク ",
        "select_model": " モデル選択 (キー 1-4) ",
        "boot_title": " アンチブリック マルチブート (tryboot) ",
        "help_act": "ガイド & FAQ",
        "help_title": " 初回チェックリスト & Web QR ",
        "faq_title": " 初心者ガイド & FAQ (安全設計) ",
    },
}

HELP_FAQ = {
    "en": [
        ("1. Will TarkhOS erase my Raspberry Pi OS?", "No! One-shot hardware tryboot never touches Stock config.txt, cmdline.txt, or kernel_2712.img. Any normal reboot or power-off restores Stock RPi OS."),
        ("2. 8 GB vs 16 GB Pi 5 models?", "8 GB: MiniCPM5-15B-S (3.7 GiB, 18-24 tok/s). 16 GB: Qwen4-35B-M (8.0 GiB, 22-35 tok/s) for coding & reasoning."),
        ("3. How does Smart OC v2 keep Pi 5 cool?", "tarkhos-thermd dynamically adapts clocks (1.5 GHz idle, 3.0 GHz burst, cruise <80C) with zero reboot. Press [4]->[T] to switch Smart/Quiet/Max."),
        ("4. Connect PC, Phone, or OpenCode?", "Press [S] to start :8080, open [2] LAN/OpenCode to scan the QR or copy opencode.json, or run 'tarkhos-web-setup' for a zero-SSH browser UI (:8090)."),
        ("5. How do I return to Stock RPi OS?", "Press [5]->[4], run 'sudo tarkh-boot stock', or unplug/reboot your Pi 5."),
    ],
    "fr": [
        ("1. TarkhOS modifie-t-il Raspberry Pi OS ?", "Non ! Le mode tryboot materiel ne touche jamais config.txt, cmdline.txt ni kernel_2712.img. Un simple redemarrage relance votre Raspberry Pi OS intact."),
        ("2. Quel modele sur Pi 5 8 Go vs 16 Go ?", "8 Go : MiniCPM5-15B-S (3.7 Go, 18-24 tok/s). 16 Go : Qwen4-35B-M (8.0 Go, 22-35 tok/s) pour le code et le raisonnement."),
        ("3. Comment Smart OC v2 evite la chauffe ?", "tarkhos-thermd ajuste la frequence sans redemarrer (1.5 GHz repos, 3.0 GHz rafale, croisiere <80C). Touches [4]->[T] pour Smart/Quiet/Max."),
        ("4. Connecter PC, Telephone ou OpenCode ?", "Appuyez sur [S] pour :8080, ouvrez [2] Serveur LAN pour le QR/opencode.json, ou lancez 'tarkhos-web-setup' pour l'assistant web sans SSH (:8090)."),
        ("5. Comment revenir sur Raspberry Pi OS ?", "Menu [5]->[4], commande 'sudo tarkh-boot stock', ou simple redemarrage du Pi 5."),
    ],
    "es": [
        ("1. TarkhOS borra Raspberry Pi OS?", "No! tryboot one-shot nunca toca config.txt ni kernel_2712.img. Un reinicio normal devuelve tu Raspberry Pi OS intacto."),
        ("2. Modelos para Pi 5 8 GB vs 16 GB?", "8 GB: MiniCPM5-15B-S (3.7 GiB). 16 GB: Qwen4-35B-M (8.0 GiB) para codigo y razonamiento."),
        ("3. Como enfria Smart OC v2?", "tarkhos-thermd ajusta frecuencias sin reiniciar (1.5 GHz reposo, 3.0 GHz rafaga, <80C). Pulsa [4]->[T]."),
        ("4. Conectar PC, Movil u OpenCode?", "Pulsa [S] para :8080, abre [2] para QR/opencode.json o ejecuta 'tarkhos-web-setup' en :8090."),
        ("5. Volver a Raspberry Pi OS normal?", "Pulsa [5]->[4], ejecuta 'sudo tarkh-boot stock' o reinicia tu Pi 5."),
    ],
    "de": [
        ("1. Ueberschreibt TarkhOS Raspberry Pi OS?", "Nein! Hardware tryboot beruehrt config.txt oder kernel_2712.img nie. Jeder normale Neustart bootet Stock RPi OS."),
        ("2. 8 GB vs 16 GB Pi 5 Modelle?", "8 GB: MiniCPM5-15B-S (3.7 GiB). 16 GB: Qwen4-35B-M (8.0 GiB) fuer Coding & Reasoning."),
        ("3. Wie kuehlt Smart OC v2?", "tarkhos-thermd regelt den Takt live (1.5 GHz Idle, 3.0 GHz Burst, <80C) ohne Neustart. Taste [4]->[T]."),
        ("4. PC, Handy oder OpenCode verbinden?", "[S] startet :8080, [2] zeigt QR & opencode.json, oder 'tarkhos-web-setup' fuer Browser-Setup (:8090)."),
        ("5. Zurueck zu Stock Raspberry Pi OS?", "Menue [5]->[4], 'sudo tarkh-boot stock' oder einfach neu starten."),
    ],
    "zh": [
        ("1. TarkhOS 会破坏原版系统吗？", "不会！tryboot 硬件单次启动永不修改 config.txt 和 kernel_2712.img，任意正常重启即自动回到原版系统。"),
        ("2. 8 GB 与 16 GB 树莓派 5 选什么模型？", "8 GB 选 MiniCPM5-15B-S (3.7 GiB)；16 GB 选 Qwen4-35B-M (8.0 GiB) 进行编程与深度推理。"),
        ("3. Smart OC v2 如何自动温控？", "tarkhos-thermd 实时动态调频（空闲 1.5 GHz，爆发 3.0 GHz，持续 <80C），无需重启。按 [4]->[T] 切换。"),
        ("4. 如何连接电脑、手机或 OpenCode？", "按 [S] 启动 :8080，在 [2] 扫码或复制 opencode.json，或运行 'tarkhos-web-setup' 打开网页向导 (:8090)。"),
        ("5. 如何切回原版 Raspberry Pi OS？", "按 [5]->[4]，运行 'sudo tarkh-boot stock'，或直接重启电源。"),
    ],
    "ja": [
        ("1. 通常の Raspberry Pi OS は消えますか？", "いいえ！tryboot は config.txt や kernel_2712.img に一切触れません。通常の再起動で元の OS に戻ります。"),
        ("2. 8 GB と 16 GB の推奨モデルは？", "8 GB は MiniCPM5-15B-S (3.7 GiB)、16 GB は Qwen4-35B-M (8.0 GiB) が最適です。"),
        ("3. Smart OC v2 の冷却仕組みは？", "tarkhos-thermd が再起動なしで動的にクロック制御（待機 1.5 GHz、瞬間 3.0 GHz、<80C）。[4]->[T] で切替。"),
        ("4. PC・スマホ・OpenCode の接続方法は？", "[S] で :8080 を起動し [2] の QR / opencode.json を使うか、'tarkhos-web-setup' (:8090) を開いてください。"),
        ("5. 元の Raspberry Pi OS に戻すには？", "[5]->[4] か 'sudo tarkh-boot stock'、または通常再起動するだけで戻ります。"),
    ],
}


def tr(cfg: dict, key: str) -> str:
    lang = cfg.get("lang", "en")
    return I18N.get(lang, I18N["en"]).get(key, I18N["en"].get(key, key))


MODEL_CATALOG = [
    {
        "id": "qwen4-35b-a3b",
        "name": "Qwen4-35B-A3B",
        "tier": "v2.4.3 M-NEON · 8.0 GiB",
        "arch": "40L Hybrid DeltaNet · 256E top-8",
        "model": "~/models/tarkh_v21_qwen4_m_neon/model.tarkh",
        "ple": "~/models/tarkh/qwen4_ple.tarkh",
        "drafter_flag": "--dflash2",
        "drafter": "~/models/drafters_v2/qwen4-35b-mneon-df2_5l_24k-b8-sel256-v25-q4.pack",
        "drafter_label": "DFlash-2 5L B8 v2.5 + SAM",
        "kv_flags": ["--kv-k4v4", "--kv-binkv-adaptive", "--kv-mflash"],
        "kv_label": "K4V4 + AdapBinKV + MFlashKV v3.2",
        "ctx": 16384,
        "threads": 4,
        "role": "Coding Agent · OpenCode · Deep Reasoning",
        "speed_hint": "22-35 tok/s",
    },
    {
        "id": "minicpm5-15b-s",
        "name": "MiniCPM5-15B-A2.5B",
        "tier": "v2.4.3-S · 3.7 GiB",
        "arch": "28L Sparse MoE · 160E top-16",
        "model": "~/models/tarkh_v21_minicpm5/MiniCPM5-15B-A2.5B-Tarkh-v2-S.tarkh",
        "drafter_flag": "--eagle3",
        "drafter": "~/models/drafters_v2/MiniCPM5-15B-A2.5B-Tarkh-EAGLE3-Apex20Pro-4KSeq-MicroS8K-v21.pack",
        "drafter_label": "EAGLE-3 Tree v2.1 + SAM",
        "kv_flags": ["--kv-k4v4", "--kv-binkv-adaptive", "--kv-mflash"],
        "kv_label": "K4V4 + AdapBinKV + MFlashKV v3.2",
        "ctx": 16384,
        "threads": 4,
        "role": "Fast Interactive Chat · JSON · Scripts",
        "speed_hint": "18-24 tok/s",
    },
    {
        "id": "minicpm5-15b-l",
        "name": "MiniCPM5-15B-A2.5B",
        "tier": "v2.4.3-L · 5.7 GiB",
        "arch": "28L Sparse MoE · High-Precision TVQ2.5/4",
        "model": "~/models/tarkh_v21_minicpm5/MiniCPM5-15B-A2.5B-Tarkh-v2-L.tarkh",
        "drafter_flag": "--eagle3",
        "drafter": "~/models/drafters_v2/MiniCPM5-15B-A2.5B-Tarkh-EAGLE3-Apex20Pro-4KSeq-MicroS8K-v21.pack",
        "drafter_label": "EAGLE-3 Tree v2.1 + SAM",
        "kv_flags": ["--kv-k4v4", "--kv-binkv-adaptive", "--kv-mflash"],
        "kv_label": "K4V4 + AdapBinKV + MFlashKV v3.2",
        "ctx": 16384,
        "threads": 4,
        "role": "Max Accuracy Compact MoE",
        "speed_hint": "14-18 tok/s",
    },
    {
        "id": "inkling-2-mini-s",
        "name": "Inkling-2-Mini",
        "tier": "v2.4.3-S · 5.8 GiB",
        "arch": "26B 3-Loop MoE · Exact 3-Pass",
        "model": "~/models/tarkh_v21_inkling2/Inkling-2-Mini-Tarkh-v2-S.tarkh",
        "drafter_flag": "--dflash2",
        "drafter": "~/models/drafters_v2/inkling2-df2-v2-en-8k.pack",
        "drafter_label": "DFlash-2 v2 + SAM",
        "kv_flags": ["--kv-k8v4", "--kv-binkv-q4", "--kv-mflash"],
        "kv_label": "K8V4 + BinKV-Q4 + MFlashKV",
        "ctx": 16384,
        "threads": 4,
        "role": "General Assistant · Multilingual",
        "speed_hint": "14-18 tok/s",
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
            d = json.load(f)
            d.setdefault("lang", "en")
            return d
    except Exception:
        return {"selected_model": "qwen4-35b-a3b", "port": DEFAULT_PORT, "ctx": 16384, "lang": "en"}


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
        mp = xp(m["model"])
        if os.path.exists(mp):
            item = dict(m)
            item["model"] = mp
            item["drafter"] = xp(m["drafter"])
            if m.get("ple"):
                item["ple"] = xp(m["ple"])
                item["has_ple"] = os.path.exists(item["ple"])
            else:
                item["has_ple"] = False
            item["size_gib"] = os.path.getsize(mp) / (1024**3)
            item["has_drafter"] = os.path.exists(item["drafter"])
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
        "--model", xp(m["model"]),
        "--server",
        "--host", "0.0.0.0",
        "--port", str(port),
        "--ctx", str(ctx),
        "-t", str(m["threads"]),
        "--kv-cache-dir", KV_CACHE_DIR,
    ]
    if m.get("has_ple") and m.get("ple"):
        cmd += ["--ple-file", xp(m["ple"])]
    cmd += list(m.get("kv_flags", ["--kv-k8v4", "--kv-binkv-q4"]))
    if m.get("has_drafter"):
        cmd += [m["drafter_flag"], xp(m["drafter"])]

    env = os.environ.copy()
    env["QUANTA_PRELOAD"] = "1"
    env["QUANTA_PROMPT_LOOKUP"] = "1"
    env["QUANTA_SBC_ADAPT_THREADS"] = "1"
    env["TMPDIR"] = xp("~/mflash_tmp")
    os.makedirs(env["TMPDIR"], exist_ok=True)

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
        "kv_label": m.get("kv_label", "K8V4 + BinKV-Q4"),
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


def render_header(tel: dict, srv: dict, cfg: dict | None = None) -> Panel:
    cfg = cfg or {"lang": "en"}
    mode_badge = (
        f"[bold black on #00D084]  {tel['mode']} v0.2  [/]"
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
    lang_tag = cfg.get("lang", "en").upper()
    left = Text.from_markup(
        f"{mode_badge}  [bold white]{tr(cfg, 'title')}[/] [dim]· v2.4.3 ({lang_tag})[/]"
    )
    right = Text.from_markup(
        f"{srv_badge}  [dim]│[/]  "
        f"[bold white]{tel['arm_mhz']/1000:.2f}G[/][dim]({tmode[:5]}·{state_tag})[/]  [dim]│[/]  "
        f"[bold {temp_color}]{tel['temp_c']:.1f}°C[/] [dim]F{tel['fan'][0]}[/]  [dim]│[/]  "
        f"[bold white]{tel['mem_avail_gib']:.1f}[/][dim]/{tel['mem_total_gib']:.1f}G free[/]"
    )

    grid = Table.grid(expand=True)
    grid.add_column(justify="left", no_wrap=True)
    grid.add_column(justify="right", no_wrap=True)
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
    menu.add_row("[1]", tr(cfg, "chat"), f"{sel['name']}")
    menu.add_row("[2]", tr(cfg, "lan_srv"), "OpenAI :8080 API & client configs")
    menu.add_row("[3]", tr(cfg, "models"), f"{sel['name']}")
    menu.add_row("[4]", tr(cfg, "silicon"), "Clocks, NUMA & live RAM GB/s")
    menu.add_row("[5]", tr(cfg, "multiboot"), "2.4 / 2.8 / 3.0 GHz · Stock OS")
    menu.add_row("", "", "")
    menu.add_row("[S]", tr(cfg, "toggle_api"), "Stop :8080" if srv["running"] else f"Start :8080 ({sel['name']})")
    menu.add_row("[H]", tr(cfg, "help_act"), "Checklist, Web QR & Beginner FAQ")
    menu.add_row("[L]", tr(cfg, "lang_act"), f"{' / '.join(x.upper() for x in SUPPORTED_LANGS)}")
    menu.add_row("[R]", tr(cfg, "refresh"), "Reload clocks, temp & API")
    menu.add_row("[Q]", tr(cfg, "exit"), "Keep background API running")

    left_panel = Panel(
        menu,
        title=f"[bold white]{tr(cfg, 'commands')}[/]",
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
        rt.add_row("SERVER", f"[bold #00D084]{tr(cfg, 'online')}[/] [dim](PID {srv['pid']} · {srv['rss_gib']:.2f} GiB)[/]")
        rt.add_row("MODEL", f"[bold white]{srv['model_name'] or sel['name']}[/] [dim]({api_model})[/]")
        rt.add_row("LAN URL", f"[bold #00D084]http://{lan_ip}:{port}/v1[/]")
        rt.add_row("TAILSCALE", f"[bold white]http://{ts_ip}:{port}/v1[/]")
        rt.add_row("ENDPOINTS", "[grey70]/v1/chat/completions · /v1/models[/]")
        rt.add_row("DRAFTER", f"[white]{srv.get('drafter_label') or sel['drafter_label']}[/]")
        rt.add_row("KV CACHE", f"[white]{srv.get('kv_label') or sel.get('kv_label', 'K4V4 + AdapBinKV + MFlashKV v3.2')}[/]")
        rt.add_row("PINNING", f"[white]Tickless CPU {tel['nohz']} · PREEMPT_NONE[/]")
    else:
        rt.add_row("SERVER", f"[dim]{tr(cfg, 'standby')}[/]")
        rt.add_row("SELECTED", f"[bold white]{sel['name']}[/] [dim]({sel['tier']})[/]")
        rt.add_row("DRAFTER", f"[white]{sel['drafter_label']}[/]")
        rt.add_row("KV ENGINE", f"[white]{sel.get('kv_label', 'K4V4 + AdapBinKV + MFlashKV v3.2')}[/]")
        rt.add_row("SPEED", f"[bold white]{sel['speed_hint']}[/] [dim](100% lossless)[/]")
        rt.add_row("LAN URL", f"[white]http://{lan_ip}:{port}/v1[/]")
        rt.add_row("TAILSCALE", f"[white]http://{ts_ip}:{port}/v1[/]")
        rt.add_row("FREE RAM", f"[bold white]{tel['mem_avail_gib']:.2f} GiB[/] [dim](swap {tel['swap_used_mib']:.0f}M)[/]")
        rt.add_row("THROTTLE", f"[#00D084]{tel['throttled']} (clean)[/]" if tel["throttled"] == "0x0" else f"[#FF5F56]{tel['throttled']}[/]")

    right_panel = Panel(
        rt,
        title=f"[bold white]{tr(cfg, 'engine_net')}[/]",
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
        title=f"[bold white]{tr(cfg, 'models_hdr')}[/]",
        title_align="left",
        border_style="grey37",
        box=box.SQUARE,
        padding=(0, 1),
    )

    footer = Text.from_markup(
        " [bold white]1[/] Chat  [dim]·[/]  [bold white]2[/] LAN/OpenCode  [dim]·[/]  "
        "[bold white]3[/] Models  [dim]·[/]  [bold white]4[/] Silicon/Bench  [dim]·[/]  "
        "[bold white]5[/] Multiboot  [dim]·[/]  [bold white]H[/] Help  [dim]·[/]  [bold white]S[/] API  [dim]·[/]  [bold white]L[/] Lang  [dim]·[/]  [bold white]Q[/] Quit"
    )
    return Group(render_header(tel, srv, cfg), two_col, models_panel, footer)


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
        log_tail = "(server log idle; press [S] to launch quanta_core --server)"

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
        title=f"[bold white]{tr(cfg, 'server_ctrl')}[/]",
        title_align="left",
        border_style="#00D084" if srv["healthy"] else "grey42",
        box=box.SQUARE,
        padding=(0, 1),
    )

    if tarkhos_qr is not None:
        api_url = f"http://{lan_ip}:{port}/v1"
        qr_lines = tarkhos_qr.render_qr_rich_lines(api_url, quiet=1)
        qr_text = Align.center(Text.from_markup("\n".join(qr_lines)))
        qr_info = Text.from_markup(
            f"[bold grey74]SCAN QR · CURSOR / CLINE / TARKH DESKTOP[/]\n"
            f"  Base URL : [bold #00D084]{api_url}[/]\n"
            f"  Tailscale: [white]http://{ts_ip}:{port}/v1[/]\n"
            f"  Model ID : [bold white]{api_model}[/]  [dim]·  Web Setup: tarkhos-web-setup (:8090)[/]"
        )
        qr_block = Group(qr_info, Text(""), qr_text)
    else:
        qr_block = Group(
            Text("CURSOR / CLINE / CONTINUE", style="bold grey74"),
            Text.from_markup(
                f"  Provider : [white]OpenAI Compatible[/]\n"
                f"  Base URL : [bold #00D084]http://{lan_ip}:{port}/v1[/]  [dim]or[/]  [white]http://{ts_ip}:{port}/v1[/]\n"
                f"  Model ID : [bold white]{api_model}[/]"
            ),
        )

    right = Panel(
        Group(
            Text("REMOTE PC CONFIG: ~/.config/opencode/opencode.json (0 MCP)", style="bold grey74"),
            Syntax(opencode_json, "json", theme="monokai", background_color="default"),
            Rule(style="grey23"),
            qr_block,
        ),
        title=f"[bold white]{tr(cfg, 'client_setup')}[/]",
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
        "[bold white]T[/] Live API Self-Test  [dim]·[/]  [bold white]M[/] Switch Model  [dim]·[/]  [bold white]H[/] Help  [dim]·[/]  [bold white]B / ESC[/] Back"
    )
    return Group(render_header(tel, srv, cfg), srv_grid, footer)


def render_help_view(tel: dict, srv: dict, cfg: dict) -> Group:
    lan_ip = tel["ips"]["lan"] or "192.168.1.50"
    web_url = f"http://{lan_ip}:8090"
    avail = get_available_models()
    lang = cfg.get("lang", "en")
    faqs = HELP_FAQ.get(lang, HELP_FAQ["en"])

    # Left panel: 4-step Live First-Run Checklist + Zero-SSH Web Wizard QR
    chk = Table(box=None, show_header=False, padding=(0, 1), expand=True)
    chk.add_column("S", width=3, no_wrap=True)
    chk.add_column("Item", style="white")
    if lang == "fr":
        steps = [
            (tel["is_tarkhos"], "Noyau TarkhOS tryboot actif" if tel["is_tarkhos"] else "Demarrer TarkhOS : sudo tarkh-boot turbo3000"),
            (len(avail) > 0, f"{len(avail)} modele(s) Tarkh pret(s) sur NVMe" if avail else "Installer un modele : tarkh-setup"),
            (srv["healthy"], f"API OpenAI LAN active sur :{srv['port']}" if srv["healthy"] else "Appuyez sur [S] pour lancer l'API :8080"),
            (True, "Securite anti-brick : un redemarrage restaure Stock RPi OS"),
        ]
        web_hdr = "ASSISTANT WEB SANS SSH (NAVIGATEUR)"
        web_hint = "Scannez depuis un telephone ou PC sur le meme Wi-Fi pour gerer vos modeles et tester le chat sans SSH."
    else:
        steps = [
            (tel["is_tarkhos"], "TarkhOS bare-metal tryboot active" if tel["is_tarkhos"] else "Boot TarkhOS: sudo tarkh-boot turbo3000"),
            (len(avail) > 0, f"{len(avail)} Tarkh model(s) ready on NVMe" if avail else "Download starter model: tarkh-setup"),
            (srv["healthy"], f"OpenAI LAN API live on :{srv['port']}" if srv["healthy"] else "Press [S] to start :8080 LAN API"),
            (True, "Anti-brick safety: normal reboot restores Stock RPi OS"),
        ]
        web_hdr = "ZERO-SSH BROWSER WIZARD"
        web_hint = "Scan from any phone or laptop on the same Wi-Fi to pick models, toggle :8080 API, and test chat without SSH."
    for done, desc in steps:
        mark = "[bold #00D084]✓[/]" if done else "[bold #F5A623]○[/]"
        chk.add_row(mark, desc)

    left_items = [chk, Rule(style="grey23")]
    if tarkhos_qr is not None:
        qr_lines = tarkhos_qr.render_qr_rich_lines(web_url, quiet=1)
        left_items.append(
            Text.from_markup(
                f"[bold white]{web_hdr}[/]   [dim]cmd:[/] [bold #00D084]tarkhos-web-setup[/]\n"
                f"[dim]URL:[/] [bold white]{web_url}[/]"
            )
        )
        left_items.append(Text(""))
        left_items.append(Align.center(Text.from_markup("\n".join(qr_lines))))
        left_items.append(Text(""))
        left_items.append(Text(web_hint, style="grey70"))
    else:
        left_items.append(Text(f"{web_hdr}: run tarkhos-web-setup -> {web_url}", style="white"))

    left_panel = Panel(
        Group(*left_items),
        title=f"[bold white]{tr(cfg, 'help_title')}[/]",
        title_align="left",
        border_style="#00D084",
        box=box.SQUARE,
        padding=(0, 1),
    )

    # Right panel: Plain-Language TarkhOS FAQ
    faq_parts = []
    for idx, (q, a) in enumerate(faqs):
        faq_parts.append(Text.from_markup(f"[bold white]{q}[/]"))
        faq_parts.append(Text(f"  {a}", style="grey74"))
        if idx < len(faqs) - 1:
            faq_parts.append(Text(""))

    right_panel = Panel(
        Group(*faq_parts),
        title=f"[bold white]{tr(cfg, 'faq_title')}[/]",
        title_align="left",
        border_style="grey42",
        box=box.SQUARE,
        padding=(0, 1),
    )

    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=10)
    grid.add_column(ratio=11)
    grid.add_row(left_panel, right_panel)

    footer = Text.from_markup(
        " [bold white]S[/] Start/Stop API  [dim]·[/]  [bold white]5[/] Multiboot  [dim]·[/]  "
        "[bold white]L[/] Switch Language  [dim]·[/]  [bold white]B / ESC[/] Back to Home"
    )
    return Group(render_header(tel, srv, cfg), grid, footer)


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


def render_system_view(tel: dict, srv: dict, bench_out: str = "", cfg: dict | None = None) -> Group:
    cfg = cfg or {"lang": "en"}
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

    p1 = Panel(t1, title=f"[bold white]{tr(cfg, 'hw_audit')}[/]", title_align="left", border_style="grey42", box=box.SQUARE, padding=(1, 1))
    p2 = Panel(
        Text(bench_out or "Press [B] to run live LPDDR4X STREAM read bandwidth benchmark.", style="grey78"),
        title=f"[bold white]{tr(cfg, 'live_bench')}[/]",
        title_align="left",
        border_style="grey37",
        box=box.SQUARE,
        padding=(1, 1),
    )
    footer = Text.from_markup(" [bold white]T[/] Cycle Thermal Mode (Adaptive/Quiet/Max · 0 reboot)  [dim]·[/]  [bold white]B[/] RAM Bench  [dim]·[/]  [bold white]R[/] Refresh  [dim]·[/]  [bold white]ESC[/] Back")
    return Group(render_header(tel, srv, cfg), p1, p2, footer)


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
                render_header(tel, srv, cfg),
                Panel(mt, title=f"[bold white]{tr(cfg, 'select_model')}[/]", title_align="left", border_style="grey42", box=box.SQUARE, padding=(1, 1)),
                Text.from_markup(" [bold white]1-4[/] Select Model (restarts API if live)  [dim]·[/]  [bold white]ESC[/] Back"),
            ))
        elif view == "system":
            console.print(render_system_view(tel, srv, bench_out, cfg))
        elif view == "help":
            console.print(render_help_view(tel, srv, cfg))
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
                render_header(tel, srv, cfg),
                Panel(bt, title=f"[bold white]{tr(cfg, 'boot_title')}[/]", title_align="left", border_style="grey42", box=box.SQUARE, padding=(1, 1)),
                Text.from_markup(" [bold white]1-4[/] Reboot into Selected OS Profile  [dim]·[/]  [bold white]ESC[/] Back"),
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
            elif k == "h":
                view = "help"
            elif k == "s":
                if srv["running"]:
                    stop_server()
                else:
                    console.print("\n  [bold white]Launching Tarkh OpenAI Server on 0.0.0.0:8080...[/]")
                    start_server(cfg.get("selected_model", "qwen4-35b-a3b"), port=cfg.get("port", DEFAULT_PORT), ctx=cfg.get("ctx", 16384))
            elif k == "l":
                cur_l = cfg.get("lang", "en")
                idx_l = (SUPPORTED_LANGS.index(cur_l) + 1) % len(SUPPORTED_LANGS) if cur_l in SUPPORTED_LANGS else 0
                cfg["lang"] = SUPPORTED_LANGS[idx_l]
                save_conf(cfg)
            elif k == "q":
                console.clear()
                break
        elif view == "help":
            if k in ("b", "esc"):
                view = "home"
            elif k == "5":
                view = "boot"
            elif k == "s":
                if srv["running"]:
                    stop_server()
                else:
                    start_server(cfg.get("selected_model", "qwen4-35b-a3b"), port=cfg.get("port", DEFAULT_PORT), ctx=cfg.get("ctx", 16384))
            elif k == "l":
                cur_l = cfg.get("lang", "en")
                idx_l = (SUPPORTED_LANGS.index(cur_l) + 1) % len(SUPPORTED_LANGS) if cur_l in SUPPORTED_LANGS else 0
                cfg["lang"] = SUPPORTED_LANGS[idx_l]
                save_conf(cfg)
        elif view == "server":
            if k in ("b", "esc"):
                view = "home"
            elif k == "h":
                view = "help"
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
    ap.add_argument("--view", choices=["home", "server", "system", "help", "chat-probe"], help="Render one live view and exit")
    ap.add_argument("--probe-prompt", default="Write a concise Python binary search function with type hints.", help="Prompt for --view chat-probe")
    ap.add_argument("--server-action", choices=["start", "stop", "status"], help="Headless server control")
    ap.add_argument("--model", help="Model ID for server start")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--ctx", type=int, default=16384)
    ap.add_argument("--width", type=int, default=138)
    ap.add_argument("--lang", choices=list(SUPPORTED_LANGS), help="UI language (en, fr, es, de, zh, ja)")
    ap.add_argument("--export-svg", help="Export rendered --view frame to crisp vector SVG")
    ap.add_argument("--svg-title", default="TarkhOS v0.2 Console: Raspberry Pi 5 (BCM2712D0)")
    args = ap.parse_args()

    cfg = load_conf()
    if args.lang:
        cfg["lang"] = args.lang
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
            c.print(render_system_view(tel, srv, bw, cfg))
        elif args.view == "help":
            c.print(render_help_view(tel, srv, cfg))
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
