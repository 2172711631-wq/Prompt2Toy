"""Build a one-piece figure or MX keycap from local, declarative JSON. Units: mm."""

import argparse
import json
import math
import subprocess
import zipfile
from pathlib import Path

import manifold3d as md
import numpy as np
from PIL import Image, ImageDraw

M = md.Manifold
UNION = md.OpType.Add


def box(center, dims, radius):
    half = np.asarray(dims) / 2
    if radius == 0:
        return M.cube(dims, True).translate(center)
    if radius <= 0 or min(half) < radius:
        raise ValueError("box radius must be between 0 and the smallest half-size")
    sphere = M.sphere(radius, 24)
    return M.batch_hull(
        [
            sphere.translate((half - radius) * sign)
            for sign in np.array(list(np.ndindex(2, 2, 2))) * 2 - 1
        ]
    ).translate(center)


def ellipsoid(center, radii, resolution=48):
    if min(radii) <= 0:
        raise ValueError("positive radii required")
    return M.sphere(1, resolution).scale(radii).translate(center)


def shape(spec):
    kind, _, *args = spec
    if kind == "ball":
        pos, radii, *rot = args
        return (
            ellipsoid([0] * 3, radii).rotate(rot[0] if rot else [0] * 3).translate(pos)
        )
    if kind == "box":
        return box(*args)
    if kind == "hull":
        return M.batch_hull([ellipsoid(point[:3], point[3:], 32) for point in args])
    if kind == "tube":
        nodes = [M.sphere(p[3], 24).translate(p[:3]) for p in args]
        return M.batch_boolean(
            [M.batch_hull([a, b]) for a, b in zip(nodes, nodes[1:])], UNION
        )
    if kind == "disc":
        pos, r, h = args
        return M.cylinder(h, r, r, 96, True).translate(pos)
    raise ValueError(f"Unsupported primitive {kind!r}")


def socket_section(clearance):
    # Each wall moves by the requested clearance. The bore is deliberately asymmetric.
    x, y = 2.09 + clearance, 2.12 + clearance
    a, b = 0.600 + clearance, 0.635 + clearance
    return md.CrossSection(
        [
            np.array(
                [
                    (x, -b),
                    (x, b),
                    (a, b),
                    (a, y),
                    (-a, y),
                    (-a, b),
                    (-x, b),
                    (-x, -b),
                    (-a, -b),
                    (-a, -y),
                    (a, -y),
                    (a, -b),
                ]
            )
        ]
    )


def mx(clearance):
    if not -0.08 <= clearance <= 0.10:
        raise ValueError("Prototype correction outside [-0.08, 0.10] mm per side")
    # Rounded exterior and open skirt, flared root, cross cut from below.
    shell = box([0, 0, 2.99], [18.08, 18.08, 7.82], 1.15).trim_by_plane([0, 0, 1], 0)
    hollow = box([0, 0, 2], [15.78, 15.78, 7], 0.75)
    post = M.cylinder(5.15, 2.75, 2.75, 96).translate([0, 0, 0.60])
    root = M.cylinder(0.7, 2.75, 3.16, 96).translate([0, 0, 4.98])
    bore = socket_section(clearance).extrude(4.63)
    lead = socket_section(clearance + 0.10).extrude(0.78)
    return ((shell - hollow) + post + root) - bore - lead


def build(data, mode, height, clearance):
    labels = {}

    def tag(solid, label):
        part = solid.as_original()
        if part.is_empty() or part.status() != md.Error.NoError:
            raise ValueError(f"Invalid part {label}")
        labels[part.original_id()] = label
        return part

    parts = [tag(shape(p), p[1]) for p in data["parts"]]
    if parts:
        top = M.batch_boolean(parts, UNION).simplify(0.006)
        lo, hi = np.array(top.bounding_box()).reshape(2, 3)
    elif mode != "keycap":
        raise ValueError("Empty recipe is reserved for the MX fit coupon")
    # Artist origin defines mechanical centre. Never scale the MX socket.
    if mode == "keycap":
        factor = 0
        base = tag(mx(clearance), data["base"])
        band = md.CrossSection.square([15.78, 15.78], True).offset(
            1.28, quality=64
        ) - md.CrossSection.square([15.78, 15.78], True).offset(0.86, quality=64)
        rim = tag(band.extrude(0.40).translate([0, 0, 1.8]), data["trim"])
        emblems = []
        for x, radius in [(-3, 0.25), (-1.9, 0.35), (0, 0.83), (1.9, 0.35), (3, 0.25)]:
            part = M.cube([radius * 1.42, 0.4, radius * 1.42], True).rotate([0, 45, 0])
            emblems.append(tag(part.translate([x, -9.01, 4.15]), data["trim"]))
        model = base + rim + M.batch_boolean(emblems, UNION)
        if parts:
            factor = min(8.92 / np.max(np.abs([lo[:2], hi[:2]])), 17 / (hi[2] - lo[2]))
            model += top.translate([0, 0, -lo[2]]).scale(factor).translate([0, 0, 6.36])
    else:
        if not 10 <= height <= 500:
            raise ValueError("Choose a figure height in [10,500] mm")
        factor = (height - height * 0.045) / (hi[2] - lo[2])
        rad = max(np.max(np.abs([lo[:2], hi[:2]])) * 0.97 * factor, height * 0.24)
        base = tag(M.cylinder(height * 0.055, rad, rad, 144), data["base"])
        trim = tag(
            M.cylinder(height * 0.009, rad + 0.1, rad + 0.1, 144).translate(
                [0, 0, height * 0.016]
            ),
            data["trim"],
        )
        model = (
            base
            + trim
            + top.translate([0, 0, -lo[2]])
            .scale(factor)
            .translate([0, 0, height * 0.045])
        )
    if model.status() != md.Error.NoError or model.is_empty():
        raise ValueError(f"Boolean failed: {model.status()}")
    shells = model.decompose()
    if len(shells) != 1:
        raise ValueError(
            f"{len(shells)} shells. Overlap loose parts or remove enclosed cavities. "
            f"Bounds: {[tuple(round(v, 2) for v in s.bounding_box()) for s in shells[:8]]}"
        )
    return model, labels, factor


