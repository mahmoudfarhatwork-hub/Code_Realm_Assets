"""Render standardized multi-angle evidence for a .blend or .glb asset.

Usage:
  blender --background --python capture_asset.py -- --input path/to/asset.glb --output-dir archive/captures/asset

The input file is never overwritten. A .blend file is opened in this process; a GLB is imported.
"""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector


def parse_args():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--resolution", type=int, default=1024)
    return parser.parse_args(args)


def import_asset(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(path))
    elif suffix == ".glb" or suffix == ".gltf":
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.gltf(filepath=str(path))
    else:
        raise RuntimeError("capture supports .blend, .glb, and .gltf inputs")


def render_evidence(output_dir: Path, resolution: int):
    scene = bpy.context.scene
    mesh_objects = [obj for obj in scene.objects if obj.type == "MESH" and obj.visible_get()]
    if not mesh_objects:
        raise RuntimeError("scene contains no visible mesh objects")

    corners = [obj.matrix_world @ Vector(corner) for obj in mesh_objects for corner in obj.bound_box]
    minimum = Vector((min(p.x for p in corners), min(p.y for p in corners), min(p.z for p in corners)))
    maximum = Vector((max(p.x for p in corners), max(p.y for p in corners), max(p.z for p in corners)))
    center = (minimum + maximum) * 0.5
    radius = max((point - center).length for point in corners)
    if radius <= 1e-5:
        raise RuntimeError("scene bounds are degenerate")

    camera_data = bpy.data.cameras.new("CRAF_Evidence_Camera")
    camera = bpy.data.objects.new("CRAF_Evidence_Camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera_data.lens = 52
    camera_data.clip_start = max(radius / 1000.0, 0.001)
    camera_data.clip_end = max(radius * 100.0, 100.0)

    # Studio lights are created in the temporary render scene only.
    light_specs = [
        ("Key", (1.8, -2.2, 2.4), 1300.0, 1.6),
        ("Fill", (-2.0, -0.8, 1.2), 800.0, 1.8),
        ("Rim", (0.0, 2.4, 1.8), 1100.0, 1.4),
    ]
    for name, offset, power, size in light_specs:
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = power
        data.shape = "DISK"
        data.size = max(radius * size, 0.5)
        lamp = bpy.data.objects.new(name, data)
        scene.collection.objects.link(lamp)
        lamp.location = center + Vector(offset) * radius
        lamp.rotation_euler = (center - lamp.location).to_track_quat("-Z", "Y").to_euler()

    if scene.world is None:
        scene.world = bpy.data.worlds.new("CRAF_Evidence_World")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    if background:
        background.inputs["Color"].default_value = (0.055, 0.065, 0.08, 1.0)
        background.inputs["Strength"].default_value = 0.45

    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = resolution
    scene.render.resolution_y = resolution
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.render.resolution_percentage = 100

    distances = radius * 3.8
    views = {
        "front": 0.0,
        "front_right": math.radians(45),
        "right": math.radians(90),
        "back": math.radians(180),
    }
    for label, angle in views.items():
        camera.location = center + Vector((math.sin(angle) * distances,
                                           -math.cos(angle) * distances,
                                           radius * 0.75))
        camera.rotation_euler = (center - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera_data.lens = 42
        scene.render.filepath = str(output_dir / f"{label}.png")
        bpy.ops.render.render(write_still=True)

    return {
        "blend_version": bpy.app.version_string,
        "mesh_count": len(mesh_objects),
        "bounds_min": list(minimum),
        "bounds_max": list(maximum),
        "views": [f"{name}.png" for name in views],
        "resolution": [resolution, resolution],
    }


def main():
    args = parse_args()
    source = Path(args.input).expanduser().resolve(strict=True)
    output = Path(args.output_dir).expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    import_asset(source)
    report = render_evidence(output, args.resolution)
    report.update({"source": str(source), "source_name": source.name})
    (output / "capture.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print("CRAF_CAPTURE=" + json.dumps(report))


if __name__ == "__main__":
    main()
