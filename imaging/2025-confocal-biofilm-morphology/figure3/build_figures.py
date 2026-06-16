#!/usr/bin/env python3
"""
Build figure3a/b/c.glb (REVISED v2) from the Avizo OBJ surface exports of Figure 3
of the Water Research paper, for display in Google's <model-viewer>.

Render scheme (consistent with the paper; grey added for spatial context):
    biofilm   -> semi-transparent red    (alphaMode BLEND, a=140)
    grains     -> semi-transparent grey  (alphaMode BLEND, a=110)  [context only]
    particle*  -> opaque green icospheres (alphaMode OPAQUE, a=255)

Carried over UNCHANGED from the proven build (do not relitigate):
  * colour/transparency via explicit PBRMaterial(alphaMode=..., doubleSided=True),
    NOT face-color alpha (glTF would render it OPAQUE and hide the particles);
  * include_normals=True on export (else surfaces shade flat);
  * recentre only (-data_center); never rotate/scale the data.

v2 revisions (from review):
  (#9) Particles are regenerated as low-poly icospheres (subdivisions=3, 1280 faces)
       at each particle's MEASURED centroid and radius -- the source particle meshes
       are mathematically perfect spheres, so this is lossless at this scale and much
       smaller. If a particle is NOT sphere-like it is kept as-is (guard).
  (#2) Each particle's centroid z (optical depth, ORIGINAL coords, pre-recentre) is
       computed and logged; for 3b the two depths + separation are printed explicitly.
  (#3) Rendered diameter + enlargement factor vs the true 1.5 um bead is logged.
  (#4) A baked-in axis triad (x amber, y cyan, z=depth magenta) + 50 um scale bar are
       added as opaque named nodes, so the scene carries its own spatial reference.
  (#8) Per-panel bounding boxes are logged and the z=minor(optical-depth) convention is
       asserted to be shared across the three panels (so Link-rotation is meaningful).
       Post-recentre hotspot anchor coords (z-axis tip, scale-bar mid) are printed for
       use as <model-viewer> annotation positions in index.html.

Reuse for other figures: edit PANELS. Requires trimesh, numpy, scipy.
"""
import sys
import os
import glob
import numpy as np
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SIZE_BUDGET_MB = 25.0
TRUE_BEAD_UM = 1.5            # real fluorescent microsphere diameter
ICO_SUBDIV = 3               # 1280 faces -- smooth at this scale
AXIS_LEN = 50.0              # um, length of each axis arm
AXIS_R = 1.3                 # um, axis cylinder radius
SCALE_LEN = 50.0            # um, scale-bar length

PANELS = [
    ("3a", r"C:\Users\Am\Documents\Amira-Avizo\Mandana\Good confocal images\Confocal images\Fig 3a_12095",
     "figure3a.glb"),
    ("3b", r"C:\Users\Am\Documents\Amira-Avizo\Mandana\Good confocal images\Confocal images\Fig 3b_12156\3d_objects",
     "figure3b.glb"),
    ("3c", r"C:\Users\Am\Documents\Amira-Avizo\Mandana\Good confocal images\Confocal images\Fig 3c_12098",
     "figure3c.glb"),
]

STYLE = {
    "biofilm":  (200, 30, 30, 140),    # semi-transparent red
    "grains":   (170, 170, 170, 110),  # semi-transparent grey
    "particle": (40, 210, 60, 255),    # opaque green
}
GIZMO = {                              # opaque reference geometry
    "axis_x":       (255, 176, 0, 255),   # amber
    "axis_y":       (0, 200, 220, 255),   # cyan
    "axis_z":       (255, 80, 200, 255),  # magenta (optical depth)
    "gizmo_origin": (235, 235, 235, 255), # white
    "scale_bar":    (235, 235, 235, 255), # white
}


def material(rgba):
    r, g, b, a = rgba
    return PBRMaterial(baseColorFactor=[r, g, b, a],
                       alphaMode="BLEND" if a < 255 else "OPAQUE",
                       doubleSided=True, metallicFactor=0.0, roughnessFactor=0.9)


def colorize(mesh, rgba):
    mesh.visual = TextureVisuals(material=material(rgba))
    return mesh


def load(path):
    return trimesh.load(path, process=False, force="mesh")


def measure_sphere(mesh):
    """Return (centroid xyz, radius, diameter, is_sphere) for a particle mesh."""
    c = np.asarray(mesh.centroid, float)
    ext = mesh.bounds[1] - mesh.bounds[0]
    diameter = float(ext.mean())
    is_sphere = bool(ext.max() <= 1.05 * ext.min())  # extents within 5%
    d = np.linalg.norm(mesh.vertices - c, axis=1)
    radius = float(d.mean())
    return c, radius, diameter, is_sphere


