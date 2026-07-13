# Figure 3: interactive 3-D supplement (revised, v2)

An interactive, browser-rotatable 3-D version of **Figure 3** of the paper *"From Roughness to
Occlusion: Extending Colloid Filtration Theory with Image-Informed Biofilm Corrections for Predictive
Sand Filtration"* (Samari-Kermani, Schijven, de Vries & Raoof, Utrecht University; *Water Research*,
WR110845).

The page shows all three panels side by side so a reader can rotate each volume and compare the biofilm
developmental stages and the particle-retention mechanism each engages:

| Panel | Stage | Mechanism | Particle markers |
|-------|-------|-----------|------------------|
| **(a)** | early- and late-stage biofilm | η₁, surface-roughness-enhanced retention (crevice trapping) | 8 |
| **(b)** | mid-stage biofilm, locally trapped particles | η₂, biofilm-matrix retention and preferential flow | 2 |
| **(c)** | late-stage biofilm, strained particles | η₃, pore clogging / size-selective straining | 9 |

Colours follow the paper: **red** = biofilm matrix (semi-transparent), **green** = particles (opaque);
**grey** = grains / pore framework (semi-transparent, context only). A baked-in **axis triad** (amber x,
cyan y, magenta z = optical depth) and a **50 µm scale bar** give an in-scene spatial reference.
A *Link rotation* checkbox orbits all three panels together.

### What this v2 revision changed (vs the first build in `..\figure3_viewer\`)

- **(a) caption corrected** to "early- and late-stage biofilm" (matching the printed caption), with η₁
  presented as the early-stage crevice mechanism and later-stage shown for contrast.
- **(b) depth made explicit:** the two particles are at optical depths **z ≈ 24.5 µm and 30.0 µm
  (Δ ≈ 5.5 µm)**, computed from the mesh centroids, which is the reason this panel is shown in 3-D.
- **Enlargement stated per panel:** 14 µm (~9×) in (a, c), 20 µm (~13×) in (b); true bead Ø 1.5 µm.
- **In-scene axis triad + 50 µm scale bar** baked into every model, with hotspot labels (z, 50 µm).
- **Grains** labelled as a manual-segmentation + interpolation reconstruction (approximate, not a
  thresholded measurement).
- **Camera** constrained for the thin slab: oblique per-panel default views (chosen to reveal each
  mechanism), polar tilt clamped so it never goes fully edge-on, auto-rotate replaced by *Reset view*
  + manual orbit.
- **Particles regenerated as low-poly icospheres** (1280 faces) at the measured centroid and radius. The
  source particles are mathematically perfect spheres, so this is lossless at this scale and shrinks the
  files (3a 2.6 / 3b 3.6 / 3c 5.0 MB; offline 16 MB).

Confocal volume: voxel size **0.62 × 0.62 × 0.5 µm** (≈ 317 × 317 × 60–70 µm slab), Nikon ECLIPSE Ti
CLSM.

## Files

| File | What it is |
|------|------------|
| `figure3_offline.html` | **Self-contained viewer, just double-click it.** All three models plus the viewer code embedded (~16 MB); no server, no internet. |
| `index.html` | Lean viewer page for GitHub Pages (loads the three `.glb` separately + `<model-viewer>` from a CDN). |
| `figure3a.glb`, `figure3b.glb`, `figure3c.glb` | The three 3-D models (named, coloured nodes + axis gizmo). |
| `build_figures.py` | Rebuilds the three `.glb` from the source `*.obj`; logs depths/diameters/bboxes; verifies. |
| `make_offline.py` | Rebuilds `figure3_offline.html` from `index.html` + the three `.glb`. |

## View locally

**Easiest: just double-click `figure3_offline.html`.** Fully self-contained, opens anywhere.

`index.html` instead needs a local server (double-clicking it shows a red notice, because the browser blocks
the separate `.glb` files under `file://`, not a broken model):

```bash
python -m http.server 8000   # in this folder, then open http://localhost:8000
```

You can also drop any `figure3*.glb` onto <https://gltf-viewer.donmccurdy.com> to inspect it alone.

## Publish on GitHub Pages

Upload `index.html` + the three `figure3*.glb` to a repo → **Settings → Pages → Deploy from a branch →
`main` → `/ (root)`**. The site appears at `https://<user>.github.io/<repo>/`; link it from the SI.

## Rebuilding

Requires Python 3 with `trimesh`, `numpy`, `scipy` (`pip install trimesh numpy scipy`):

```bash
python build_figures.py     # rebuilds the 3 GLBs (+ prints the geometry report and verifies)
python make_offline.py      # rebuilds figure3_offline.html
```

Source folders are set in the `PANELS` table near the top of `build_figures.py`; add rows to extend the
machinery to other figures. The build asserts per-part transparency (biofilm/grains `BLEND`, particles
`OPAQUE`), file size < 25 MB, and that all panels share the z = optical-depth convention (so *Link
rotation* is physically meaningful).

## Rendering note

The two semi-transparent shells (biofilm, grains) can show slightly view-dependent blend ordering where
they overlap, a known limitation of real-time transparency in `<model-viewer>`. It is cosmetic and does
not change which objects are visible: the **opaque** green particles always render correctly through and
inside the transparent matrix.

## Data availability

Raw confocal data and source meshes are archived at: **DOI: _<to be added, e.g. 4TU.ResearchData>_**.
