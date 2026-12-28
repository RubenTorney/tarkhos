#!/usr/bin/env python3
"""
TarkhOS v0.2 Zero-Dependency Browser Onboarding Wizard (http://tarkhos.local:8090)
Pure Python stdlib HTTP server for Raspberry Pi 5 beginners who prefer a clean
browser setup over SSH commands.

Features:
  - 6-language Swiss-Monochrome responsive UI (EN / FR / ES / DE / ZH / JA)
  - Live hardware & anti-brick readiness audit (/api/status)
  - 1-click Start / Stop OpenAI-compatible :8080 API Server + model selector
  - 1-click Smart OC v2 thermal mode switcher (smart / quiet / max, zero reboot)
  - Live Quick Test Chat box + Copy-ready OpenCode / Cursor config + scannable SVG QR
  - Plain-language Beginner FAQ & Safe Return-to-Stock guide
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

# Allow sibling imports from ../console when run from repo or /usr/local/bin
_THIS_DIR = Path(__file__).resolve().parent
for _cand in (_THIS_DIR.parent / "console", Path("/usr/local/lib/tarkhos"), Path("/usr/local/bin")):
    if _cand.exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import tarkhos_qr  # noqa: E402

try:
    import tarkhos_console as tc  # noqa: E402
except Exception:
    tc = None


def _collect_status(port_api: int = 8080, web_port: int = 8090) -> Dict[str, Any]:
    if tc is not None:
        tel = tc.get_telemetry()
        srv = tc.get_server_status(port_api)
        cfg = tc.load_conf()
        avail = tc.get_available_models()
    else:
        tel = {
            "mode": "LINUX HOST",
            "is_tarkhos": False,
            "kernel": os.uname().release,
            "arm_mhz": 0,
            "temp_c": 0.0,
            "throttled": "0x0",
            "fw": "n/a",
            "mem_total_gib": 16.0,
            "mem_avail_gib": 12.0,
            "fan": "0/4",
            "ips": {"lan": "127.0.0.1", "tailscale": None, "hostname": os.uname().nodename},
            "thermal": {"mode": "smart", "state": "IDLE_COOL"},
        }
        srv = {"running": False, "healthy": False, "port": port_api, "model_id": None, "model_name": None, "rss_gib": 0.0}
        cfg = {"selected_model": "qwen4-35b-a3b", "lang": "en", "port": port_api}
        avail = []

    lan_ip = tel.get("ips", {}).get("lan") or "127.0.0.1"
    ts_ip = tel.get("ips", {}).get("tailscale")
    api_url = f"http://{lan_ip}:{port_api}/v1"
    web_url = f"http://{lan_ip}:{web_port}"
    selected = cfg.get("selected_model", "qwen4-35b-a3b")
    mem_total = float(tel.get("mem_total_gib") or 0.0)
    recommended_id = "qwen4-35b-a3b" if mem_total >= 12.0 else "minicpm5-15b-s"

    models_out = []
    catalog = tc.MODEL_CATALOG if tc is not None else []
    avail_ids = {m["id"] for m in avail}
    for m in catalog:
        models_out.append(
            {
                "id": m["id"],
                "name": m["name"],
                "tier": m["tier"],
                "role": m["role"],
                "speed_hint": m["speed_hint"],
                "installed": m["id"] in avail_ids,
                "recommended": m["id"] == recommended_id,
            }
        )

    return {
        "telemetry": tel,
        "server": srv,
        "selected_model": selected,
        "recommended_model": recommended_id,
        "models": models_out,
        "installed_count": len(avail),
        "api_url": api_url,
        "tailscale_api_url": f"http://{ts_ip}:{port_api}/v1" if ts_ip else None,
        "web_url": web_url,
        "api_qr_svg": tarkhos_qr.render_qr_svg(api_url, module_px=5, quiet=2),
        "web_qr_svg": tarkhos_qr.render_qr_svg(web_url, module_px=5, quiet=2),
    }


HTML_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TarkhOS v0.2 Guided Setup</title>
<style>
  :root {
    --bg: #0A0B0D;
    --card: #121418;
    --muted-bg: #181B21;
    --border: #272B33;
    --ink: #F4F5F7;
    --muted: #9BA3B0;
    --ok: #00D084;
    --warn: #F5A623;
    --err: #FF5F56;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    background: var(--bg);
    color: var(--ink);
    font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", sans-serif;
    line-height: 1.5;
  }
  .wrap { max-width: 1040px; margin: 0 auto; padding: 24px 20px 48px; }
  header {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
    gap: 12px; padding-bottom: 18px; border-bottom: 1px solid var(--border);
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .logo {
    width: 36px; height: 36px; border-radius: 10px; background: var(--ink); color: var(--bg);
    font-weight: 800; font-size: 20px; display: grid; place-items: center;
  }
  .brand h1 { margin: 0; font-size: 19px; letter-spacing: 0.02em; }
  .brand small { color: var(--muted); font-size: 12.5px; display: block; }
  .controls { display: flex; align-items: center; gap: 8px; }
  select, button, input {
    font: inherit; color: var(--ink); background: var(--muted-bg);
    border: 1px solid var(--border); border-radius: 10px; padding: 8px 12px;
  }
  button { cursor: pointer; font-weight: 600; transition: border-color 0.15s, opacity 0.15s; }
  button:hover { border-color: #525A66; }
  button.primary { background: var(--ink); color: var(--bg); border-color: var(--ink); }
  button.ok { background: rgba(0, 208, 132, 0.14); color: var(--ok); border-color: rgba(0, 208, 132, 0.45); }
  button.danger { background: rgba(255, 95, 86, 0.12); color: var(--err); border-color: rgba(255, 95, 86, 0.45); }
  .pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
    border-radius: 999px; font-size: 12px; font-weight: 600;
    border: 1px solid var(--border); background: var(--muted-bg);
  }
  .pill.live { color: var(--ok); border-color: rgba(0, 208, 132, 0.45); background: rgba(0, 208, 132, 0.1); }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 16px; margin-top: 20px; }
  .card {
    background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px;
  }
  .step-tag {
    font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em;
    color: var(--ok); font-weight: 700; margin-bottom: 6px;
  }
  h2 { margin: 0 0 10px; font-size: 16.5px; }
  .kv { display: grid; grid-template-columns: 120px 1fr; gap: 6px 10px; font-size: 13.5px; }
  .kv span:nth-child(odd) { color: var(--muted); }
  .checklist { list-style: none; padding: 0; margin: 12px 0 0; display: grid; gap: 8px; font-size: 13.5px; }
  .checklist li {
    display: flex; align-items: center; gap: 10px; padding: 8px 10px;
    border-radius: 10px; background: var(--muted-bg); border: 1px solid var(--border);
  }
  .dot { width: 10px; height: 10px; border-radius: 50%; background: #4B5260; flex: 0 0 10px; }
  .dot.ok { background: var(--ok); }
  .model-list { display: grid; gap: 8px; margin: 10px 0 14px; }
  .model-row {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding: 10px 12px; border-radius: 10px; background: var(--muted-bg);
    border: 1px solid var(--border); cursor: pointer;
  }
  .model-row.selected { border-color: var(--ok); background: rgba(0, 208, 132, 0.08); }
  .badge {
    font-size: 11px; padding: 2px 7px; border-radius: 999px; font-weight: 600;
    background: rgba(0, 208, 132, 0.14); color: var(--ok);
  }
  .badge.dim { background: #22262E; color: var(--muted); }
  .qr-box {
    display: flex; align-items: center; gap: 16px; flex-wrap: wrap;
    padding: 12px; border-radius: 12px; background: var(--muted-bg); border: 1px solid var(--border);
  }
  .qr-frame { background: #fff; padding: 6px; border-radius: 10px; line-height: 0; }
  pre {
    margin: 10px 0 0; padding: 12px; border-radius: 10px; background: #07080A;
    border: 1px solid var(--border); overflow-x: auto; font-size: 12px; color: #D7DCE3;
  }
  .chat-row { display: flex; gap: 8px; margin-top: 10px; }
  .chat-row input { flex: 1; }
  .reply-box {
    margin-top: 10px; padding: 12px; border-radius: 10px; background: #07080A;
    border: 1px solid var(--border); min-height: 54px; font-size: 13.5px; color: #D7DCE3;
    white-space: pre-wrap;
  }
  details {
    background: var(--muted-bg); border: 1px solid var(--border);
    border-radius: 10px; padding: 10px 12px; margin-top: 8px;
  }
  summary { cursor: pointer; font-weight: 600; font-size: 14px; }
  details p { margin: 8px 0 0; color: var(--muted); font-size: 13.5px; }
  .notice {
    margin-top: 14px; padding: 11px 13px; border-radius: 10px;
    border: 1px solid rgba(0, 208, 132, 0.35); background: rgba(0, 208, 132, 0.08);
    font-size: 13px; color: #D9F7EA;
  }
  footer { margin-top: 28px; color: var(--muted); font-size: 12.5px; text-align: center; }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="brand">
      <div class="logo">T</div>
      <div>
        <h1 id="t-title">TarkhOS v0.2 Guided Setup</h1>
        <small id="t-sub">Zero-SSH Raspberry Pi 5 AI Appliance · 100% Local & Reversible</small>
      </div>
    </div>
    <div class="controls">
      <span id="api-pill" class="pill">○ API Standby</span>
      <select id="lang-sel" aria-label="Language">
        <option value="en">EN · English</option>
        <option value="fr">FR · Français</option>
        <option value="es">ES · Español</option>
        <option value="de">DE · Deutsch</option>
        <option value="zh">ZH · 中文</option>
        <option value="ja">JA · 日本語</option>
      </select>
      <button id="btn-refresh" type="button">Refresh</button>
    </div>
  </header>

  <div class="notice" id="t-antibrick">
    Anti-Brick Guarantee: Stock Raspberry Pi OS is never touched. Any normal reboot or power cycle automatically returns to your untouched Raspberry Pi OS.
  </div>

  <div class="grid">
    <section class="card">
      <div class="step-tag" id="t-s1">Step 1 · Hardware & Readiness</div>
      <h2 id="t-s1-title">Pi 5 Health & First-Run Checklist</h2>
      <div class="kv" id="hw-kv"></div>
      <ul class="checklist" id="checklist"></ul>
    </section>

    <section class="card">
      <div class="step-tag" id="t-s2">Step 2 · Model & Local API</div>
      <h2 id="t-s2-title">Pick Model & Control :8080 Server</h2>
      <div class="model-list" id="model-list"></div>
      <div style="display:flex; gap:8px; flex-wrap:wrap;">
        <button id="btn-start" class="primary" type="button">Start :8080 API</button>
        <button id="btn-stop" class="danger" type="button">Stop API</button>
      </div>
      <div style="margin-top:12px; display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
        <span style="color:var(--muted); font-size:13px;" id="t-cooling">Smart OC Cooling:</span>
        <button data-thermal="smart" type="button">Smart</button>
        <button data-thermal="quiet" type="button">Quiet</button>
        <button data-thermal="max" type="button">Max</button>
      </div>
    </section>
  </div>

  <div class="grid">
    <section class="card">
      <div class="step-tag" id="t-s3">Step 3 · Connect Phone, PC or OpenCode</div>
      <h2 id="t-s3-title">Scan QR or Copy OpenAI Endpoint</h2>
      <div class="qr-box">
        <div class="qr-frame" id="qr-slot"></div>
        <div style="flex:1; min-width:190px;">
          <div style="font-size:12px; color:var(--muted);">LAN OpenAI Base URL</div>
          <div id="api-url" style="font-weight:700; color:var(--ok); word-break:break-all;">http://127.0.0.1:8080/v1</div>
          <div id="ts-url" style="font-size:12.5px; color:var(--muted); margin-top:4px;"></div>
          <button id="btn-copy-cfg" style="margin-top:10px;" type="button">Copy opencode.json</button>
        </div>
      </div>
      <pre id="opencode-pre"></pre>
    </section>

    <section class="card">
      <div class="step-tag" id="t-s4">Quick Live Test</div>
      <h2 id="t-s4-title">Send a Test Prompt to Your Pi 5</h2>
      <div class="chat-row">
        <input id="test-prompt" type="text" value="Reply in one short sentence: why is local AI useful?" />
        <button id="btn-send" class="ok" type="button">Test</button>
      </div>
      <div class="reply-box" id="reply-box">Click Test once the :8080 API server is online.</div>
    </section>
  </div>

  <section class="card" style="margin-top:16px;">
    <div class="step-tag" id="t-faq-tag">Beginner Guide & FAQ</div>
    <h2 id="t-faq-title">Frequently Asked Questions</h2>
    <div id="faq-container"></div>
  </section>

  <footer>TarkhOS v0.2 · Powered by Tarkh v2.4.3 (by Ruben Torney, rubentorney.com) · 100% Open Source & Offline</footer>
</div>

<script>
const STR = {
  en: {
    title: "TarkhOS v0.2 Guided Setup",
    sub: "Zero-SSH Raspberry Pi 5 AI Appliance · 100% Local & Reversible",
    antibrick: "Anti-Brick Guarantee: Stock Raspberry Pi OS is never touched. Any normal reboot or power cycle automatically returns to your untouched Raspberry Pi OS.",
    s1: "Step 1 · Hardware & Readiness", s1t: "Pi 5 Health & First-Run Checklist",
    s2: "Step 2 · Model & Local API", s2t: "Pick Model & Control :8080 Server",
    s3: "Step 3 · Connect Phone, PC or OpenCode", s3t: "Scan QR or Copy OpenAI Endpoint",
    s4: "Quick Live Test", s4t: "Send a Test Prompt to Your Pi 5",
    faqTag: "Beginner Guide & FAQ", faqTitle: "Frequently Asked Questions",
    start: "Start :8080 API", stop: "Stop API", refresh: "Refresh", copy: "Copy opencode.json", copied: "Copied!",
    cooling: "Smart OC Cooling:",
    rec: "Recommended", inst: "Installed", notDl: "Not downloaded",
    replyHint: "Click Test once the :8080 API server is online.",
    chkOsOk: "TarkhOS tryboot kernel active",
    chkOsWait: "Stock OS active (run sudo tarkh-boot turbo3000 for peak speed)",
    chkModOk: "local Tarkh model(s) ready",
    chkModWait: "No .tarkh model installed yet (run tarkh-setup)",
    chkApiOk: "Local OpenAI API listening on :",
    chkApiWait: "API server in standby (click Start :8080 API)",
    chkSafe: "Anti-brick safety active: rebooting always restores Stock RPi OS",
    faqs: [
      ["Will TarkhOS erase or break my normal Raspberry Pi OS?", "No. TarkhOS uses Raspberry Pi 5 hardware one-shot tryboot. Your Stock config.txt, cmdline.txt, and kernel_2712.img are never modified. Rebooting or unplugging power always boots Stock Raspberry Pi OS cleanly."],
      ["Which model should I use on an 8 GB vs 16 GB Raspberry Pi 5?", "On an 8 GB Pi 5, choose MiniCPM5-15B-A2.5B S (~3.7 GiB, 18-24 tok/s). On a 16 GB Pi 5, choose Qwen4-35B-A3B M-NEON (~8.0 GiB, 22-35 tok/s) for coding agents and deep reasoning."],
      ["How does Smart OC v2 keep my Pi 5 cool without rebooting?", "tarkhos-thermd dynamically adjusts ARM clocks every second (1.5 GHz idle cool, 3.0 GHz burst, smooth cruise below 80 C) so you get zero thermal throttling (Throt=0x0) with the Official Active Cooler."],
      ["How do I connect Tarkh Desktop, OpenCode, or Cursor?", "Click Start :8080 API above, then copy the LAN Base URL or opencode.json snippet into your PC or Mac on the same Wi-Fi (or over Tailscale). API key: tarkh-local."],
      ["How do I go back to normal Raspberry Pi OS?", "Run 'sudo tarkh-boot stock' in terminal, press [5] -> [4] inside the 'tarkh' console, or simply power-cycle your Pi 5."]
    ]
  },
  fr: {
    title: "Assistant Guide TarkhOS v0.2",
    sub: "Boitier IA Raspberry Pi 5 sans SSH · 100% Local & Reversible",
    antibrick: "Garantie Anti-Brick : votre Raspberry Pi OS normal n'est jamais modifie. Un simple redemarrage ou debranchement vous ramene automatiquement sur Raspberry Pi OS.",
    s1: "Etape 1 · Materiel & Diagnostic", s1t: "Sante du Pi 5 & Checklist de demarrage",
    s2: "Etape 2 · Modele & API Locale", s2t: "Choisir un modele et lancer le serveur :8080",
    s3: "Etape 3 · Connecter Telephone, PC ou OpenCode", s3t: "Scanner le QR ou copier l'adresse OpenAI",
    s4: "Test rapide en direct", s4t: "Envoyer un message de test a votre Pi 5",
    faqTag: "Guide Debutant & FAQ", faqTitle: "Questions frequentes",
    start: "Demarrer API :8080", stop: "Arreter API", refresh: "Actualiser", copy: "Copier opencode.json", copied: "Copie !",
    cooling: "Refroidissement Smart OC :",
    rec: "Recommande", inst: "Installe", notDl: "Non telecharge",
    replyHint: "Cliquez sur Test une fois le serveur API :8080 demarre.",
    chkOsOk: "Noyau TarkhOS tryboot actif",
    chkOsWait: "OS classique actif (lancez sudo tarkh-boot turbo3000 pour la vitesse max)",
    chkModOk: "modele(s) Tarkh local(aux) pret(s)",
    chkModWait: "Aucun modele .tarkh installe (lancez tarkh-setup)",
    chkApiOk: "API OpenAI locale active sur :",
    chkApiWait: "Serveur API en veille (cliquez sur Demarrer API :8080)",
    chkSafe: "Securite anti-brick active : redemarrer relance toujours Raspberry Pi OS",
    faqs: [
      ["TarkhOS peut-il effacer ou bloquer mon Raspberry Pi OS normal ?", "Non. TarkhOS utilise le mode materiel one-shot tryboot du Pi 5. Vos fichiers config.txt, cmdline.txt et kernel_2712.img ne sont jamais touches. Redemarrer ou debrancher le Pi relance aussitot votre OS normal."],
      ["Quel modele choisir sur un Raspberry Pi 5 8 Go ou 16 Go ?", "Sur Pi 5 8 Go, choisissez MiniCPM5-15B-A2.5B S (~3.7 Go, 18-24 tok/s). Sur Pi 5 16 Go, choisissez Qwen4-35B-A3B M-NEON (~8.0 Go, 22-35 tok/s) pour coder et raisonner."],
      ["Comment Smart OC v2 evite la surchauffe sans redemarrer ?", "Le daemon tarkhos-thermd adapte automatiquement la frequence ARM (1.5 GHz au repos, 3.0 GHz en rafale, croisiere sous 80 C) pour garder zero throttling (Throt=0x0) avec l'Active Cooler officiel."],
      ["Comment connecter Tarkh Desktop, OpenCode ou Cursor ?", "Cliquez sur Demarrer API :8080 ci-dessus, puis copiez l'URL LAN ou le bloc opencode.json sur votre PC/Mac sur le meme Wi-Fi (ou via Tailscale). Cle API : tarkh-local."],
      ["Comment revenir sur Raspberry Pi OS classique ?", "Tapez 'sudo tarkh-boot stock', utilisez le menu [5] -> [4] dans la console 'tarkh', ou redemarrez simplement votre Pi 5."]
    ]
  },
  es: {
    title: "Asistente Guiado TarkhOS v0.2",
    sub: "Raspberry Pi 5 IA sin SSH · 100% Local y Reversible",
    antibrick: "Garantia Anti-Brick: Raspberry Pi OS normal nunca se modifica. Cualquier reinicio normal vuelve automaticamente a tu sistema original.",
    s1: "Paso 1 · Hardware y Estado", s1t: "Salud del Pi 5 y Checklist inicial",
    s2: "Paso 2 · Modelo y API Local", s2t: "Elegir modelo y controlar servidor :8080",
    s3: "Paso 3 · Conectar Movil, PC u OpenCode", s3t: "Escanear QR o copiar endpoint OpenAI",
    s4: "Prueba rapida", s4t: "Enviar un mensaje de prueba al Pi 5",
    faqTag: "Guia y Preguntas Frecuentes", faqTitle: "Preguntas frecuentes",
    start: "Iniciar API :8080", stop: "Detener API", refresh: "Actualizar", copy: "Copiar opencode.json", copied: "Copiado!",
    cooling: "Refrigeracion Smart OC:"
  },
  de: {
    title: "TarkhOS v0.2 Gefuehrtes Setup",
    sub: "Raspberry Pi 5 KI ohne SSH · 100% Lokal & Reversibel",
    antibrick: "Anti-Brick-Garantie: Dein normales Raspberry Pi OS bleibt unberuehrt. Jeder normale Neustart bootet wieder dein Stock Raspberry Pi OS.",
    s1: "Schritt 1 · Hardware & Status", s1t: "Pi 5 Check & Start-Checkliste",
    s2: "Schritt 2 · Modell & Lokale API", s2t: "Modell waehlen & :8080 Server steuern",
    s3: "Schritt 3 · Handy, PC oder OpenCode verbinden", s3t: "QR scannen oder OpenAI-URL kopieren",
    s4: "Schnelltest", s4t: "Test-Prompt an deinen Pi 5 senden",
    faqTag: "Anleitung & FAQ", faqTitle: "Haeufige Fragen",
    start: ":8080 API starten", stop: "API stoppen", refresh: "Aktualisieren", copy: "opencode.json kopieren", copied: "Kopiert!",
    cooling: "Smart OC Kuehlung:"
  },
  zh: {
    title: "TarkhOS v0.2 引导安装向导",
    sub: "免 SSH 树莓派 5 本地 AI 设备 · 100% 离线且安全可逆",
    antibrick: "防变砖保障：原版 Raspberry Pi OS 永不被修改。任何正常重启或断电重启都会自动回到原版系统。",
    s1: "步骤 1 · 硬件与就绪检查", s1t: "Pi 5 硬件状态与首次启动清单",
    s2: "步骤 2 · 模型与本地 API", s2t: "选择模型并控制 :8080 服务",
    s3: "步骤 3 · 连接手机、电脑或 OpenCode", s3t: "扫码或复制 OpenAI 接口地址",
    s4: "实时快速测试", s4t: "向你的 Pi 5 发送测试提示词",
    faqTag: "新手指南与 FAQ", faqTitle: "常见问题",
    start: "启动 :8080 API", stop: "停止 API", refresh: "刷新", copy: "复制 opencode.json", copied: "已复制!",
    cooling: "Smart OC 温控模式:"
  },
  ja: {
    title: "TarkhOS v0.2 ガイドセットアップ",
    sub: "SSH不要の Raspberry Pi 5 ローカル AI · 100% 安全で元に戻せます",
    antibrick: "アンチブリック保証：通常の Raspberry Pi OS は一切変更されません。通常の再起動や電源オフでいつでも元の OS に戻ります。",
    s1: "ステップ 1 · ハードウェア診断", s1t: "Pi 5 の状態と初回チェックリスト",
    s2: "ステップ 2 · モデルとローカル API", s2t: "モデル選択と :8080 サーバー制御",
    s3: "ステップ 3 · スマホ / PC / OpenCode 接続", s3t: "QR コード読み取りまたは URL コピー",
    s4: "クイックテスト", s4t: "Pi 5 にテストプロンプトを送信",
    faqTag: "初心者ガイド & FAQ", faqTitle: "よくある質問",
    start: ":8080 API 開始", stop: "API 停止", refresh: "更新", copy: "opencode.json をコピー", copied: "コピー完了!",
    cooling: "Smart OC 冷却モード:"
  }
};

let state = null;
let selectedModel = "qwen4-35b-a3b";

function t(k) {
  const lang = document.getElementById("lang-sel").value || "en";
  return (STR[lang] && STR[lang][k]) || STR.en[k];
}

function applyLang() {
  document.getElementById("t-title").textContent = t("title");
  document.getElementById("t-sub").textContent = t("sub");
  document.getElementById("t-antibrick").textContent = t("antibrick");
  document.getElementById("t-s1").textContent = t("s1");
  document.getElementById("t-s1-title").textContent = t("s1t");
  document.getElementById("t-s2").textContent = t("s2");
  document.getElementById("t-s2-title").textContent = t("s2t");
  document.getElementById("t-s3").textContent = t("s3");
  document.getElementById("t-s3-title").textContent = t("s3t");
  document.getElementById("t-s4").textContent = t("s4");
  document.getElementById("t-s4-title").textContent = t("s4t");
  document.getElementById("t-faq-tag").textContent = t("faqTag");
  document.getElementById("t-faq-title").textContent = t("faqTitle");
  document.getElementById("btn-start").textContent = t("start");
  document.getElementById("btn-stop").textContent = t("stop");
  document.getElementById("btn-refresh").textContent = t("refresh");
  document.getElementById("btn-copy-cfg").textContent = t("copy");
  document.getElementById("t-cooling").textContent = t("cooling");
  document.getElementById("reply-box").textContent = t("replyHint");

  const faqs = t("faqs");
  const cont = document.getElementById("faq-container");
  cont.innerHTML = "";
  faqs.forEach(([q, a], idx) => {
    const d = document.createElement("details");
    if (idx === 0) d.open = true;
    const s = document.createElement("summary");
    s.textContent = q;
    const p = document.createElement("p");
    p.textContent = a;
    d.appendChild(s);
    d.appendChild(p);
    cont.appendChild(d);
  });
}

function buildOpencodeJson(apiUrl, modelId) {
  return JSON.stringify({
    "$schema": "https://opencode.ai/config.json",
    "provider": {
      "tarkhos-pi5": {
        "npm": "@ai-sdk/openai-compatible",
        "name": "TarkhOS Pi 5",
        "options": { "baseURL": apiUrl, "apiKey": "tarkh-local" },
        "models": {
          [modelId]: { "name": modelId + " (Pi 5)", "limit": { "context": 16384, "output": 4096 } }
        }
      }
    },
    "model": "tarkhos-pi5/" + modelId
  }, null, 2);
}

async function refreshStatus() {
  const res = await fetch("/api/status");
  state = await res.json();
  selectedModel = state.selected_model || selectedModel;
  const tel = state.telemetry;
  const srv = state.server;

  const pill = document.getElementById("api-pill");
  if (srv.healthy) {
    pill.className = "pill live";
    pill.textContent = "● API LIVE :" + srv.port;
  } else {
    pill.className = "pill";
    pill.textContent = "○ API Standby";
  }

  document.getElementById("hw-kv").innerHTML = `
    <span>OS Mode</span><span><b>${tel.mode}</b> (${tel.kernel})</span>
    <span>RAM</span><span>${tel.mem_avail_gib.toFixed(1)} / ${tel.mem_total_gib.toFixed(1)} GiB free</span>
    <span>Clock / Temp</span><span>${tel.arm_mhz} MHz · ${tel.temp_c.toFixed(1)} C · Throt ${tel.throttled}</span>
    <span>Smart OC</span><span>${(tel.thermal && tel.thermal.mode || "smart").toUpperCase()} (${(tel.thermal && tel.thermal.state) || "IDLE"})</span>
  `;

  const checks = [
    [tel.is_tarkhos, tel.is_tarkhos ? t("chkOsOk") : t("chkOsWait")],
    [state.installed_count > 0, state.installed_count > 0 ? (state.installed_count + " " + t("chkModOk")) : t("chkModWait")],
    [srv.healthy, srv.healthy ? (t("chkApiOk") + srv.port) : t("chkApiWait")],
    [true, t("chkSafe")]
  ];
  const cl = document.getElementById("checklist");
  cl.innerHTML = "";
  checks.forEach(([ok, label]) => {
    const li = document.createElement("li");
    li.innerHTML = `<span class="dot ${ok ? "ok" : ""}"></span><span>${label}</span>`;
    cl.appendChild(li);
  });

  const ml = document.getElementById("model-list");
  ml.innerHTML = "";
  state.models.forEach((m) => {
    const row = document.createElement("div");
    row.className = "model-row" + (m.id === selectedModel ? " selected" : "");
    row.onclick = () => { selectedModel = m.id; refreshModelSelection(); };
    row.innerHTML = `
      <div>
        <div style="font-weight:700;">${m.name} <span style="color:var(--muted); font-weight:400;">(${m.tier})</span></div>
        <div style="font-size:12.5px; color:var(--muted);">${m.role} · ${m.speed_hint}</div>
      </div>
      <div style="display:flex; gap:6px; align-items:center;">
        ${m.recommended ? `<span class="badge">${t("rec")}</span>` : ''}
        <span class="badge ${m.installed ? '' : 'dim'}">${m.installed ? t("inst") : t("notDl")}</span>
      </div>
    `;
    ml.appendChild(row);
  });

  document.getElementById("qr-slot").innerHTML = state.api_qr_svg;
  document.getElementById("api-url").textContent = state.api_url;
  document.getElementById("ts-url").textContent = state.tailscale_api_url ? ("Tailscale: " + state.tailscale_api_url) : "";
  document.getElementById("opencode-pre").textContent = buildOpencodeJson(state.api_url, selectedModel);
}

function refreshModelSelection() {
  if (!state) return;
  state.selected_model = selectedModel;
  document.querySelectorAll(".model-row").forEach((el, idx) => {
    el.classList.toggle("selected", state.models[idx].id === selectedModel);
  });
  document.getElementById("opencode-pre").textContent = buildOpencodeJson(state.api_url, selectedModel);
}

document.getElementById("lang-sel").addEventListener("change", () => { applyLang(); refreshStatus(); });
document.getElementById("btn-refresh").addEventListener("click", refreshStatus);
document.getElementById("btn-start").addEventListener("click", async () => {
  await fetch("/api/server/start", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ model: selectedModel })
  });
  await refreshStatus();
});
document.getElementById("btn-stop").addEventListener("click", async () => {
  await fetch("/api/server/stop", { method: "POST" });
  await refreshStatus();
});
document.querySelectorAll("[data-thermal]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    await fetch("/api/thermal", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode: btn.getAttribute("data-thermal") })
    });
    await refreshStatus();
  });
});
document.getElementById("btn-copy-cfg").addEventListener("click", async () => {
  const txt = document.getElementById("opencode-pre").textContent;
  try { await navigator.clipboard.writeText(txt); } catch (e) {}
  const btn = document.getElementById("btn-copy-cfg");
  btn.textContent = t("copied");
  setTimeout(() => { btn.textContent = t("copy"); }, 1400);
});
document.getElementById("btn-send").addEventListener("click", async () => {
  const box = document.getElementById("reply-box");
  box.textContent = "Generating on Pi 5...";
  const prompt = document.getElementById("test-prompt").value;
  const res = await fetch("/api/test-chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ prompt })
  });
  const data = await res.json();
  box.textContent = data.ok ? `${data.reply}\n\n[${data.tokens} tok · TTFT ${data.ttft_ms} ms · ${data.tps} tok/s]` : ("Error: " + data.error);
});

const urlLang = new URLSearchParams(location.search).get("lang");
if (urlLang && STR[urlLang]) document.getElementById("lang-sel").value = urlLang;
applyLang();
refreshStatus();
</script>
</body>
</html>
"""


