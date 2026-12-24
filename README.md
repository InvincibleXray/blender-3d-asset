<div align="center">

# Blender 3D Reels &amp; AI Starter Pack

**Procedural Blender 5.3 supercar &amp; city scenes built stage-by-stage with Python, packed textures, and AI workflows.**

<p>
  <a href="https://pdfpage.tools/3d/"><img src="https://img.shields.io/badge/Web_Vault-pdfpage.tools%2F3d-0f172a?style=for-the-badge" alt="Open Web Vault" /></a>
  <a href="https://pdfpage.tools/3d/starter-pack/"><img src="https://img.shields.io/badge/Starter_Pack-Guide_%26_Skills-0d9488?style=for-the-badge" alt="Starter Pack Hub" /></a>
  <a href="https://www.instagram.com/sheru_cat_bhai/"><img src="https://img.shields.io/badge/Reels-%40sheru__cat__bhai-e11d48?style=for-the-badge" alt="Instagram Reels" /></a>
</p>

<p>
  <sub>
    Blender 5.3+ &middot; <a href="LICENSE">MIT License</a> &nbsp;|&nbsp;
    <a href="#flagship-drop--bianco-rosso-v10-supercar">Flagship Supercar</a> &middot;
    <a href="#3d-city-scenes">3D City Scenes</a> &middot;
    <a href="#ai-starter-pack">AI Starter Pack</a> &middot;
    <a href="#quick-start">Quick Start</a>
  </sub>
</p>

</div>

---

## Flagship Drop &middot; Bianco Rosso V10 Supercar

<table>
  <tr>
    <td width="44%" align="center" valign="top">
      <a href="bianco-rosso/">
        <img src="bianco-rosso/preview.jpg" width="165" alt="Bianco Rosso V10 Supercar X-Ray final render" />
      </a>
      &nbsp;
      <a href="bianco-rosso/">
        <img src="bianco-rosso/exploded.jpg" width="165" alt="Bianco Rosso V10 Supercar exploded 831 parts render" />
      </a>
    </td>
    <td valign="top">
      <h3>Bianco Rosso &mdash; Procedural V10 Supercar</h3>
      <p><strong>831 parts</strong> &middot; <strong>5.95M triangles</strong> &middot; <strong>22 cumulative stages (<code>00a&rarr;00v</code>)</strong> &middot; Rigged running V10, doors, suspension, lights, live cluster &amp; space frame.</p>
      <p><sub>All 5 external textures packed inside <code>.blend</code> (zero missing pink shaders). Heavy files are hosted on GitHub Releases for fast CDN download.</sub></p>
      <p>
        <a href="https://github.com/InvincibleXray/blender-3d-asset/releases/download/bianco-rosso-v1/bianco-rosso_00v.blend"><strong>Download Complete Car (<code>.blend</code> &middot; 106.3 MB)</strong></a><br />
        <a href="https://github.com/InvincibleXray/blender-3d-asset/releases/download/bianco-rosso-v1/bianco-rosso-full-pack.zip"><strong>Download Full 22-Stage + Python ZIP (451.8 MB)</strong></a><br />
        <sub><a href="bianco-rosso/">Browse Build Notes, <code>CAR_Control</code> Rig &amp; Python Scripts &rarr;</a></sub>
      </p>
    </td>
  </tr>
</table>

---

## 3D City Scenes

Each standalone `.blend` opens cleanly in **Blender 5.3+** with packed assets (zero pink textures). Open any scene directory for individual progressive stage files (`l00`/`l01` &rarr; `l07`/`l08`) and Python scripts.

