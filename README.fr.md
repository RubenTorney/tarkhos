<p align="center">
  <img src="./assets/tarkhos_v0_hero_banner.svg" alt="TarkhOS v0 — OS d'inférence bare-metal pour Tarkh v2.2 sur Raspberry Pi 5" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/RubenTorney/tarkh"><img src="https://img.shields.io/badge/Moteur_IA-Tarkh_v2.2-111111?style=for-the-badge&logo=github&logoColor=white" alt="Tarkh v2.2" /></a>
  <a href="https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2"><img src="https://img.shields.io/badge/Quants-Qwen4--35B_Tarkh_Mobile_v2-18181B?style=for-the-badge&logo=huggingface&logoColor=white" alt="Quants Qwen4-35B" /></a>
  <a href="https://github.com/RubenTorney/kurhah-v2"><img src="https://img.shields.io/badge/Multi--GPU-Kurhah_v2-27272A?style=for-the-badge" alt="Kurhah v2" /></a>
  <a href="#benchmarks--qualité-05k-à-256k"><img src="https://img.shields.io/badge/Qwen4--35B_Pi_5-32.3_tok/s_(34.6_pic)-2D6A4F?style=for-the-badge" alt="32.3 tok/s" /></a>
</p>

*Read in English: [README.md](./README.md)*

# TarkhOS v0 — OS d'inférence minimaliste pour Raspberry Pi 5