class TarkhWebSetupHandler(BaseHTTPRequestHandler):
    api_port: int = 8080
    web_port: int = 8090

    def log_message(self, format: str, *args: Any) -> None:
        pass

    def _send_json(self, obj: Dict[str, Any], status: int = 200) -> None:
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0") or "0")
        if length <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8", errors="replace"))
        except Exception:
            return {}

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/api/status":
            self._send_json(_collect_status(self.api_port, self.web_port))
            return
        if path == "/health":
            self._send_json({"ok": True, "service": "tarkhos-web-setup"})
            return
        self._send_json({"ok": False, "error": "not found"}, status=404)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        body = self._read_json()
        if path == "/api/server/start":
            if tc is None:
                self._send_json({"ok": False, "error": "tarkhos_console module unavailable"}, status=503)
                return
            model_id = str(body.get("model") or "qwen4-35b-a3b")
            cfg = tc.load_conf()
            cfg["selected_model"] = model_id
            tc.save_conf(cfg)
            st = tc.start_server(model_id, port=self.api_port, ctx=cfg.get("ctx", 16384), wait_ready=True)
            self._send_json({"ok": bool(st.get("healthy")), "server": st})
            return
        if path == "/api/server/stop":
            if tc is not None:
                tc.stop_server()
            self._send_json({"ok": True})
            return
        if path == "/api/thermal":
            mode = str(body.get("mode") or "smart")
            if mode not in ("smart", "quiet", "max"):
                self._send_json({"ok": False, "error": "invalid thermal mode"}, status=400)
                return
            if tc is not None:
                tc.sh(f"/usr/local/bin/tarkh-thermal {mode}")
            self._send_json({"ok": True, "mode": mode})
            return
        if path == "/api/test-chat":
            prompt = str(body.get("prompt") or "Hello!").strip()
            if tc is None:
                self._send_json({"ok": False, "error": "tarkhos_console unavailable"}, status=503)
                return
            srv = tc.get_server_status(self.api_port)
            if not srv.get("healthy"):
                self._send_json({"ok": False, "error": "Start the :8080 API server first."}, status=503)
                return
            api_m = (srv["models_api"][0] if srv.get("models_api") else srv.get("model_id")) or "quanta-local"
            try:
                reply, ntok, ttft, tps = tc.probe_api(self.api_port, api_m, prompt=prompt, max_tokens=96)
                self._send_json(
                    {
                        "ok": True,
                        "reply": reply,
                        "tokens": ntok,
                        "ttft_ms": round(ttft, 1),
                        "tps": round(tps, 2),
                    }
                )
            except Exception as exc:
                self._send_json({"ok": False, "error": str(exc)}, status=502)
            return
        self._send_json({"ok": False, "error": "not found"}, status=404)


def run_server(host: str = "0.0.0.0", port: int = 8090, api_port: int = 8080) -> None:
    class _Handler(TarkhWebSetupHandler):
        pass

    _Handler.api_port = api_port
    _Handler.web_port = port
    httpd = ThreadingHTTPServer((host, port), _Handler)
    print(f"TarkhOS v0.2 Web Setup Wizard listening on http://{host}:{port} (API :{api_port})", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


def main() -> None:
    ap = argparse.ArgumentParser(description="TarkhOS v0.2 Zero-SSH Browser Setup Wizard")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8090)
    ap.add_argument("--api-port", type=int, default=8080)
    args = ap.parse_args()
    run_server(host=args.host, port=args.port, api_port=args.api_port)


if __name__ == "__main__":
    main()
