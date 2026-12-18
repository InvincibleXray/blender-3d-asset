# Blender Procedural 8-Layer Reels (Scenes + Code + Starter Guide Pack)

Open-source **Blender 5.3** 3D city scenes built step-by-step from `1 Blockout` → `8 Air/Lighting` using modular Python scripts, plus the complete **AI 3D Starter Pack & Guidebook**.

- **1-Click Web Downloads:** [pdfpage.tools/3d/](https://pdfpage.tools/3d/) *(3D Scenes)* &bull; [pdfpage.tools/3d/starter-pack/](https://pdfpage.tools/3d/starter-pack/) *(Guidebook &amp; 55+ Skills Pack — zero logins or popups)*

---

## Complete AI 3D Guide & Starter Pack (`starter-pack/`)

Everything behind how these 8-layer Blender 5.3 scenes and 9:16 transformation Reels are built — packaged as **2 PDFs + 1 full skills ZIP**:

<img src="starter-pack/preview.png" alt="Antigravity x Blender 8-Layer Complete System Guide Cover" width="340" />

| Pack Item | What's Inside | Download |
|---|---|---|
| **1. Complete 3D Reels Guidebook (PDF)** (`2.02 MB • 6 Pages`) | Illustrated manual covering prerequisites, 60-second skills install, the modular `config.py` + `l01..l08` architecture, real fixes, Visual Critic (`9.0/10+`) loop, and copy-paste prompts. | [`Antigravity_3D_Reels_Complete_Guide_Book.pdf`](starter-pack/Antigravity_3D_Reels_Complete_Guide_Book.pdf?raw=1) |
| **2. Blender Skills & GitHub Repos (PDF)** (`0.29 MB • 1 Page`) | Clickable 1-page directory mapping every Blender skill module (`28` core Blender 5.3 skills, `blender-mcp`, camera cinematics, reference matching, `sculta`, `8layer-reel`, `reel-pro-playbook`) to its GitHub repo. | [`Blender_Skills_GitHub_Repos.pdf`](starter-pack/Blender_Skills_GitHub_Repos.pdf?raw=1) |
| **3. Full Pipeline & 55+ Skills Pack (ZIP)** (`7.36 MB • 1,085 Files`) | Ready-to-unzip workspace (`START_HERE.md`, `AGENTS.md`, `.agents/skills.json`, Blender & HyperFrames pipeline docs, Prompts library, IG Auto-DM guide, `34` Blender skills, `10` UI-Motion/GSAP skills, `11` HyperFrames/SFX skills, `instagram-agent-skill`). | [`antigravity-3d-reels-skills-pack.zip`](starter-pack/antigravity-3d-reels-skills-pack.zip?raw=1) |

- **Browse Full Folder:** [`starter-pack/`](starter-pack/) *(Unzip `antigravity-3d-reels-skills-pack.zip` into a new project folder and open with Antigravity, Claude Code, or Codex — `AGENTS.md` + `.agents/skills.json` auto-wire `./skills/` with zero path edits.)*

---

## 1. Golden Avenue — Sunlit Japanese Boulevard (`8 Layers`)

![Golden Avenue — Final Layer 8 Preview](golden-avenue-pro/preview.png)

- **Download Standalone Scene (1-Click, All 14 Textures Packed, `1.35 MB`):**  
  [`golden-avenue-pro_l08_packed.blend`](golden-avenue-pro/scenes/golden-avenue-pro_l08_packed.blend?raw=1)
- **Browse All 8 Stages (`l01`..`l08` `.blend`) & Python Scripts:**  
  [`golden-avenue-pro/`](golden-avenue-pro/) | [`layers/`](golden-avenue-pro/layers/) | [`config.py`](golden-avenue-pro/config.py)

---

## 2. Neon Rain Alley — Japanese Cyberpunk Night & Rain (`8 Layers`)

![Neon Rain Alley — Final Layer 8 Preview](neon-alley-pro/preview.png)

- **Download Standalone Scene (1-Click, 100% Procedural, `1.61 MB`):**  
  [`neon-alley-pro_l08.blend`](neon-alley-pro/scenes/neon-alley-pro_l08.blend?raw=1)
- **Browse All 8 Stages (`l01`..`l08` `.blend`) & Python Scripts:**  
  [`neon-alley-pro/`](neon-alley-pro/) | [`layers/`](neon-alley-pro/layers/) | [`config.py`](neon-alley-pro/config.py)

---

## 3. Brick Rain Alley — Moody Rainy Alley Transformation (`00 Blockout` → `08 Post`)

![Brick Rain Alley — Final Graded Preview](brick-rain-alley/preview.png)

- **Download Standalone Scene (1-Click, Packed Rain & Impact Map, `7.40 MB`):**  
  [`brick-rain-alley_l07.blend`](brick-rain-alley/scenes/brick-rain-alley_l07.blend?raw=1) *(Complete Cycles 3D scene through Stage 7 Rain; Stage 8 look is post-processing grade in the reel)*
- **Browse All Stages (`l00`..`l07` `.blend`) & Python Scripts:**  
  [`brick-rain-alley/`](brick-rain-alley/) | [`layers/`](brick-rain-alley/layers/) | [`config.py`](brick-rain-alley/config.py)

---

## How to Open in Blender 5.3+

1. Download any standalone `.blend` file above and double-click to open in **Blender 5.3+**.
2. Press **`Z`** → select **Material Preview** or **Rendered** (press **`Numpad 0`** for camera view).
3. To rebuild stages from Python:
   ```bash
   blender -b --factory-startup -P golden-avenue-pro/scene.py -- --layer 8 --t 24.5 --preview
   blender -b --factory-startup -P brick-rain-alley/scene.py -- --layer 6 --t 14.4 --preview
   ```