> **Par [Ruben Torney](https://rubentorney.com)** · Conçu pour transformer [**`Tarkh v2.2`**](https://github.com/RubenTorney/tarkh) et les [**quants `Tarkh v2`**](https://huggingface.co/RTorney) en boîtier IA bare-metal sur Raspberry Pi 5 — poussant **`Qwen4-35B-A3B` (`7.96 GiB`)** jusqu'à **`32.32 tok/s` soutenus (`34.60 tok/s` en pic)** de **`0.5K` à `256K` de contexte** avec **`0` swap**, **`<= 79.0 °C` max** et une **parité SHA-256 100% bit-exacte**.

---

## Pourquoi TarkhOS ?

Un Raspberry Pi OS classique démarre 60+ services en arrière-plan, un bureau graphique, des ticks noyau préemptifs, du swap/zram et un bus interne plafonné à `910 MHz` — ce qui fait perdre **20% à 44% de débit réel** et déclenche plus de `9 000` fautes de pages majeures sur un MoE de 35 milliards de paramètres.

**TarkhOS v0** est un environnement **multiboot matériel anti-brick (`tryboot`)** dédié à l'inférence locale sur **Raspberry Pi 5 (`BCM2712D0`, `16 Go`, Active Cooler)** qui s'appuie directement sur le moteur **`Tarkh v2.2`** (`quanta_core`) et ses quants sans pruning :

1. **Noyau bare-metal dédié (`6.18-tarkhos+`)** : `PREEMPT_NONE`, `NO_HZ_FULL=1-3` (cœurs d'inférence 100% sans tick noyau), `RCU_NOCB_CPU=1-3`, `irqaffinity=0`, pages `16 KiB` entrelacées (`numa=fake=8`), zéro DRM/audio/Wi-Fi/Bluetooth. Résultat : **11 services / 150 tâches** (contre 60+ / 1 111), **`15.68 GiB` libres au boot (`+4.5 GiB`, `0` swap)** et **`-91.4%` de changements de contexte**.
2. **Déverrouillage silicium & bus RAM (`16.49 GB/s` — `96.6%` du mur physique LPDDR4X)** : associe l'EEPROM officielle `2026-05` (firmware SDRAM `4.72` + rafraîchissement arrière-plan) à `gpu_freq=1000` (`core_freq 910 → 1000 MHz`), pulvérisant la limite connue de `14.1 GB/s`.
3. **OC Intelligent sans reboot (`Smart OC v2` — `tarkhos-thermd`)** : démon C temps réel (`1.5 MiB` RSS, épinglé sur `CPU 0`, boucle `20 Hz`) calibré sur les vraies mesures PMIC (`vcgencmd pmic_read_adc`) :
   - **`IDLE_COOL`** : `1500 MHz @ 0.751V` (`-60%` de puissance idle) dès `1.5 s` d'inactivité pour refroidir vite vers `~50 °C` entre les prompts.
   - **`TURBO_BURST`** : snap instantané (`< 50 ms`) à **`3000 MHz / core 1000 MHz`** dès l'arrivée d'une requête.
   - **`SMART_CRUISE`** : contrôleur PD prédictif (`T_pred = T_ema + 1.2 · dT/dt`) sur l'échelle PMIC optimale (sautant le plateau inefficace `2900 MHz @ 1.003V`) maintenant la température strictement **`<= 79.0 °C`** (**zéro throttle firmware, zéro falaise `85 °C → 1500 MHz`**, changement de profil `smart / quiet / max` **à chaud sans reboot**).
4. **Console IA suisse monochrome (`tarkh`)** : chat streaming temps réel (`TTFT / tok/s / °C`) + serveur **OpenAI `:8080` LAN & Tailscale** en 1 touche avec configurations prêtes à copier pour **OpenCode (0-MCP)**, Cursor, Cline et Continue depuis n'importe quel autre PC du réseau.
5. **Multiboot anti-brick (`tryboot`)** : ton Raspberry Pi OS d'origine (`config.txt`, `cmdline.txt`, `kernel_2712.img`) n'est **jamais modifié**. Un simple redémarrage ou une coupure de courant te ramène automatiquement sur ton OS classique.

---

## S'appuie sur `Tarkh v2.2` & mes quants Hugging Face

- **Moteur d'inférence** : [**`RubenTorney/tarkh`**](https://github.com/RubenTorney/tarkh) (`quanta_core v2.2`, décodage spéculatif lossless `DFlash-2` / `EAGLE-3` / `SAM`, `MFlashKV-Edge v2` jusqu'à `256K` contexte)
- **Quants `Tarkh v2` (`0%` pruning, vocabulaire complet exact)** :
  - [**`RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/Qwen4-35B-A3B-Tarkh-Mobile-v2) — `v2.1-M` (`7.96 GiB`, `94.8%` BF16, **`16/16 = 100%` Tool-Calling**) & `v2.1-L` (`11.33 GiB`, `98.0%` BF16, `83.0%` GSM8K, `72.6%` HumanEval)
  - [**`RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/MiniCPM5-15B-A2.5B-Tarkh-Mobile-v2) — `v2.1-S` (`3.66 GiB`) & `v2.1-L` (`5.65 GiB`, `96.8%` BF16)
  - [**`RTorney/Inkling-2-Mini-Tarkh-Mobile-v2`**](https://huggingface.co/RTorney/Inkling-2-Mini-Tarkh-Mobile-v2) — `v2.1-S` (`5.79 GiB`) & `v2.1-L` (`9.36 GiB`, `98.8%` BF16)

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

### Synthèse rapide (Stock RPi OS `2.40 GHz` vs `TarkhOS v0 + Smart OC v2`)

| Scénario (`Qwen4-35B` `7.96 GiB` · `100%` SHA-256 bit-exact) | Stock RPi OS `2.40G` | **`TarkhOS v0 + Smart OC v2`** | Gain réel |
|---|---:|---:|---:|
| **Bande passante RAM (1T / 3T)** | `13.80` / `12.35 GB/s` | **`16.49` / `13.78 GB/s`** | **`+19.5%` (96.6% du plafond physique)** |
| **Code-Edit `0.5K` (`65M` KV)** | `23.03 t/s` (`pp 28.96`) | **`32.32 t/s` (pic `34.60`) \| `pp 41.94`** | **`+40.3% tg` \| `+44.8% pp` \| `75.2 °C`** |
| **Code-Edit `16K–32K`** | `22.35–24.44 t/s` | **`26.96–28.97 t/s` (pics `31–33`)** | **`+18.5%` à `+20.6%` \| `77.9–78.5 °C`** |
| **Code-Edit `64K–256K`** | `17.62–22.57 t/s` | **`19.46–24.93 t/s`** | **`+10.4%` à `+11.3%` \| `<= 79.0 °C`** |
| **JSON API `16K–128K`** | `8.22–10.84 t/s` | **`11.83–14.09 t/s`** | **`+24.5%` à `+43.9%` (`0` falaise `1500M` !)** |
| **RAM utilisée (`0.5K → 256K`)** | Swap 2 Go saturé | **`8.38 → 8.64 GiB` (`>= 12.1 GiB` libres)** | **`0.0 MiB` swap · `0` page fault** |

---

## Installation rapide (5 minutes, zéro risque)

```bash
# 1. Mettre à jour l'EEPROM Raspberry Pi 5 (>= 2026-05, SDRAM fw 4.72)
sudo rpi-eeprom-update -a && sudo reboot

# 2. Cloner TarkhOS v0 et lancer l'installateur anti-brick
git clone https://github.com/RubenTorney/tarkhos.git
cd tarkhos
bash install.sh

# 3. Compiler le noyau dédié (~18 min nativement sur le Pi 5 ; ne touche jamais kernel_2712.img)
bash kernel/build_kernel.sh

# 4. Booter en TarkhOS (tryboot matériel one-shot : un reboot normal revient sur Stock RPi OS !)
sudo tarkh-boot turbo3000

# 5. Lancer la console IA ou piloter l'OC intelligent à chaud (zéro reboot)
tarkh
tarkh-thermal [smart|quiet|max|status]
```

## Documentation complète
- [Guide d'installation complet, EEPROM & Multiboot `tryboot`](./docs/INSTALL-TRYBOOT.md)
- [OC Intelligent sans reboot (`Smart OC v2`), monitoring RAM/CPU & thermique](./docs/SMART-OC-THERMAL.md)
- [Benchmarks complets (vitesse `0.5K→256K`, RAM, température & qualité modèles)](./docs/BENCHMARKS-AND-QUALITY.md)
- [Architecture Silicium BCM2712D0, PMU Cortex-A76 & impasses mesurées](./docs/SILICON-ARCHITECTURE.md)
