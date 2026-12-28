<p align="center">
  <img src="./assets/tarkhos_v0_hero_banner.svg" alt="TarkhOS v0.2 : OS d'inférence bare-metal pour Tarkh v2.4.3 sur Raspberry Pi 5" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/RubenTorney/tarkh"><img src="https://img.shields.io/badge/Moteur_IA-Tarkh_v2.4.3-111111?style=for-the-badge&logo=github&logoColor=white" alt="Tarkh v2.4.3" /></a>
  <a href="https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2"><img src="https://img.shields.io/badge/Quants-Qwen4--35B_Tarkh_Mobile_v2-18181B?style=for-the-badge&logo=huggingface&logoColor=white" alt="Quants Qwen4-35B" /></a>
  <a href="https://github.com/RubenTorney/kurhah-v2"><img src="https://img.shields.io/badge/Multi--GPU-Kurhah_v2-27272A?style=for-the-badge&logo=github&logoColor=white" alt="Kurhah v2" /></a>
  <a href="#benchmarks--qualité-05k-à-256k"><img src="https://img.shields.io/badge/Qwen4--35B_Pi_5-31.9_tok/s_(34.4_pic)_|_256K_10.5_JSON-2D6A4F?style=for-the-badge" alt="31.9 tok/s" /></a>
</p>

<p align="center">
  <a href="https://buymeacoffee.com/rubentorneo" target="_blank"><img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-Soutenir%20TarkhOS-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=111111" alt="Buy Me a Coffee" /></a>
</p>

*Read in English: [README.md](./README.md)*

# TarkhOS v0.2 : OS d'inférence minimaliste pour Raspberry Pi 5

> **Par [Ruben Torney](https://rubentorney.com)** · Conçu pour transformer [**`Tarkh v2.4.3`**](https://github.com/RubenTorney/tarkh) et les [**quants `Tarkh v2`**](https://huggingface.co/RTorney) en boîtier IA bare-metal sur Raspberry Pi 5, exécutant **`Qwen4-35B-A3B` (`7.96 GiB`)** jusqu'à **`31.92 tok/s` soutenus (`34.36 tok/s` en pic)** de **`0.5K` à `256K` de contexte** (JSON API `256K` **`10.53 tok/s`, `+32.3%`** vs TarkhOS v0.1), **`MiniCPM5-15B-A2.5B`** jusqu'à **`32.58 tok/s` (`pic 35.79`, `pp 60.52`)** et **`Inkling-2-Mini`** à **`27.84 pp / 12.21 tg`** avec **`0` swap**, **`throttled=0x0`** sur 12/12 paliers et une **parité SHA-256 100% bit-exacte**.

---

## Nouveautés de TarkhOS v0.2 (`Tarkh v2.4.3`)

- **`K4V4 + Adaptive BinKV-Q4 + MFlashKV-Edge v3.2 Elastic` + Pool RAM Auto-Dimensionné Zéro Écriture SSD par défaut** : Câblés automatiquement dans `tarkhos-console` pour `Qwen4-35B-A3B` et `MiniCPM5-15B-A2.5B`, réduisant la RAM KV courte de **`-28.1%` à `-28.3%`** (`50.6 MiB` Qwen4, `71.8 MiB` MiniCPM5) et propulsant **`Qwen4 256K JSON API` à `10.49-10.53 tok/s` (`+30.6%` vs Stock v2.4.3, `+32.3%` vs v0.1)** avec **`3/3` aiguilles exactes et SHA-256 identique**. Vérifié en live sur Pi 5 `16 Go` : **`0.0 MiB` écrit sur SSD/SD** jusqu'à **`64K` (`Qwen4`, contre `560.8 MiB` en `v2.4.1`, `-100%` d'usure SSD !)**, **`32K` (`MiniCPM5`)** et **`16K` (`Inkling-2`)**, et **`-51%` à `-85.8%`** d'écritures en moins à `32K-128K`, tout en gardant les Pi 5 `8 Go` strictement sobres (`~60-112 MiB`).
- **Coordination `PowerGovernor` Mode 8 sans conflit** : `quanta_core v2.4.3` détecte automatiquement `/run/tarkhos/thermal_status.json` afin de laisser `tarkhos-thermd` piloter la fréquence (`sleep=0.0ms`, `shed=0` en charge normale) tout en gardant un filet de sécurité à `79.3 C` sur les prefills longs de plusieurs minutes.
- **Console IA suisse monochrome en 6 langues (`en, fr, es, de, zh, ja`) + `[H]` Guide/FAQ & QR Codes terminal** : Touche `[L]` à chaud, touche `[H]` pour la checklist de démarrage et la FAQ anti-brick, et QR codes scannables directement dans `[2] Serveur LAN / OpenCode` et `[H] Guide & FAQ`.
- **Installateur guidé débutant (`tarkh-setup`) & Assistant Web sans SSH (`tarkhos-web-setup` sur `:8090`)** : Lancez `bash setup/tarkh-setup.sh` pour vérifier automatiquement votre Pi 5 (8 Go / 16 Go), installer le moteur et choisir votre modèle (1/2/3), ou lancez `tarkhos-web-setup` pour tout piloter depuis un navigateur sur le même Wi-Fi.

