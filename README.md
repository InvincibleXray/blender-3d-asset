# Blender 5.3 Procedural 3D Reels — Scenes, Code & AI Starter Pack

Procedural **Blender 5.3** 3D city scenes built stage-by-stage from grey blockout (`l01`) to weather, volumetrics, and lighting (`l08`), plus the complete **AI 3D Reels Beginner Guide & 55+ Skills Starter Pack**.

- **1-Click Web Vault:** [pdfpage.tools/3d/](https://pdfpage.tools/3d/) *(3D Scenes)* &bull; [pdfpage.tools/3d/starter-pack/](https://pdfpage.tools/3d/starter-pack/) *(Guidebook & 55+ Skills Pack)*
- **Instagram Reels:** [@sheru_cat_bhai](https://www.instagram.com/sheru_cat_bhai/)

Quick jump: [Starter Pack](#starter-pack--beginner-guide) &bull; [Scene Index](#procedural-3d-scenes) &bull; [Open & Rebuild](#how-to-open--rebuild-in-blender-53) &bull; [Repo Layout](#repository-structure)

---

## Starter Pack & Beginner Guide

Everything required to build an 8-stage 9:16 Blender 3D transformation Reel with Antigravity AI & Blender MCP — packaged inside [`starter-pack/`](starter-pack/):

<img src="starter-pack/preview.png" alt="Antigravity x Blender 8-Stage Beginner Guide Cover" width="320" />

| Resource | Details | Direct Download |
|---|---|---|
| **1. Beginner Guide (PDF)** (`1.52 MB • 8 Pages`) | Illustrated 8-page manual covering Antigravity + Blender MCP setup, project gallery checks, Stages `01–08` (`l01`→`l08`), 6 troubleshooting fixes, copy-paste prompts, and final pre-render QA. | [`Antigravity_3D_Reels_Beginner_Guide.pdf`](starter-pack/Antigravity_3D_Reels_Beginner_Guide.pdf?raw=1) |
| **2. Blender Skills & Repos (PDF)** (`50 KB • 1 Page`) | Clickable 1-page directory linking `Core Blender 5.3 Pack (28 skills)`, `blender-mcp`, `blender-reference-match`, `blender-camera-cinematics`, custom studio upgrades, and `sculta`. | [`Blender_Skills_GitHub_Repos.pdf`](starter-pack/Blender_Skills_GitHub_Repos.pdf?raw=1) |
| **3. Full Skills & Pipeline Pack (ZIP)** (`7.36 MB • 1,085 Files`) | Ready-to-unzip starter folder containing `START_HERE.md`, `AGENTS.md`, `.agents/skills.json`, Blender & HyperFrames pipeline docs, prompts library, IG automation guide, `34` Blender skills, `10` UI-Motion skills, and `11` HyperFrames/SFX skills. | [`antigravity-3d-reels-skills-pack.zip`](starter-pack/antigravity-3d-reels-skills-pack.zip?raw=1) |

> **Quick Setup:** Unzip `antigravity-3d-reels-skills-pack.zip` into a fresh project folder and open it in Antigravity, Claude Code, or Codex — `AGENTS.md` and `.agents/skills.json` automatically discover all local `./skills/` modules with zero manual path edits.

---

## Procedural 3D Scenes

Every standalone `.blend` opens cleanly in **Blender 5.3+** with packed external assets (zero pink missing textures). Browse each project folder for the complete `l00`/`l01` → `l07`/`l08` stage files and Python scripts.

| # | Scene | Style & Features | Standalone `.blend` Download | Full Code & Layers |
|---|---|---|---|---|
| **01** | **Golden Avenue** | Sunlit 8-layer Japanese boulevard, 14 packed sign textures | [`golden-avenue-pro_l08_packed.blend`](golden-avenue-pro/scenes/golden-avenue-pro_l08_packed.blend?raw=1) (`1.35 MB`) | [`golden-avenue-pro/`](golden-avenue-pro/) |
| **02** | **Neon Rain Alley** | 100% procedural night alley, neon signs, wet asphalt | [`neon-alley-pro_l08.blend`](neon-alley-pro/scenes/neon-alley-pro_l08.blend?raw=1) (`1.61 MB`) | [`neon-alley-pro/`](neon-alley-pro/) |
| **03** | **Brick Rain Alley** | Raycast puddles, grime shaders, packed `M07_ImpactHeights` map | [`brick-rain-alley_l07.blend`](brick-rain-alley/scenes/brick-rain-alley_l07.blend?raw=1) (`7.40 MB`) | [`brick-rain-alley/`](brick-rain-alley/) |

### 1. Golden Avenue — Sunlit Japanese Boulevard (`8 Layers`)

![Golden Avenue — Final Layer 8 Preview](golden-avenue-pro/preview.png)

- **Direct Download (`1.35 MB`, 14 Packed Textures):** [`golden-avenue-pro_l08_packed.blend`](golden-avenue-pro/scenes/golden-avenue-pro_l08_packed.blend?raw=1)
- **Scripts & Stages:** [`golden-avenue-pro/config.py`](golden-avenue-pro/config.py) &bull; [`golden-avenue-pro/scene.py`](golden-avenue-pro/scene.py) &bull; [`golden-avenue-pro/layers/`](golden-avenue-pro/layers/) (`l01_blockout.py` → `l08_air.py`) &bull; [`golden-avenue-pro/scenes/`](golden-avenue-pro/scenes/) (`l01`–`l08`)

### 2. Neon Rain Alley — Japanese Cyberpunk Night & Rain (`8 Layers`)

![Neon Rain Alley — Final Layer 8 Preview](neon-alley-pro/preview.png)

- **Direct Download (`1.61 MB`, 100% Procedural):** [`neon-alley-pro_l08.blend`](neon-alley-pro/scenes/neon-alley-pro_l08.blend?raw=1)
- **Scripts & Stages:** [`neon-alley-pro/config.py`](neon-alley-pro/config.py) &bull; [`neon-alley-pro/scene.py`](neon-alley-pro/scene.py) &bull; [`neon-alley-pro/layers/`](neon-alley-pro/layers/) (`l01_blockout.py` → `l08_air.py`) &bull; [`neon-alley-pro/scenes/`](neon-alley-pro/scenes/) (`l01`–`l08`)

### 3. Brick Rain Alley — Moody Rainy Alley Transformation (`Stage 00` → `Stage 07`)

![Brick Rain Alley — Final Graded Preview](brick-rain-alley/preview.png)

- **Direct Download (`7.40 MB`, Packed Impact Map):** [`brick-rain-alley_l07.blend`](brick-rain-alley/scenes/brick-rain-alley_l07.blend?raw=1) *(Complete Cycles 3D scene through Stage 7 Rain; Stage 8 grading is post-processing in the final reel)*
- **Scripts & Stages:** [`brick-rain-alley/config.py`](brick-rain-alley/config.py) &bull; [`brick-rain-alley/scene.py`](brick-rain-alley/scene.py) &bull; [`brick-rain-alley/layers/`](brick-rain-alley/layers/) (`l00_toy_blockout.py` → `l07_rain.py`) &bull; [`brick-rain-alley/scenes/`](brick-rain-alley/scenes/) (`l00`–`l07`)

---

## How to Open & Rebuild in Blender 5.3+

1. Download any standalone `.blend` above and open it directly in **Blender 5.3+**.
2. Press **`Z`** → choose **Material Preview** or **Rendered** (`Numpad 0` locks to the 9:16 Reel camera).
3. To regenerate a specific stage cleanly from Python:
   ```bash
   blender -b --factory-startup -P golden-avenue-pro/scene.py -- --layer 8 --t 24.5 --preview
   blender -b --factory-startup -P neon-alley-pro/scene.py -- --layer 8 --t 4.5 --preview
   blender -b --factory-startup -P brick-rain-alley/scene.py -- --layer 7 --t 18.0 --preview
   ```

---

## Repository Structure

```text
blender-3d-asset/
├── starter-pack/
│   ├── Antigravity_3D_Reels_Beginner_Guide.pdf   # 8-page visual guide (1.52 MB)
│   ├── Blender_Skills_GitHub_Repos.pdf           # Curated 1-page GitHub links (50 KB)
│   ├── antigravity-3d-reels-skills-pack.zip      # Complete 55+ skills starter archive (7.36 MB)
│   └── preview.png
├── golden-avenue-pro/                            # Reel #01 (layers/, scenes/, textures/, *.py)
├── neon-alley-pro/                               # Reel #02 (layers/, scenes/, *.py)
├── brick-rain-alley/                             # Reel #03 (layers/, scenes/, *.py)
└── LICENSE
```