def audit(model, mode, clearance):
    bounds = np.asarray(model.bounding_box()).reshape(2, 3)
    report = dict(
        mode=mode,
        bounds_mm=bounds.tolist(),
        size_mm=np.ptp(bounds, axis=0).tolist(),
        volume_mm3=model.volume(),
        shells=len(model.decompose()),
        genus=model.genus(),
        physical_fit="untested",
        wall_thickness="not measured",
    )
    if mode == "keycap":
        gaps = 19.05 - 9.08 - np.abs(bounds[:, :2]).max(axis=0)
        if min(gaps) <= 0:
            raise ValueError("Adjacent key envelope overlap")
        # Compare the actual void against the expected cross throughout the post.
        errors = []
        window = md.CrossSection.circle(2.59, 96)
        for z in (0.65, 0.85, 2, 4.59, 4.70):
            section = model.slice(z)
            target = socket_section(clearance + (0.10 if z < 0.78 else 0))
            if z > 4.63:
                target = md.CrossSection()
            expected = window - target
            actual = section ^ window
            errors.append((expected - actual).area() + (actual - expected).area())
        if max(errors) > 0.0001:
            raise ValueError(f"Socket section check failed {errors}")
        report.update(
            pitch_mm=19.05,
            neighbor_width_mm=18.16,
            envelope_gap_xy_mm=gaps.tolist(),
            socket_depth_mm=4.03,
            slot_widths_mm=[1.20 + 2 * clearance, 1.27 + 2 * clearance],
            cross_max_section_error_mm2=max(errors),
        )
    return report


def surfaces(vertices, faces):
    """Connected boundaries, including sealed internal pockets grouped by Manifold 4."""
    links = {}
    for a, b, c in faces.tolist():
        for i, j in ((a, b), (b, c), (c, a)):
            links.setdefault(i, []).append(j)
    remaining = set(links)
    xyz = vertices[faces] - vertices.mean(axis=0)
    signed = np.einsum("ij,ij->i", xyz[:, 0], np.cross(xyz[:, 1], xyz[:, 2])) / 6
    while remaining:
        stack = [remaining.pop()]
        component = set(stack)
        while stack:
            for v in links[stack.pop()]:
                if v in remaining:
                    remaining.remove(v)
                    component.add(v)
                    stack.append(v)
        mask = np.isin(faces[:, 0], list(component))
        yield mask, float(signed[mask].sum())