<table>
  <thead>
    <tr>
      <th width="33.3%" align="center">01 &middot; Golden Avenue</th>
      <th width="33.3%" align="center">02 &middot; Neon Rain Alley</th>
      <th width="33.3%" align="center">03 &middot; Brick Rain Alley</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td align="center" valign="top">
        <a href="golden-avenue-pro/">
          <img src="golden-avenue-pro/preview.png" width="225" alt="Golden Avenue — Sunlit 8-Layer Japanese Boulevard Render" />
        </a>
        <br /><br />
        <strong>Sunlit Japanese Boulevard</strong><br />
        <sub>8 layers (<code>l01&rarr;l08</code>) &middot; 14 packed sign textures</sub>
        <br /><br />
        <a href="golden-avenue-pro/scenes/golden-avenue-pro_l08_packed.blend?raw=1"><strong>Download <code>.blend</code> (1.35 MB)</strong></a><br />
        <sub><a href="golden-avenue-pro/">Inspect Layers &amp; Python &rarr;</a></sub>
      </td>
      <td align="center" valign="top">
        <a href="neon-alley-pro/">
          <img src="neon-alley-pro/preview.png" width="225" alt="Neon Rain Alley — Cyberpunk Night &amp; Rain Render" />
        </a>
        <br /><br />
        <strong>Cyberpunk Night Alley</strong><br />
        <sub>8 layers (<code>l01&rarr;l08</code>) &middot; 100% procedural Cycles</sub>
        <br /><br />
        <a href="neon-alley-pro/scenes/neon-alley-pro_l08.blend?raw=1"><strong>Download <code>.blend</code> (1.61 MB)</strong></a><br />
        <sub><a href="neon-alley-pro/">Inspect Layers &amp; Python &rarr;</a></sub>
      </td>
      <td align="center" valign="top">
        <a href="brick-rain-alley/">
          <img src="brick-rain-alley/preview.png" width="225" alt="Brick Rain Alley — Raycast Puddles &amp; Weather Render" />
        </a>
        <br /><br />
        <strong>Moody Wet Brick Alley</strong><br />
        <sub>Stages <code>l00&rarr;l07</code> &middot; Packed impact height map</sub>
        <br /><br />
        <a href="brick-rain-alley/scenes/brick-rain-alley_l07.blend?raw=1"><strong>Download <code>.blend</code> (7.40 MB)</strong></a><br />
        <sub><a href="brick-rain-alley/">Inspect Layers &amp; Python &rarr;</a></sub>
      </td>
    </tr>
  </tbody>
</table>

<details>
  <summary><strong>City scene breakdown, stage scripts &amp; build entrypoints</strong></summary>
  <br />

| Scene | Entrypoints | Stage Scripts (`layers/`) | `.blend` Stages (`scenes/`) | Notes |
|---|---|---|---|---|
| **01 &middot; Golden Avenue** | [`config.py`](golden-avenue-pro/config.py) &middot; [`scene.py`](golden-avenue-pro/scene.py) | [`l01_blockout.py`](golden-avenue-pro/layers/l01_blockout.py) &rarr; [`l08_air.py`](golden-avenue-pro/layers/l08_air.py) | [`golden-avenue-pro/scenes/`](golden-avenue-pro/scenes/) (`l01`–`l08`) | Includes [`sign_textures.py`](golden-avenue-pro/sign_textures.py) + 14 packed signage PNGs |
| **02 &middot; Neon Rain Alley** | [`config.py`](neon-alley-pro/config.py) &middot; [`scene.py`](neon-alley-pro/scene.py) | [`l01_blockout.py`](neon-alley-pro/layers/l01_blockout.py) &rarr; [`l08_air.py`](neon-alley-pro/layers/l08_air.py) | [`neon-alley-pro/scenes/`](neon-alley-pro/scenes/) (`l01`–`l08`) | 100% procedural shaders, neon signage, rain streaks &amp; wet asphalt |
| **03 &middot; Brick Rain Alley** | [`config.py`](brick-rain-alley/config.py) &middot; [`scene.py`](brick-rain-alley/scene.py) | [`l00_toy_blockout.py`](brick-rain-alley/layers/l00_toy_blockout.py) &rarr; [`l07_rain.py`](brick-rain-alley/layers/l07_rain.py) | [`brick-rain-alley/scenes/`](brick-rain-alley/scenes/) (`l00`–`l07`) | Stage 7 is the full 3D Cycles file; reel color grading is post-processed |

</details>

---

## AI Starter Pack

Everything required to build an 8-stage `9:16` Blender transformation reel inside **Antigravity**, **Claude Code**, or **Codex** via **Blender MCP** &mdash; packaged in [`starter-pack/`](starter-pack/).