def particle_geometry(mesh):
    """Replace a sphere-like particle with a clean low-poly icosphere (#9); else keep."""
    c, radius, diameter, is_sphere = measure_sphere(mesh)
    if is_sphere:
        ico = trimesh.creation.icosphere(subdivisions=ICO_SUBDIV, radius=radius)
        ico.apply_translation(c)
        return colorize(ico, STYLE["particle"]), c, diameter, len(ico.faces), True
    return colorize(mesh, STYLE["particle"]), c, diameter, len(mesh.faces), False


def axis_cylinder(length, radius, axis):
    """A cylinder from the origin along +axis ('x'|'y'|'z'), spanning 0..length."""
    cyl = trimesh.creation.cylinder(radius=radius, height=length, sections=20)
    # default cylinder is centred on origin along +z, spanning -L/2..L/2
    T = np.eye(4)
    if axis == "z":
        T[:3, 3] = [0, 0, length / 2.0]
    elif axis == "x":
        R = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0])
        T = R.copy(); T[:3, 3] = [length / 2.0, 0, 0]
    elif axis == "y":
        R = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
        T = R.copy(); T[:3, 3] = [0, length / 2.0, 0]
    cyl.apply_transform(T)
    return cyl


def build_gizmo(bmin):
    """Axis triad + origin marker + scale bar anchored at the data min-corner (#4).
    Returns list of (name, mesh). Placed in ORIGINAL coords (before recentre)."""
    ox, oy, oz = bmin
    parts = []
    for axis, name in (("x", "axis_x"), ("y", "axis_y"), ("z", "axis_z")):
        cyl = axis_cylinder(AXIS_LEN, AXIS_R, axis)
        cyl.apply_translation([ox, oy, oz])
        parts.append((name, colorize(cyl, GIZMO[name])))
    origin = trimesh.creation.icosphere(subdivisions=2, radius=AXIS_R * 1.8)
    origin.apply_translation([ox, oy, oz])
    parts.append(("gizmo_origin", colorize(origin, GIZMO["gizmo_origin"])))
    # scale bar: 50 um along +x, set just below the x-axis (z - 6 um) so it reads as a ruler
    bar = trimesh.creation.box(extents=[SCALE_LEN, AXIS_R * 2, AXIS_R * 2])
    bar.apply_translation([ox + SCALE_LEN / 2.0, oy, oz - 6.0])
    parts.append(("scale_bar", colorize(bar, GIZMO["scale_bar"])))
    return parts


def discover(folder):
    objs = sorted(glob.glob(os.path.join(folder, "*.obj")),
                  key=lambda p: os.path.basename(p).lower())
    biofilm = next((p for p in objs if "biofilm" in os.path.basename(p).lower()), None)
    grains = next((p for p in objs if "grain" in os.path.basename(p).lower()), None)
    particles = [p for p in objs if "particle" in os.path.basename(p).lower()]
    if biofilm is None or grains is None:
        sys.exit(f"ERROR [{folder}]: missing biofilm/grains. Found: {[os.path.basename(o) for o in objs]}")
    return biofilm, grains, particles


def alpha255(v):
    v = float(v)
    return round(v) if v > 1.5 else round(v * 255)