def write_model(folder, model, labels, palette, resolution, report):
    mesh = model.to_mesh64()
    vertices, faces = (
        np.asarray(mesh.vert_properties)[:, :3],
        np.asarray(mesh.tri_verts),
    )
    names = list(palette)
    face_colors = np.repeat(
        [names.index(labels[i]) for i in mesh.run_original_id],
        np.diff(np.asarray(mesh.run_index, dtype=np.int64)) // 3,
    )
    if len(face_colors) != len(faces):
        raise ValueError("Lost material runs")
    islands = list(surfaces(vertices, faces))
    # Solid generated toys only. Seal small enclosed voids without changing the exterior.
    if len(islands) > 1:
        outer = [mask for mask, vol in islands if vol > 0]
        voids = [-vol for _, vol in islands if vol <= 0]
        if len(outer) != 1 or sum(voids) > model.volume() * 0.01:
            raise ValueError(
                f"Review disconnected bodies or large cavities: {[v for _, v in islands]}"
            )
        faces, face_colors = faces[outer[0]], face_colors[outer[0]]
        used, remapped = np.unique(faces.ravel(), return_inverse=True)
        vertices, faces = vertices[used], remapped.reshape(-1, 3)
        report.update(sealed_voids_mm3=voids, volume_mm3=model.volume() + sum(voids))
    report.update(shells=1, genus=int(1 - (len(vertices) - len(faces) / 2) / 2))
    # Local box projection per colour and signed dominant normal.
    tri = vertices[faces]
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(normal, axis=1) * 0.5
    if np.min(area) <= 1e-13:
        raise ValueError(
            "Degenerate triangles. Move coincident or tangent surfaces apart."
        )
    axis = np.argmax(abs(normal), axis=1)
    side = axis * 2 + (normal[np.arange(len(faces)), axis] < 0)
    cols = math.ceil(math.sqrt(len(names)))
    tex = Image.new("RGB", (resolution, resolution))
    draw = ImageDraw.Draw(tex)
    for i, color in enumerate(palette.values()):
        x, y = i % cols, i // cols
        draw.rectangle(
            [
                int(x * resolution / cols),
                int(y * resolution / cols),
                int((x + 1) * resolution / cols),
                int((y + 1) * resolution / cols),
            ],
            fill=color,
        )
    tex.save(folder / "color.png")
    uv = np.empty((len(faces), 3, 2))
    for c in np.unique(face_colors):
        for s in range(6):
            mask = (face_colors == c) & (side == s)
            if not mask.any():
                continue
            flat = np.delete(tri[mask], s // 2, axis=2)
            flat = (flat - flat.min((0, 1))) / np.maximum(
                np.ptp(flat, axis=(0, 1)), 1e-12
            )
            uv[mask] = (
                [c % cols, c // cols] + (0.88 * flat + 0.06 + [s % 3, s // 3]) / [3, 2]
            ) / cols
    uv[:, :, 1] = 1 - uv[:, :, 1]
    (folder / "model.mtl").write_text(
        "newmtl paint\nKd 1 1 1\nKa 0 0 0\nKs 0 0 0\nd 1\nillum 1\nmap_Kd color.png\n",
        encoding="ascii",
    )
    with (folder / "model.obj").open("w", encoding="ascii", newline="\n") as f:
        f.write("mtllib model.mtl\no Toy\n")
        np.savetxt(f, vertices, fmt="v %.15g %.15g %.15g")
        np.savetxt(f, uv.reshape(-1, 2), fmt="vt %.14g %.14g")
        f.write("usemtl paint\ns 1\n")
        for i, (a, b, c) in enumerate(faces.astype(int) + 1):
            f.write(f"f {a}/{3 * i + 1} {b}/{3 * i + 2} {c}/{3 * i + 3}\n")
    with zipfile.ZipFile(folder / "print.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("model.obj", "model.mtl", "color.png"):
            z.write(folder / name, name)
    with zipfile.ZipFile(folder / "print.zip") as z:
        if z.testzip() is not None:
            raise ValueError("ZIP CRC error")
    report.update(
        triangles=len(faces),
        min_area_mm2=float(area.min()),
        tiny_under_1e_6_mm2=int((area < 1e-6).sum()),
        texture_px=resolution,
        atlas_order=names,
        atlas_columns=cols,
        uv="palette box projection, overlaps within same color possible",
    )
    (folder / "build.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recipe", type=Path)
    p.add_argument("mode", choices=["keycap", "figure"])
    p.add_argument("out", type=Path)
    p.add_argument("--height", type=float, help="Total figure height in mm, default 45")
    p.add_argument(
        "--clearance", type=float, default=0, help="MX hole correction per side in mm"
    )
    p.add_argument(
        "--texture", type=int, choices=[512, 1024, 2048, 4096, 8192], default=8192
    )
    p.add_argument(
        "--blender", help="Blender executable for read-back, packed .blend and renders"
    )
    a = p.parse_args()
    if (a.mode == "keycap" and a.height is not None) or (
        a.mode == "figure" and a.clearance
    ):
        p.error("--height applies to figures only and --clearance to keycaps only")
    data = json.loads(a.recipe.read_text(encoding="utf-8-sig"))
    model, labels, scale = build(
        data, a.mode, a.height if a.height is not None else 45, a.clearance
    )
    report = audit(model, a.mode, a.clearance)
    report["art_scale"] = scale
    report["clearance_per_side_mm"] = a.clearance
    a.out.mkdir(parents=True, exist_ok=False)
    write_model(a.out, model, labels, data["palette"], a.texture, report)
    (a.out / "recipe.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, indent=2), flush=True)
    if a.blender:
        subprocess.run(
            [
                a.blender,
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(Path(__file__).with_name("proof.py").resolve()),
                "--",
                str((a.out / "print.zip").resolve()),
                str((a.out / "proof").resolve()),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
