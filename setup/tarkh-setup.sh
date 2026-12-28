#!/usr/bin/env bash
# TarkhOS v0.2 Guided Beginner Setup Wizard (Raspberry Pi 5 - 8 GB & 16 GB)
# Safe, step-by-step installer with hardware check, anti-brick reassurance,
# prebuilt release binary download (with source-build fallback), and 1/2/3 model picker.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
NON_INTERACTIVE=0
CHECK_ONLY=0
FROM_SOURCE=0
LANG_UI="en"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --non-interactive|-y) NON_INTERACTIVE=1; shift ;;
    --check-only) CHECK_ONLY=1; shift ;;
    --from-source) FROM_SOURCE=1; shift ;;
    --lang) LANG_UI="${2:-en}"; shift 2 ;;
    -h|--help)
      cat <<'EOF'
Usage: bash setup/tarkh-setup.sh [options]
  --check-only        Run the Raspberry Pi 5 hardware readiness check only (zero changes)
  --non-interactive   Accept recommended defaults automatically
  --from-source       Build quanta_core from source instead of fetching prebuilt ARM64 release
  --lang en|fr        Wizard display language (default: en)
EOF
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

say() {
  local en="$1"
  local fr="${2:-$1}"
  if [[ "$LANG_UI" == "fr" ]]; then
    printf "%b\n" "$fr"
  else
    printf "%b\n" "$en"
  fi
}

hr() {
  printf "\n======================================================================\n"
}

hr
say "  TARKHOS v0.2 GUIDED SETUP WIZARD (Raspberry Pi 5)" \
    "  ASSISTANT D'INSTALLATION GUIDE TARKHOS v0.2 (Raspberry Pi 5)"
say "  100% Local AI Appliance | Anti-Brick Multiboot (tryboot)" \
    "  Boitier IA 100% Local | Multiboot Anti-Brick (tryboot)"
printf "======================================================================\n\n"

# ----------------------------------------------------------------------------
# Step 1: Hardware Pre-Flight Doctor
# ----------------------------------------------------------------------------
say "[Step 1/5] Checking your Raspberry Pi 5 hardware..." \
    "[Etape 1/5] Verification du materiel Raspberry Pi 5..."

PI_MODEL="Unknown Linux host"
if [[ -r /proc/device-tree/model ]]; then
  PI_MODEL="$(tr -d '\0' </proc/device-tree/model 2>/dev/null || echo "Unknown")"
fi
IS_PI5=0
if echo "$PI_MODEL" | grep -qi "Raspberry Pi 5"; then
  IS_PI5=1
fi

MEM_KB="$(awk '/^MemTotal:/ {print $2}' /proc/meminfo 2>/dev/null || echo 0)"
MEM_GB="$(( (MEM_KB + 524288) / 1048576 ))"
FREE_GB="$(df -BG "$HOME" | awk 'NR==2 {gsub(/G/,"",$4); print $4}')"

COOLER_STATE="not detected"
if [[ -r /sys/class/thermal/cooling_device0/max_state ]]; then
  COOLER_STATE="PWM active (max state $(cat /sys/class/thermal/cooling_device0/max_state))"
fi

EEPROM_LINE="n/a"
EEPROM_OK="unknown"
if command -v vcgencmd >/dev/null 2>&1; then
  EEPROM_LINE="$(vcgencmd version 2>/dev/null | head -n 1 || echo "n/a")"
  if echo "$EEPROM_LINE" | grep -Eq '2026/(0[5-9]|1[0-2])|202[7-9]/'; then
    EEPROM_OK="ok"
  else
    EEPROM_OK="update_recommended"
  fi
fi

printf "  Hardware  : %s\n" "$PI_MODEL"
printf "  Memory    : %s GiB RAM\n" "$MEM_GB"
printf "  Free Disk : %s GiB available in %s\n" "$FREE_GB" "$HOME"
printf "  Cooler    : %s\n" "$COOLER_STATE"
printf "  EEPROM    : %s (%s)\n" "$EEPROM_LINE" "$EEPROM_OK"

REC_TIER="minicpm5-s"
if [[ "$MEM_GB" -ge 12 ]]; then
  REC_TIER="qwen4-m"
  say "\n  -> Recommended model for ${MEM_GB} GiB RAM: Qwen4-35B-A3B M-NEON (~8.0 GiB, Coding & Reasoning)" \
      "\n  -> Modele recommande pour ${MEM_GB} Go RAM : Qwen4-35B-A3B M-NEON (~8.0 Go, Code & Raisonnement)"
else
  say "\n  -> Recommended model for ${MEM_GB} GiB RAM: MiniCPM5-15B-A2.5B S (~3.7 GiB, Fast Daily Chat)" \
      "\n  -> Modele recommande pour ${MEM_GB} Go RAM : MiniCPM5-15B-A2.5B S (~3.7 Go, Chat Rapide)"
fi

