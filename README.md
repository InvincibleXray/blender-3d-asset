# Blender Procedural 8-Layer Reels (Scenes + Python Code)

Open-source **Blender 5.3** 3D city scenes built step-by-step from `1 Blockout` → `8 Air/Lighting` using modular Python scripts.

- **1-Click Final `.blend` Downloads:** [pdfpage.tools/3d/](https://pdfpage.tools/3d/) *(100% Free — plus free local browser PDF tools)*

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