<table>
  <tr>
    <td width="220" align="center" valign="top">
      <a href="starter-pack/">
        <img src="starter-pack/preview.png" width="195" alt="Antigravity x Blender 8-Stage Beginner Guide Cover" />
      </a>
    </td>
    <td valign="top">
      <strong>Antigravity &times; Blender Workflow Kit</strong>
      <br /><br />
      <ul>
        <li><strong>8-Page Visual Manual</strong> &mdash; MCP setup, stage <code>01&ndash;08</code> checklist, 6 troubleshooting fixes &amp; prompts.</li>
        <li><strong>Curated Skills Directory</strong> &mdash; Clickable 1-page index of Blender 5.3 packs &amp; MCP repos.</li>
        <li><strong>Turnkey Starter ZIP</strong> &mdash; Pre-wired <code>AGENTS.md</code>, <code>START_HERE.md</code>, pipeline guides &amp; <strong>68 skills</strong> (874 files).</li>
      </ul>
      <sub><strong>Quick Setup:</strong> Unzip <code>antigravity-3d-reels-skills-pack.zip</code> into a fresh folder and open it &mdash; local <code>./skills/</code> discovery loads automatically.</sub>
      <br /><br />
      <a href="https://pdfpage.tools/3d/starter-pack/"><strong>Open Web Starter Pack &rarr;</strong></a>
    </td>
  </tr>
</table>

| Resource | Included Contents | Direct Download |
|---|---|---|
| **Beginner Guide**<br /><sub>1.52 MB &middot; 8-Page PDF</sub> | Setup guide, stage `01–08` gallery QA checklist, 6 fixes &amp; prompts | [**Download PDF**](starter-pack/Antigravity_3D_Reels_Beginner_Guide.pdf?raw=1) |
| **Skills &amp; Repos Directory**<br /><sub>50.4 KB &middot; 1-Page PDF</sub> | Clickable index for Blender 5.3 packs, `blender-mcp`, camera &amp; shader repos | [**Download PDF**](starter-pack/Blender_Skills_GitHub_Repos.pdf?raw=1) |
| **Full Workflow Pack**<br /><sub>7.36 MB &middot; 874 Files (ZIP)</sub> | `START_HERE.md`, `AGENTS.md`, Blender &amp; HyperFrames pipelines + `68` skills | [**Download ZIP**](starter-pack/antigravity-3d-reels-skills-pack.zip?raw=1) |

---

## Quick Start

1. **Open any standalone `.blend`** in **Blender 5.3+** (all external images and height maps are packed).
2. **Switch viewport shading:** Press `Z` &rarr; **Material Preview** or **Rendered**.
   - For **Bianco Rosso**, select `CAR_Control` &rarr; **Custom Properties** to animate the V10, doors, lights, and suspension.
   - For **city scenes**, press `Numpad 0` for the `9:16` Reel camera.
3. **Prefer web downloads?** Use the ad-free 1-click download hub at **[pdfpage.tools/3d](https://pdfpage.tools/3d/)**.

<details>
  <summary><strong>CLI stage rebuild commands &amp; repository layout</strong></summary>
  <br />

Rebuild any city layer cleanly from Blender headless CLI (`--factory-startup`):

```bash
blender -b --factory-startup -P golden-avenue-pro/scene.py -- --layer 8 --t 24.5 --preview
blender -b --factory-startup -P neon-alley-pro/scene.py -- --layer 8 --t 4.5 --preview
blender -b --factory-startup -P brick-rain-alley/scene.py -- --layer 7 --t 18.0 --preview
```

```text
blender-3d-asset/
├── bianco-rosso/                                 # Flagship V10 Supercar (README, previews, Python scripts; heavy .blend & ZIP on Releases)
├── starter-pack/
│   ├── Antigravity_3D_Reels_Beginner_Guide.pdf   # 1.52 MB · 8-page illustrated guide
│   ├── Blender_Skills_GitHub_Repos.pdf           # 50.4 KB · clickable repo directory
│   ├── antigravity-3d-reels-skills-pack.zip      # 7.36 MB · 874 files (68 skills + docs)
│   └── preview.png
├── golden-avenue-pro/                            # Reel #01 (layers/, scenes/, textures/, *.py)
├── neon-alley-pro/                               # Reel #02 (layers/, scenes/, *.py)
├── brick-rain-alley/                             # Reel #03 (layers/, scenes/, *.py)
└── LICENSE
```

</details>

---

<div align="center">
  <sub>MIT License &middot; Reels by <a href="https://www.instagram.com/sheru_cat_bhai/">@sheru_cat_bhai</a> &middot; <a href="https://pdfpage.tools/3d/">3D Asset Vault</a> &middot; <a href="https://pdfpage.tools/3d/starter-pack/">Starter Pack</a></sub>
</div>
