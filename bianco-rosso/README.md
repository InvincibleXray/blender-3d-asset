# Bianco Rosso — Procedural V10 Supercar (Blender 5.3)

A complete, rigged, procedural **V10 Supercar** built step-by-step across **22 cumulative stages (`00a` → `00v`)** using Python + Blender 5.3 Cycles.

### Downloads (Fast GitHub Release CDN)

| Package | Size | Contents | Download |
| --- | --- | --- | --- |
| **Complete Car (`.blend`)** | `106.3 MB` | Standalone ready-to-open `bianco-rosso_00v.blend` (all 5 textures packed, zero pink shaders) | [**Download `bianco-rosso_00v.blend`**](https://github.com/InvincibleXray/blender-3d-asset/releases/download/bianco-rosso-v1/bianco-rosso_00v.blend) |
| **Full 22-Stage + Python Pack (`.zip`)** | `451.8 MB` | All 22 stage `.blend` files (`00a–00v`), all Python scripts, build `assets/`, README & bonus `sim/` web drive | [**Download `bianco-rosso-full-pack.zip`**](https://github.com/InvincibleXray/blender-3d-asset/releases/download/bianco-rosso-v1/bianco-rosso-full-pack.zip) |

- **1-Click Web Vault:** [pdfpage.tools/3d/](https://pdfpage.tools/3d/) &bull; **Release Page:** [bianco-rosso-v1](https://github.com/InvincibleXray/blender-3d-asset/releases/tag/bianco-rosso-v1) &bull; **Reels:** [@sheru_cat_bhai](https://www.instagram.com/sheru_cat_bhai/)

| X-Ray / Final Tunnel | Exploded 831-Part Assembly |
| :---: | :---: |
| <img src="preview.jpg" width="280" alt="Bianco Rosso V10 Supercar X-Ray final render" /> | <img src="exploded.jpg" width="280" alt="Bianco Rosso V10 Supercar exploded assembly render" /> |

---

## Verified File Specs (`bianco-rosso_00v.blend`)

- **Blender Version:** `5.3.0` (Cycles, GPU denoising recommended)
- **Geometry:** `827` visible render meshes (`831` total car parts including rig/helpers), **`~5.95M` triangles**
- **Materials:** `180` material datablocks (`153` active car materials)
- **External Assets:** `5` images **all packed inside `.blend`** (`0` missing, `0` external linked libraries)

---

## Quick Start in Blender 5.3+

1. Download **`bianco-rosso_00v.blend`** (`106.3 MB`) and open it directly in **Blender 5.3+**.
2. Press **`Z`** → **Material Preview** or **Rendered**.
3. Select the empty **`CAR_Control`** near the front of the car and open **Object Properties → Custom Properties** to animate everything.

### Key `CAR_Control` Rig Properties

| Category | Controls |
| --- | --- |
| **Driving & Suspension** | `drive`, `steer`, `turn`, `heave` (mm), `pitch`, `roll`, `brake` |
| **Doors, Lids & Glass** | `engine_cover` (`0–42°`), `bonnet` (`0–48°`), `window_L` / `window_R`, `wiper`, `wiper_auto` |
| **Running V10 Engine** | `engine_turns`, `engine_auto`, `cutaway` (`0/1`), `glass_engine` (`0/1`), `engine_fire` (`0–1`) |
| **Lights & Cabin** | `drl`, `tail`, `headlight`, `high_beam`, `ind_L`, `ind_R`, `hazard`, `reverse`, `rpm` (`0–9000`), `gear` (`0–7`), `speed` (`km/h`), `cluster`, `start_glow`, `start_press`, `start_cover`, `ambient` |

*(To rebuild any stage from Python, download `bianco-rosso-full-pack.zip` and run `python step00v/build_all.py` inside the extracted folder — each stage reads the previous stage's `.blend` and never overwrites it.)*

---

## 22-Stage Build Breakdown (`00a` → `00v`)

| Stage | Module / Highlights | Folder |
| --- | --- | --- |
| `00a` | Layout, wheel/tyre guides & proportions | [`step00a/`](step00a/) |
| `00b` | Bonnet & front fenders | [`step00b/`](step00b/) |
| `00c` | Front bumper, ducts, splitter & red lip | [`step00c/`](step00c/) |
| `00d` | Twin projector headlights & DRL guides | [`step00d/`](step00d/) |
| `00e` | Front wheels, drilled discs & 6-piston calipers | [`step00e/`](step00e/) |
| `00f` | Rear wide wheels, 356 mm discs & calipers | [`step00f/`](step00f/) |
| `00g` | Windscreen, seals, cowl & A-pillars | [`step00g/`](step00g/) |
| `00h` | Roof skin, sails, side glass & B-pillars | [`step00h/`](step00h/) |
| `00i` | Doors, jambs & handles | [`step00i/`](step00i/) |
| `00j` | Side sills, air intakes & red accent blades | [`step00j/`](step00j/) |
| `00k` | Rear quarter panels & arch liners | [`step00k/`](step00k/) |
| `00l` | Engine deck, louvres & glass cover | [`step00l/`](step00l/) |
| `00m` | Rear bumper, grille frame & plate recess | [`step00m/`](step00m/) |
| `00n` | Rear Y-signature LED tail lamps | [`step00n/`](step00n/) |
| `00o` | Diffuser, strakes, exhaust & undertray | [`step00o/`](step00o/) |
| `00p` | Mirrors, wipers, front liners & treaded tyres | [`step00p/`](step00p/) |
| `00q` | Base interior cabin & engine bay | [`step00q/`](step00q/) |
| `00r` | Whole-car surface polish & bodywork refit | [`step00r/`](step00r/) |
| `00s` | Full `CAR_Control` rig, double-wishbone suspension, lamps, running V10 & bonus `sim/` web drive | [`step00s/`](step00s/) |
| `00t` | Floating steel brake discs (`40` vanes, `100` holes), cast calipers & custom emblem | [`step00t/`](step00t/) |
| `00u` | Glass-liner V10 macro detail, heat-tinted headers & live digital instrument cluster | [`step00u/`](step00u/) |
| `00v` | Space frame chassis, sills, tunnel, tank, strut towers & engine mounts (**final car**) | [`step00v/`](step00v/) |

---

## What's Inside `bianco-rosso-full-pack.zip`

```text
bianco-rosso-full-pack/
├── README.md
├── preview.jpg / exploded.jpg
├── common/                       # Shared grid, skin, QA & utility modules
├── step00a/ .. step00v/          # All 22 stages:
│   ├── scenes/bianco-rosso_00*.blend
│   ├── assets/                   # Build castings, artwork & screen textures
│   └── *.py / *.sh               # Procedural builder & verification scripts
└── step00s/sim/                  # Bonus browser test-drive + light GLB (8.4 MB)
```

---

## License

MIT License — see [`../LICENSE`](../LICENSE). Original procedural 3D fan build; no official automaker affiliation or trademarked badges included.
