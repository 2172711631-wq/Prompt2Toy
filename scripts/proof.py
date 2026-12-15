"""Blender background script. Inspect a local GLB or re-import this kit's ZIP in isolation."""

import argparse
import json
import math
import sys
import tempfile
import zipfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector, geometry
from mathutils.bvhtree import BVHTree


def inspect(obj, glb=False):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    # GLB commonly splits vertices at normals and UV seams. Only weld a diagnostic copy.
    before = (len(bm.verts), sum(e.is_boundary for e in bm.edges))
    if glb and before[1]:
        bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00001)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    bm.faces.index_update()
    areas = [f.calc_area() for f in bm.faces]
    if not areas:
        raise ValueError("Empty mesh")
    info = dict(
        name=obj.name,
        vertices=len(bm.verts),
        faces=len(areas),
        signed_volume_mm3=bm.calc_volume(signed=True),
        non_manifold_edges=sum(not e.is_manifold for e in bm.edges),
        non_manifold_vertices=sum(not v.is_manifold for v in bm.verts),
        inconsistent_edges=sum(e.is_manifold and not e.is_contiguous for e in bm.edges),
        open_edges=sum(e.is_boundary for e in bm.edges),
        zero_area=sum(a <= 1e-13 for a in areas),
        tiny_under_1e_6=sum(a < 1e-6 for a in areas),
        min_area_mm2=min(areas),
        uv_layers=len(obj.data.uv_layers),
    )
    if glb:
        info.update(
            source_vertices=before[0],
            source_open_edges=before[1],
            welded_for_measurement_only=before[0] - len(bm.verts),
        )
    # Count connected surface components independently from the builder.
    for v in bm.verts:
        v.tag = False
    components = 0
    for v in bm.verts:
        if v.tag:
            continue
        v.tag = True
        components += 1
        todo = [v]
        while todo:
            current = todo.pop()
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if not other.tag:
                    other.tag = True
                    todo.append(other)
    info["surface_components"] = components
    if len(areas) <= 250000:
        tree = BVHTree.FromBMesh(bm, epsilon=0)
        hits = [
            (a, b)
            for a, b in tree.overlap(tree)
            if a < b and set(bm.faces[a].verts).isdisjoint(bm.faces[b].verts)
        ]
        info["nonadjacent_intersection_candidates"] = len(hits)
        info["first_pairs"] = hits[:8]
        # Sample inward chords. Short chords near corners are only inspection hints.
        samples = []
        for f in list(bm.faces)[:: max(1, len(areas) // 2000)]:
            start = f.calc_center_median()
            point, normal, idx, dist = tree.ray_cast(
                start - f.normal * 0.0001, -f.normal
            )
            if idx is not None and idx != f.index and normal.dot(f.normal) < -0.55:
                samples.append((round(dist + 0.0001, 5), list(start)))
        info["opposing_chords_sampled"] = len(samples)
        info["shortest_sample_chords_mm_xyz"] = sorted(samples)[:6]
    else:
        info["nonadjacent_intersection_candidates"] = "skipped >250k faces"
    if (
        components == 1
        and not info["non_manifold_edges"]
        and not info["inconsistent_edges"]
        and info["signed_volume_mm3"] > 0
        and all(len(f.verts) == 3 for f in bm.faces)
    ):
        # Homogeneous-density, static stability only. Use the convex footprint at the bed.
        total = Vector((0, 0, 0))
        for f in bm.faces:
            a, b, c = [v.co for v in f.verts]
            total += (a + b + c) * (a.dot(b.cross(c)) / 24)
        com = total / info["signed_volume_mm3"]
        info["uniform_com_mm"] = list(com)
        zmin = min(v.co.z for v in bm.verts)
        contact = [v.co.xy for v in bm.verts if v.co.z - zmin < 0.001]
        if len(contact) >= 3:
            hull = [contact[i] for i in geometry.convex_hull_2d(contact)]
            lines = list(zip(hull, hull[1:] + hull[:1]))
            sign = 1 if sum(a.cross(b) for a, b in lines) > 0 else -1
            margins = [
                sign * (b - a).cross(com.xy - a) / (b - a).length
                for a, b in lines
                if (b - a).length > 1e-7
            ]
            if len(margins) >= 3:
                info["static_margin_mm"] = min(margins)
    bm.free()
    return info


def import_file(src, temp):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 0.001
    sc.unit_settings.length_unit = "MILLIMETERS"
    if src.suffix.lower() == ".glb":
        # Blender converts metres using scene scale. Use an explicit conversion.
        sc.unit_settings.scale_length = 1
        bpy.ops.import_scene.gltf(filepath=str(src))
        sc.unit_settings.scale_length = 0.001
        for obj in sc.objects:
            if obj.parent is None:
                obj.scale *= 1000
                obj.location *= 1000
        bpy.context.view_layer.update()
        return
    with zipfile.ZipFile(src) as z:
        required = {"model.obj", "model.mtl", "color.png"}
        if (
            len(z.infolist()) != 3
            or set(z.namelist()) != required
            or sum(i.file_size for i in z.infolist()) > 512 * 1024**2
        ):
            raise ValueError("Expected an unmodified local build.py package")
        for name in required:
            (temp / name).write_bytes(z.read(name))
    if (temp / "model.mtl").read_text().splitlines()[-1] != "map_Kd color.png":
        raise ValueError("Expected color.png")
    bpy.ops.wm.obj_import(
        filepath=str(temp / "model.obj"), forward_axis="NEGATIVE_Y", up_axis="Z"
    )
    # Import may re-orient the object. Normalize the build's XYZ coordinates.
    for obj in sc.objects:
        obj.rotation_euler = (0, 0, 0)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        obj.data.set_sharp_from_angle(angle=math.radians(38))
    bpy.context.view_layer.update()


def setup_render(scene, centre, size, pixels, samples):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = pixels
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "AgX"
    scene.render.use_stamp = False
    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.68, 0.75, 0.93, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.world = world
    cam = bpy.data.objects.new("Preview", bpy.data.cameras.new("Ortho"))
    cam.data.type = "ORTHO"
    cam.data.clip_start = 0.001
    cam.data.clip_end = size * 15
    scene.collection.objects.link(cam)
    scene.camera = cam
    for position, power, hue in [
        ((-1.2, -1.6, 2.0), 64, (1, 0.88, 0.71)),
        ((0.9, -1.1, 0.5), 13, (0.74, 0.87, 1)),
        ((0.6, 1.3, 1.4), 50, (1, 0.89, 0.79)),
        ((0, -0.6, -1.5), 8, (0.85, 0.91, 1)),
    ]:
        lamp = bpy.data.lights.new("Softbox", "AREA")
        lamp.shape = "DISK"
        lamp.energy = power * size**2
        lamp.size = 1.38 * size
        lamp.color = hue
        light = bpy.data.objects.new("Light", lamp)
        scene.collection.objects.link(light)
        light.location = centre + Vector(position) * size
        light.rotation_euler = (
            (centre - light.location).to_track_quat("-Z", "Y").to_euler()
        )
    return cam


def strip_render_metadata(path):
    """Drop Blender's source paths and timestamps without re-encoding any pixels."""
    data = path.read_bytes()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError("Expected PNG")
    clean = bytearray(data[:8])
    start = 8
    while start < len(data):
        end = start + 12 + int.from_bytes(data[start : start + 4], "big")
        if end > len(data):
            raise ValueError("Truncated PNG")
        if data[start + 4 : start + 8] not in {
            b"tEXt",
            b"iTXt",
            b"zTXt",
            b"eXIf",
            b"tIME",
        }:
            clean.extend(data[start:end])
        start = end
    path.write_bytes(clean)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--pixels", type=int, default=640)
    p.add_argument("--samples", type=int, default=8)
    p.add_argument(
        "--views",
        nargs="+",
        default=["hero", "front", "rear", "left", "right", "top", "bottom"],
    )
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    src = a.input.resolve()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    strict = src.suffix.lower() == ".zip"
    with tempfile.TemporaryDirectory() as d:
        import_file(src, Path(d))
        sc = bpy.context.scene
        meshes = [o for o in sc.objects if o.type == "MESH"]
        stats = [inspect(o, not strict) for o in meshes]
        corners = [o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
        low, high = [Vector([func(x) for x in zip(*corners)]) for func in (min, max)]
        dims = high - low
        centre = (low + high) / 2
        images = [i for i in bpy.data.images if i.type == "IMAGE" and i.size[0] > 0]
        for im in images:
            if not im.packed_file:
                im.pack()
            im.filepath_raw = "//" + Path(im.name).name
        if strict:
            refs = [
                node.image
                for mat in meshes[0].data.materials
                if mat and mat.node_tree
                for node in mat.node_tree.nodes
                if node.type == "TEX_IMAGE" and node.outputs[0].is_linked
            ]
            if len(refs) != 1 or refs[0] not in images:
                raise ValueError("Texture not linked to material")
        report = dict(
            size_mm=list(dims),
            meshes=stats,
            images=[list(i.size) for i in images],
            note="Static base meshes. No inter-object, rig, strength, shrinkage or physical fit check.",
        )
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    space = area.spaces.active
                    space.overlay.show_overlays = False
                    space.shading.type = "SOLID"
                    space.shading.color_type = "TEXTURE"
                    space.region_3d.view_location = centre
                    space.region_3d.view_distance = max(dims) * 1.65
                    space.region_3d.view_rotation = Vector(
                        (-0.49, 1, -0.29)
                    ).to_track_quat("-Z", "Y")
                    space.region_3d.view_perspective = "ORTHO"
        bpy.ops.object.select_all(action="DESELECT")
        blend = out / "model.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend), relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
    sc = bpy.context.scene
    reopened = [list(i.size) for i in bpy.data.images if i.packed_file]
    report["packed_after_reopen"] = reopened
    (out / "inspection.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    if strict:
        m = stats[0]
        if (
            len(stats) != 1
            or m["surface_components"] != 1
            or not m["uv_layers"]
            or m["signed_volume_mm3"] <= 0
            or any(
                m[k]
                for k in (
                    "non_manifold_edges",
                    "non_manifold_vertices",
                    "inconsistent_edges",
                    "zero_area",
                    "nonadjacent_intersection_candidates",
                )
            )
        ):
            raise ValueError(f"Inspect geometry: {stats}")
        if not reopened or reopened != report["images"]:
            raise ValueError("Packed texture did not survive reopening")
        manifest = src.with_name("build.json")
        if manifest.exists():
            spec = json.loads(manifest.read_text())
            if (
                (dims - Vector(spec["size_mm"])).length > 0.001
                or reopened != [[spec["texture_px"]] * 2]
                or abs(m["signed_volume_mm3"] - spec["volume_mm3"])
                > max(0.001, spec["volume_mm3"] * 1e-5)
            ):
                raise ValueError("Dimensions or texture resolution changed in transit")
    views = dict(
        hero=(0.57, -1, 0.39),
        front=(0, -1, 0),
        rear=(0, 1, 0),
        left=(-1, 0, 0),
        right=(1, 0, 0),
        top=(0, 0, 1),
        bottom=(0, 0, -1),
    )
    if a.views == ["check"]:
        return
    cam = setup_render(sc, centre, max(dims), a.pixels, a.samples)
    for name in a.views:
        v = Vector(views[name]).normalized()
        cam.location = centre + v * max(dims) * 4
        cam.rotation_euler = (-v).to_track_quat("-Z", "Y").to_euler()
        inv = cam.rotation_euler.to_matrix().transposed()
        cam.data.ortho_scale = (
            max(
                max(abs(q.x), abs(q.y)) for q in (inv @ (pt - centre) for pt in corners)
            )
            * 2.14
        )
        sc.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render()
        bpy.data.images["Render Result"].save_render(sc.render.filepath, scene=sc)
        if not (out / (name + ".png")).is_file():
            raise RuntimeError("Render output missing")
        strip_render_metadata(out / (name + ".png"))


if __name__ == "__main__":
    main()