def build_panel(label, folder, out_name, axis_summary):
    print(f"\n================  Panel {label}  ================")
    biofilm_p, grains_p, particle_ps = discover(folder)

    scene = trimesh.Scene()
    expected = {}

    # data meshes
    scene.add_geometry(colorize(load(biofilm_p), STYLE["biofilm"]), node_name="biofilm", geom_name="biofilm")
    expected["biofilm"] = ("BLEND", 140)
    scene.add_geometry(colorize(load(grains_p), STYLE["grains"]), node_name="grains", geom_name="grains")
    expected["grains"] = ("BLEND", 110)

    part_rows, depths = [], []
    for i, p in enumerate(particle_ps, start=1):
        mesh = load(p)
        geom, c, diameter, nf, replaced = particle_geometry(mesh)
        name = f"particle_{i}"
        scene.add_geometry(geom, node_name=name, geom_name=name)
        expected[name] = ("OPAQUE", 255)
        part_rows.append((name, c, diameter, nf, replaced))
        depths.append((name, c[2]))

    # data bounding box BEFORE adding gizmo (recentre on the data, not the gizmo)
    bmin, bmax = scene.bounds
    ext = bmax - bmin
    center = (bmin + bmax) / 2.0
    minor_axis = "xyz"[int(np.argmin(ext))]

    # gizmo anchored at data min corner (#4), then everything recentred together
    for name, gmesh in build_gizmo(bmin):
        scene.add_geometry(gmesh, node_name=name, geom_name=name)
        expected[name] = ("OPAQUE", 255)

    scene.apply_translation(-center)
    out_path = os.path.join(OUT_DIR, out_name)
    scene.export(out_path, include_normals=True)
    size_mb = os.path.getsize(out_path) / 1e6

    # ---- report ----
    print(f"  bbox (um): x[{bmin[0]:.1f},{bmax[0]:.1f}] y[{bmin[1]:.1f},{bmax[1]:.1f}] "
          f"z[{bmin[2]:.1f},{bmax[2]:.1f}]  ext=({ext[0]:.1f},{ext[1]:.1f},{ext[2]:.1f})  "
          f"minor-axis={minor_axis}")
    diam = np.mean([r[2] for r in part_rows]) if part_rows else 0.0
    print(f"  particles: {len(part_rows)}  rendered-diameter~{diam:.1f}um  "
          f"enlargement~{diam / TRUE_BEAD_UM:.1f}x (true bead {TRUE_BEAD_UM}um)")
    print(f"  {'particle':11} {'centroid (x,y,z) um':28} {'diam':>5} {'faces':>6} sphere->ico")
    for name, c, d, nf, rep in part_rows:
        print(f"  {name:11} ({c[0]:6.1f},{c[1]:6.1f},{c[2]:5.1f})           {d:5.1f} {nf:6d} {rep}")
    if label == "3b":
        zs = sorted(z for _, z in depths)
        print(f"  >> 3b DEPTH EVIDENCE: particle z-centroids = {[round(z,1) for z in zs]} um; "
              f"separation = {abs(zs[1]-zs[0]):.1f} um (this depth offset is why 3b is shown in 3D)")
    # post-recentre hotspot anchors (model-viewer data-position) for index.html
    ztip = np.array([bmin[0], bmin[1], bmin[2] + AXIS_LEN]) - center
    sbar_mid = np.array([bmin[0] + SCALE_LEN / 2.0, bmin[1], bmin[2] - 6.0]) - center
    print(f"  HOTSPOTS (post-recentre, model coords): "
          f"z_tip=\"{ztip[0]:.1f} {ztip[1]:.1f} {ztip[2]:.1f}\"  "
          f"scalebar_mid=\"{sbar_mid[0]:.1f} {sbar_mid[1]:.1f} {sbar_mid[2]:.1f}\"")
    print(f"  wrote {out_name} ({size_mb:.2f} MB)")

    # ---- verify ----
    reloaded = trimesh.load(out_path)
    geoms = reloaded.geometry
    ok = True
    got = {}
    for name, geom in geoms.items():
        m = geom.visual.material
        got[name] = (m.alphaMode, alpha255(np.asarray(m.baseColorFactor, float)[3]))
    for name, exp in expected.items():
        if got.get(name) != exp:
            ok = False
            print(f"  MISMATCH {name}: expected {exp}, got {got.get(name)}")
    if size_mb >= SIZE_BUDGET_MB:
        ok = False
        print(f"  OVER BUDGET: {size_mb:.2f} MB")
    print(f"  verify: {'OK' if ok else 'FAILED'}  ({len(geoms)} named parts)")

    axis_summary.append((label, minor_axis, tuple(round(float(e), 1) for e in ext)))
    return ok, size_mb, len(part_rows), diam


def main():
    results, axis_summary = [], []
    all_ok = True
    for label, folder, out_name in PANELS:
        ok, mb, npart, diam = build_panel(label, folder, out_name, axis_summary)
        results.append((label, out_name, mb, npart, diam, ok))
        all_ok = all_ok and ok

    print("\n================  Summary  ================")
    print(f"  {'panel':6} {'file':16} {'MB':>6} {'parts':>6} {'diam um':>8} status")
    for label, out_name, mb, npart, diam, ok in results:
        print(f"  {label:6} {out_name:16} {mb:6.2f} {npart:6d} {diam:8.1f} {'OK' if ok else 'FAILED'}")

    # #8: shared axis convention across panels
    minors = {m for _, m, _ in axis_summary}
    print("\n  axis convention (for Link-rotation):")
    for label, minor, ext in axis_summary:
        print(f"    {label}: minor(optical-depth)-axis={minor}  extent(um)={ext}")
    shared = (minors == {"z"})
    print(f"  shared z=optical-depth convention across all panels: {shared}")
    if not shared:
        all_ok = False
        print("  WARNING: panels do NOT share a z-depth convention; Link-rotation would be misleading.")

    if not all_ok:
        sys.exit("\nVERIFICATION FAILED -- fix and rebuild.")
    print("\nAll panels VERIFIED.")


if __name__ == "__main__":
    main()