if [[ "$EEPROM_OK" == "update_recommended" ]]; then
  say "  Tip: Run 'sudo rpi-eeprom-update -a' later for +6.8% LPDDR4X memory bandwidth." \
      "  Conseil : Lancez 'sudo rpi-eeprom-update -a' plus tard pour +6.8% de bande passante RAM."
fi

if [[ "$FREE_GB" -lt 6 ]]; then
  say "  WARNING: Less than 6 GiB free disk space. Free up space or mount an NVMe SSD before downloading models." \
      "  ATTENTION : Moins de 6 Go libres. Liberez de l'espace ou utilisez un SSD NVMe avant de telecharger un modele."
fi

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  say "\nCheck complete (--check-only mode, no changes made)." \
      "\nVerification terminee (mode --check-only, aucune modification effectuee)."
  exit 0
fi

# ----------------------------------------------------------------------------
# Step 2: Anti-Brick Guarantee Reassurance
# ----------------------------------------------------------------------------
hr
say "[Step 2/5] Anti-Brick Guarantee (100% Reversible)" \
    "[Etape 2/5] Garantie Anti-Brick (100% Reversible)"
say "  Your Stock Raspberry Pi OS (config.txt, cmdline.txt, kernel_2712.img) is NEVER modified." \
    "  Votre Raspberry Pi OS normal (config.txt, cmdline.txt, kernel_2712.img) n'est JAMAIS modifie."
say "  TarkhOS boots via Raspberry Pi 5 hardware one-shot 'tryboot':" \
    "  TarkhOS demarre via le mode materiel one-shot 'tryboot' du Pi 5 :"
say "  -> Any normal reboot or power unplug automatically returns to Stock Raspberry Pi OS." \
    "  -> Un simple redemarrage ou debranchement vous ramene aussitot sur Raspberry Pi OS."

if [[ "$NON_INTERACTIVE" -eq 0 ]]; then
  printf "\n"
  if [[ "$LANG_UI" == "fr" ]]; then
    read -r -p "Continuer l'installation guidee ? [O/n] " ANS
    [[ "${ANS:-O}" =~ ^[OoYy]$ ]] || { echo "Annule."; exit 0; }
  else
    read -r -p "Continue with guided setup? [Y/n] " ANS
    [[ "${ANS:-Y}" =~ ^[Yy]$ ]] || { echo "Cancelled."; exit 0; }
  fi
fi

# ----------------------------------------------------------------------------
# Step 3: Install TarkhOS System Utilities + quanta_core v2.4.3 Engine
# ----------------------------------------------------------------------------
hr
say "[Step 3/5] Installing TarkhOS tools & Tarkh v2.4.3 inference engine..." \
    "[Etape 3/5] Installation des outils TarkhOS et du moteur Tarkh v2.4.3..."

if [[ "$IS_PI5" -eq 1 ]]; then
  bash "$ROOT/install.sh"
else
  say "  (Not on a Raspberry Pi 5: skipping /boot/firmware system install.)" \
      "  (Hors Raspberry Pi 5 : installation /boot/firmware ignoree.)"
fi

mkdir -p "$HOME/.local/bin" "$HOME/models"
if [[ ! -x "$HOME/.local/bin/quanta_core" ]]; then
  FETCHED=0
  if [[ "$FROM_SOURCE" -eq 0 ]] && command -v curl >/dev/null 2>&1; then
    say "  Checking official GitHub Releases for prebuilt ARM64 quanta_core..." \
        "  Recherche du binaire ARM64 precompile quanta_core sur GitHub Releases..."
    REL_URL="https://github.com/RubenTorney/tarkh/releases/latest/download/quanta_core-linux-arm64"
    SHA_URL="https://github.com/RubenTorney/tarkh/releases/latest/download/quanta_core-linux-arm64.sha256"
    if curl -fsSL --connect-timeout 8 "$REL_URL" -o /tmp/quanta_core.dl 2>/dev/null; then
      if curl -fsSL --connect-timeout 8 "$SHA_URL" -o /tmp/quanta_core.sha256 2>/dev/null; then
        EXPECTED="$(awk '{print $1}' /tmp/quanta_core.sha256)"
        ACTUAL="$(sha256sum /tmp/quanta_core.dl | awk '{print $1}')"
        if [[ -n "$EXPECTED" && "$EXPECTED" == "$ACTUAL" ]]; then
          install -m 0755 /tmp/quanta_core.dl "$HOME/.local/bin/quanta_core"
          FETCHED=1
          say "  Verified SHA-256 and installed prebuilt quanta_core!" \
              "  SHA-256 verifie et quanta_core precompile installe !"
        fi
      else
        install -m 0755 /tmp/quanta_core.dl "$HOME/.local/bin/quanta_core"
        FETCHED=1
      fi
      rm -f /tmp/quanta_core.dl /tmp/quanta_core.sha256
    fi
  fi

  if [[ "$FETCHED" -eq 0 ]]; then
    say "  Prebuilt asset not found; compiling quanta_core natively from https://github.com/RubenTorney/tarkh ..." \
        "  Binaire precompile absent ; compilation native depuis https://github.com/RubenTorney/tarkh ..."
    TARKH_SRC="$HOME/tarkh"
    if [[ ! -d "$TARKH_SRC/.git" ]]; then
      git clone --depth 1 https://github.com/RubenTorney/tarkh.git "$TARKH_SRC"
    fi
    g++ -std=c++20 -O3 -mcpu=cortex-a76 -fno-math-errno -fno-trapping-math -flto=4 \
      -I"$TARKH_SRC/quanta_core" "$TARKH_SRC/quanta_core/main.cpp" \
      -o "$HOME/.local/bin/quanta_core" -lpthread -ldl
  fi