---

## Pourquoi TarkhOS ?

Un Raspberry Pi OS classique démarre 60+ services en arrière-plan, un bureau graphique, des ticks noyau préemptifs, du swap/zram et un bus interne plafonné à `910 MHz`, ce qui fait perdre **20% à 44% de débit réel** et déclenche plus de `9 000` fautes de pages majeures sur un MoE de 35 milliards de paramètres.

**TarkhOS v0.2** est un environnement **multiboot matériel anti-brick (`tryboot`)** dédié à l'inférence locale sur **Raspberry Pi 5 (`BCM2712D0`, `8 Go` & `16 Go`, Active Cooler)** qui s'appuie directement sur le moteur **`Tarkh v2.4.3`** (`quanta_core`) et ses quants sans pruning :

1. **Noyau bare-metal dédié (`6.18-tarkhos+`)** : `PREEMPT_NONE`, `NO_HZ_FULL=1-3` (cœurs d'inférence 100% sans tick noyau), `RCU_NOCB_CPU=1-3`, `irqaffinity=0`, pages `16 KiB` entrelacées (`numa=fake=8`), zéro DRM/audio/Wi-Fi/Bluetooth. Résultat : **11 services / 150 tâches** (contre 60+ / 1 111), **`15.68 GiB` libres au boot (`+4.5 GiB`, `0` swap)** et **`-91.4%` de changements de contexte**.
2. **Déverrouillage silicium & bus RAM (`16.49 GB/s`, `96.6%` du mur physique LPDDR4X)** : associe l'EEPROM officielle `2026-05` (firmware SDRAM `4.72` + rafraîchissement arrière-plan) à `gpu_freq=1000` (`core_freq 910 → 1000 MHz`), pulvérisant la limite connue de `14.1 GB/s`.
3. **OC Intelligent sans reboot (`Smart OC v2`, `tarkhos-thermd`)** : démon C temps réel (`1.5 MiB` RSS, épinglé sur `CPU 0`, boucle `20 Hz`) calibré sur les vraies mesures PMIC (`vcgencmd pmic_read_adc`) :
   - **`IDLE_COOL`** : `1500 MHz @ 0.751V` (`-60%` de puissance idle) dès `1.5 s` d'inactivité pour refroidir vite vers `~50 °C` entre les prompts.
   - **`TURBO_BURST`** : snap instantané (`< 50 ms`) à **`3000 MHz / core 1000 MHz`** dès l'arrivée d'une requête.
   - **`SMART_CRUISE`** : contrôleur PD prédictif (`T_pred = T_ema + 1.2 · dT/dt`) sur l'échelle PMIC optimale (sautant le plateau inefficace `2900 MHz @ 1.003V`) maintenant la température strictement **`<= 79.0 °C`** (**zéro throttle firmware, zéro falaise `85 °C → 1500 MHz`**, changement de profil `smart / quiet / max` **à chaud sans reboot**).
4. **Console IA suisse monochrome (`tarkh`)** : chat streaming temps réel (`TTFT / tok/s / °C`) + serveur **OpenAI `:8080` LAN & Tailscale** en 1 touche avec configurations prêtes à copier pour **OpenCode (0-MCP)**, Cursor, Cline et Continue depuis n'importe quel autre PC du réseau.
5. **Multiboot anti-brick (`tryboot`)** : ton Raspberry Pi OS d'origine (`config.txt`, `cmdline.txt`, `kernel_2712.img`) n'est **jamais modifié**. Un simple redémarrage ou une coupure de courant te ramène automatiquement sur ton OS classique.

---

## S'appuie sur `Tarkh v2.4.3` & mes quants Hugging Face

- **Moteur d'inférence** : [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh) (`quanta_core v2.4.3`, décodage spéculatif lossless `DFlash-2` / `EAGLE-3` / `SAM`, `K4V4 + Adaptive BinKV-Q4 + MFlashKV-Edge v3.2 Elastic` jusqu'à `256K` contexte)
- **Quants `Tarkh v2` (`0%` pruning, vocabulaire complet exact)** :
  - [**`RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2) : `v2.1-M` (`7.96 GiB`, `94.8%` BF16, **`16/16 = 100%` Tool-Calling**) & `v2.1-L` (`11.33 GiB`, `98.0%` BF16, `83.0%` GSM8K, `72.6%` HumanEval)
  - [**`RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2) : `v2.1-S` (`3.66 GiB`) & `v2.1-L` (`5.65 GiB`, `96.8%` BF16)
  - [**`RTorney/Inkling-2-Mini-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/Inkling-2-Mini-Tarkh-Mobile-v2) : `v2.1-S` (`5.79 GiB`) & `v2.1-L` (`9.36 GiB`, `98.8%` BF16)

---

## Benchmarks & Qualité (`0.5K` à `256K`)

<p align="center">
  <img src="./assets/tarkhos_v0_qwen4_context_scaling.svg" alt="Courbe 0.5K à 256K Qwen4-35B sur TarkhOS v0" width="100%" />
</p>

<p align="center">
  <img src="./assets/tarkhos_v0_os_vs_silicon_gains.svg" alt="Gains isolés OS pur vs TarkhOS complet" width="100%" />
</p>

<p align="center">
  <img src="./assets/tarkhos_v0_smart_oc_pmic_curve.svg" alt="Courbe PMIC BCM2712D0 et Smart OC v2" width="100%" />
</p>

### Synthèse rapide (Stock RPi OS `2.40 GHz` vs `TarkhOS v0.2 + Smart OC v2 + Tarkh v2.4.3`)

| Scénario (`100%` SHA-256 bit-exact) | Stock RPi OS `2.40G` | **`TarkhOS v0.2 + Tarkh v2.4.3`** | Gain réel |
|---|---:|---:|---:|
| **Bande passante RAM (1T / 3T)** | `13.80` / `12.35 GB/s` | **`16.49` / `13.83 GB/s`** | **`+19.5%` (96.6% du plafond physique)** |
| **`Qwen4-35B` Code-Edit `0.5K` (`50.6M` KV)** | `25.31 t/s` (`pp 31.21`) | **`31.92 t/s` (pic `34.36`) \| `pp 40.76`** | **`+26.1% tg` \| `+30.6% pp` \| `75.2 C`** |
| **`Qwen4-35B` Code-Edit `16K-32K`** | `22.35-24.82 t/s` | **`27.10-27.69 t/s` (pics `31.0-31.7`)** | **`+11.6%` à `+21.3%` \| `-16%` à `-19%` KV** |
| **`Qwen4-35B` Code-Edit `64K-256K`** | `17.62-23.18 t/s` | **`19.46-24.66 t/s` (pic `23.04` @ 256K)** | **`+6.4%` à `+10.4%` \| `<= 78.5 C` (`Throt=0x0`)** |
| **`Qwen4-35B` JSON API `256K`** | `6.68 t/s` *(v0.1 : `7.96`)* | **`10.53 t/s` (pic `17.47`) \| `pp 29.24`** | **`+57.6%` vs Stock (`+32.3%` vs v0.1 !)** |
| **`MiniCPM5-15B-S` `0.5K` / `4.6K` / `32K`** | `26.57` / `8.68` / `10.62 t/s` | **`30.17` (`32.58` CoPrune) / `9.92` (`3/3`) / `12.94 t/s`** | **`+13.5%` à `+21.8%` \| `-28.1%` KV (`71.8M`)** |
| **`Inkling-2-Mini-S` `0.5K` / `16K`** | `22.12 pp / 11.00 tg` · `9.16 tg` | **`27.84 pp / 12.21 tg` · `10.03 tg`** | **`+25.9% pp` \| `+11.0% tg` \| `3/3` exact** |
| **RAM utilisée (`0.5K -> 256K`)** | Swap saturé | **`8.36 -> 8.62 GiB` (`>= 12.14 GiB` libres)** | **`0.0 MiB` swap · `Throt=0x0` 12/12** |

---

## Captures en direct de la console TarkhOS v0.2 (6 langues)

| Tableau de bord (FR) | Serveur LAN / OpenCode (`:8080`) |
|---|---|
| ![Console FR](./assets/i18n/console_home_fr.png) | ![Serveur LAN](./assets/console_02_lan_opencode_server.png) |

| Chat en direct (`Qwen4-35B-A3B`) | Audit Silicium & Bench RAM live |
|---|---|
| ![Chat Qwen4](./assets/console_03_live_chat_qwen4.png) | ![Bench Silicium](./assets/console_04_silicon_bench.png) |

| `[H]` Checklist de démarrage, FAQ & QR Web (`FR`) | Assistant Web sans SSH (`:8090` en direct sur Pi 5) |
|---|---|
| ![Guide & FAQ FR](./assets/i18n/console_help_fr.png) | ![Assistant Web FR](./assets/i18n/tarkhos_web_setup_fr.png) |

| English (`en`) | Español (`es`) | Deutsch (`de`) | 简体中文 (`zh`) | 日本語 (`ja`) |
|---|---|---|---|---|
| ![EN](./assets/i18n/console_home_en.png) | ![ES](./assets/i18n/console_home_es.png) | ![DE](./assets/i18n/console_home_de.png) | ![ZH](./assets/i18n/console_home_zh.png) | ![JA](./assets/i18n/console_home_ja.png) |

---

## Installation rapide (5 minutes, zéro risque)

```bash
# 1. Mettre à jour l'EEPROM Raspberry Pi 5 (>= 2026-05, SDRAM fw 4.72)
sudo rpi-eeprom-update -a && sudo reboot

# 2. Cloner TarkhOS v0.2 et lancer l'assistant guidé débutant (ou bash install.sh)
git clone https://github.com/RubenTorney/tarkhos.git
cd tarkhos
bash setup/tarkh-setup.sh --lang fr

# 3. Compiler le noyau dédié (~18 min nativement sur le Pi 5 ; ne touche jamais kernel_2712.img)
bash kernel/build_kernel.sh

# 4. Booter en TarkhOS (tryboot matériel one-shot : un reboot normal revient sur Stock RPi OS !)
sudo tarkh-boot turbo3000

# 5. Lancer la console IA ([H] Guide & FAQ, [2] QR LAN), l'assistant web (:8090) ou Smart OC (0 reboot)
tarkh
tarkhos-web-setup
tarkh-thermal [smart|quiet|max|status]
```

## Documentation complète
- [Guide d'installation complet, EEPROM & Multiboot `tryboot`](./docs/INSTALL-TRYBOOT.md)
- [OC Intelligent sans reboot (`Smart OC v2`), monitoring RAM/CPU & thermique](./docs/SMART-OC-THERMAL.md)
- [Benchmarks complets (vitesse `0.5K→256K`, RAM, température & qualité modèles)](./docs/BENCHMARKS-AND-QUALITY.md)
- [Architecture Silicium BCM2712D0, PMU Cortex-A76 & impasses mesurées](./docs/SILICON-ARCHITECTURE.md)