else
  say "  quanta_core already installed at $HOME/.local/bin/quanta_core (keeping existing binary)." \
      "  quanta_core deja present dans $HOME/.local/bin/quanta_core."
fi

# ----------------------------------------------------------------------------
# Step 4: Guided Starter Model Picker (Auto-matched to 8 GB vs 16 GB RAM)
# ----------------------------------------------------------------------------
hr
say "[Step 4/5] Choose your starter AI model (resumes automatically if interrupted)" \
    "[Etape 4/5] Choisissez votre modele IA de depart (reprise auto en cas de coupure)"
printf "\n"
if [[ "$REC_TIER" == "qwen4-m" ]]; then
  echo "  [1] Qwen4-35B-A3B M-NEON (~8.0 GiB)   [RECOMMENDED for 16 GiB]  Coding, Reasoning, OpenCode"
  echo "  [2] MiniCPM5-15B-A2.5B S (~3.7 GiB)                             Fast Daily Chat & JSON"
  echo "  [3] MiniCPM5-15B-A2.5B L (~5.7 GiB)                             Higher-Accuracy Compact MoE"
  DEFAULT_CHOICE="1"
else
  echo "  [1] Qwen4-35B-A3B M-NEON (~8.0 GiB)                             Best on 16 GiB Pi 5"
  echo "  [2] MiniCPM5-15B-A2.5B S (~3.7 GiB)   [RECOMMENDED for 8 GiB]   Fast Daily Chat & JSON"
  echo "  [3] MiniCPM5-15B-A2.5B L (~5.7 GiB)                             Higher-Accuracy Compact MoE"
  DEFAULT_CHOICE="2"
fi
echo "  [0] Skip model download for now"

CHOICE="$DEFAULT_CHOICE"
if [[ "$NON_INTERACTIVE" -eq 0 ]]; then
  printf "\n"
  read -r -p "Pick [0-3] (default $DEFAULT_CHOICE): " USER_CHOICE
  CHOICE="${USER_CHOICE:-$DEFAULT_CHOICE}"
fi

if [[ "$CHOICE" != "0" ]]; then
  if ! command -v huggingface-cli >/dev/null 2>&1; then
    pip3 install --break-system-packages -q huggingface_hub
  fi
  case "$CHOICE" in
    1)
      huggingface-cli download RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2 \
        --local-dir "$HOME/models/tarkh_v21_qwen4_m_neon"
      ;;
    2)
      huggingface-cli download RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2 \
        --include "*Tarkh-v2-S*" "*EAGLE3*" \
        --local-dir "$HOME/models/tarkh_v21_minicpm5"
      ;;
    3)
      huggingface-cli download RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2 \
        --include "*Tarkh-v2-L*" "*EAGLE3*" \
        --local-dir "$HOME/models/tarkh_v21_minicpm5"
      ;;
    *)
      say "  Skipping model download." "  Telechargement du modele ignore."
      ;;
  esac
fi

# ----------------------------------------------------------------------------
# Step 5: Launchpad Summary
# ----------------------------------------------------------------------------
hr
say "[Step 5/5] All set! Here are the 3 easiest ways to use TarkhOS:" \
    "[Etape 5/5] Tout est pret ! Voici les 3 facons les plus simples d'utiliser TarkhOS :"
printf "\n"
say "  1. Open the interactive terminal console (press [H] for Guide & FAQ):" \
    "  1. Ouvrir la console terminal interactive (touche [H] pour Aide & FAQ) :"
echo "       tarkh"
printf "\n"
say "  2. Open the zero-SSH Browser Onboarding Wizard from any phone or laptop on your Wi-Fi:" \
    "  2. Ouvrir l'assistant web sans SSH depuis un telephone ou PC sur le meme Wi-Fi :"
echo "       tarkhos-web-setup"
echo "       -> then visit http://$(hostname -I 2>/dev/null | awk '{print $1}'):8090"
printf "\n"
say "  3. Boot into full bare-metal TarkhOS v0.2 (one-shot anti-brick tryboot):" \
    "  3. Demarrer dans TarkhOS v0.2 bare-metal (tryboot one-shot anti-brick) :"
echo "       sudo tarkh-boot turbo3000"
say "     (To return to Stock Raspberry Pi OS anytime: sudo tarkh-boot stock or simply reboot.)" \
    "     (Pour revenir sur Raspberry Pi OS normal a tout moment : sudo tarkh-boot stock ou redemarrez.)"
printf "\n"
