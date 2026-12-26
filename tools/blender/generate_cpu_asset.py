"""Deterministic CPU-only procedural GLB generator for static starter assets.

This is intentionally not an AI model, character generator, rigging system, or animation system.
It creates original geometric blockout assets with simple materials for pipeline validation.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import random
import sys

import bpy


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, choices=[
        "rock", "crate", "marker", "barrel", "tree", "bush", "grass", "building_module", "terrain_chunk",
    ])
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--scale", type=float, default=1.0)
    parser.add_argument("--detail", type=int, default=2)
    parser.add_argument("--name", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    if not 0 <= args.seed <= 2_147_483_647:
        parser.error("--seed must be between 0 and 2147483647")
    if not math.isfinite(args.scale) or not 0.1 <= args.scale <= 20:
        parser.error("--scale must be between 0.1 and 20")
    if not 1 <= args.detail <= 4:
        parser.error("--detail must be between 1 and 4")
    return args


def material(name, color, roughness=0.82):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    result = bpy.data.materials.new(name=name)
    result.diffuse_color = (*color, 1.0)
    shader = result.node_tree.nodes.get("Principled BSDF")
    if shader:
        shader.inputs["Base Color"].default_value = (*color, 1.0)
        shader.inputs["Roughness"].default_value = roughness
    return result


def attach_material(obj, mat):
    obj.data.materials.append(mat)
    return obj


def add_cube(name, location, dimensions, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    attach_material(obj, mat)
    if bevel > 0:
        modifier = obj.modifiers.new(name="Soft_Edges", type="BEVEL")
        modifier.width = bevel
        modifier.segments = 1
    return obj


def add_cylinder(name, location, radius, depth, mat, vertices=12, radius_top=None):
    if radius_top is None:
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=vertices, radius=radius, depth=depth, location=location
        )
    else:
        bpy.ops.mesh.primitive_cone_add(
            vertices=vertices, radius1=radius, radius2=radius_top, depth=depth, location=location
        )
    obj = bpy.context.object
    obj.name = name
    attach_material(obj, mat)
    return obj


def add_ico(name, location, scale, mat, subdivisions=2, rng=None):
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=subdivisions, radius=1.0, location=location
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    if rng is not None:
        for vertex in obj.data.vertices:
            factor = rng.uniform(0.86, 1.14)
            vertex.co *= factor
        obj.data.update()
    attach_material(obj, mat)
    return obj


def build_rock(rng, scale, detail, mats):
    rock = add_ico("Rock_Main", (0, 0, 0.42 * scale),
                   (0.75 * scale, 0.62 * scale, 0.52 * scale),
                   mats["stone"], subdivisions=detail + 1, rng=rng)
    for polygon in rock.data.polygons:
        polygon.use_smooth = False
        if rng.random() < 0.12:
            polygon.material_index = 1
    rock.data.materials.append(mats["moss"])


def build_crate(rng, scale, mats):
    size = 1.0 * scale
    half = size / 2
    add_cube("Crate_Body", (0, 0, half), (size, size, size), mats["wood"], 0.035 * scale)
    beam = 0.11 * scale
    for x in (-half + beam / 2, half - beam / 2):
        for y in (-half + beam / 2, half - beam / 2):
            add_cube("Crate_Corner_Post", (x, y, half), (beam, beam, size + 0.02 * scale),
                     mats["wood_light"], 0.012 * scale)
    for z in (beam, size - beam):
        for y in (-half - 0.008 * scale, half + 0.008 * scale):
            add_cube("Crate_Front_Rail", (0, y, z), (size, beam, beam), mats["wood_light"])
        for x in (-half - 0.008 * scale, half + 0.008 * scale):
            add_cube("Crate_Side_Rail", (x, 0, z), (beam, size, beam), mats["wood_light"])
    add_cube("Crate_Top_Inset", (0, 0, size + 0.012 * scale),
             (size * 0.72, size * 0.72, 0.025 * scale), mats["wood_dark"])


def build_barrel(scale, mats):
    """Create a compact wooden barrel with two metal hoops and a lid."""
    s = scale
    add_cylinder("Barrel_Body", (0, 0, 0.47 * s), 0.42 * s,
                 0.88 * s, mats["wood"], vertices=16, radius_top=0.36 * s)
    add_cylinder("Barrel_Lid", (0, 0, 0.93 * s), 0.36 * s,
                 0.06 * s, mats["wood_light"], vertices=16)
    for index, z in enumerate((0.24, 0.72)):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=24,
            minor_segments=8,
            location=(0, 0, z * s),
            major_radius=0.395 * s,
            minor_radius=0.028 * s,
        )
        hoop = bpy.context.object
        hoop.name = f"Barrel_Metal_Hoop_{index + 1}"
        attach_material(hoop, mats["metal"])


def build_marker(scale, mats):
    add_cylinder("Marker_Foot", (0, 0, 0.12 * scale), 0.52 * scale,
                 0.24 * scale, mats["stone"], vertices=8)
    add_cylinder("Marker_Column", (0, 0, 0.62 * scale), 0.30 * scale,
                 0.82 * scale, mats["stone_light"], vertices=8, radius_top=0.22 * scale)
    add_cylinder("Marker_Cap", (0, 0, 1.12 * scale), 0.40 * scale,
                 0.18 * scale, mats["gold"], vertices=8)


def build_tree(rng, scale, detail, mats):
    add_cylinder("Tree_Trunk", (0, 0, 0.92 * scale), 0.16 * scale,
                 1.84 * scale, mats["bark"], vertices=8, radius_top=0.09 * scale)
    cluster_count = 3 + detail
    for index in range(cluster_count):
        angle = (2 * math.pi * index / cluster_count) + rng.uniform(-0.15, 0.15)
        radius = rng.uniform(0.12, 0.42) * scale
        z = rng.uniform(1.55, 2.35) * scale
        size = rng.uniform(0.48, 0.68) * scale
        add_ico(f"Tree_Canopy_{index:02d}",
                (math.cos(angle) * radius, math.sin(angle) * radius, z),
                (size, size * rng.uniform(0.82, 1.12), size * rng.uniform(0.82, 1.18)),
                mats["leaf"], subdivisions=detail, rng=rng)


def build_bush(rng, scale, detail, mats):
    for index in range(5 + detail * 2):
        angle = 2 * math.pi * index / (5 + detail * 2)
        radius = rng.uniform(0.12, 0.48) * scale
        z = rng.uniform(0.24, 0.72) * scale
        size = rng.uniform(0.28, 0.42) * scale
        add_ico(f"Bush_Cluster_{index:02d}",
                (math.cos(angle) * radius, math.sin(angle) * radius, z),
                (size, size * 0.85, size * 0.82), mats["leaf"], subdivisions=detail, rng=rng)


def build_grass(rng, scale, detail, mats):
    vertices = []
    faces = []
    blade_count = 8 + detail * 6
    for _ in range(blade_count):
        angle = rng.uniform(0, math.tau)
        radius = rng.uniform(0.0, 0.42) * scale
        x = math.cos(angle) * radius
        y = math.sin(angle) * radius
        width = rng.uniform(0.035, 0.07) * scale
        height = rng.uniform(0.28, 0.62) * scale
        dx = math.cos(angle + math.pi / 2) * width
        dy = math.sin(angle + math.pi / 2) * width
        index = len(vertices)
        vertices.extend([
            (x - dx, y - dy, 0),
            (x + dx, y + dy, 0),
            (x + math.cos(angle) * width * 0.4,
             y + math.sin(angle) * width * 0.4, height),
        ])
        faces.append((index, index + 1, index + 2))
    mesh = bpy.data.meshes.new("Grass_Clump_Mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(mats["grass"])
    obj = bpy.data.objects.new("Grass_Clump", mesh)
    bpy.context.collection.objects.link(obj)


def build_building_module(scale, mats):
    s = scale
    add_cube("Building_Foundation", (0, 0, 0.12 * s), (4.2 * s, 4.2 * s, 0.24 * s), mats["stone"])
    add_cube("Building_Back_Wall", (0, 1.85 * s, 1.65 * s), (4 * s, 0.3 * s, 3.1 * s), mats["plaster"])
    add_cube("Building_Left_Wall", (-1.85 * s, 0, 1.65 * s), (0.3 * s, 4 * s, 3.1 * s), mats["plaster"])
    add_cube("Building_Right_Wall", (1.85 * s, 0, 1.65 * s), (0.3 * s, 4 * s, 3.1 * s), mats["plaster"])
    add_cube("Building_Front_Left", (-1.25 * s, -1.85 * s, 1.65 * s),
             (1.5 * s, 0.3 * s, 3.1 * s), mats["plaster"])
    add_cube("Building_Front_Right", (1.25 * s, -1.85 * s, 1.65 * s),
             (1.5 * s, 0.3 * s, 3.1 * s), mats["plaster"])
    add_cube("Building_Door_Header", (0, -1.85 * s, 2.95 * s),
             (1.0 * s, 0.3 * s, 0.5 * s), mats["wood"])
    add_cube("Building_Door", (0, -1.66 * s, 1.2 * s),
             (0.82 * s, 0.08 * s, 2.15 * s), mats["wood_dark"])
    add_cube("Building_Roof", (0, 0, 3.35 * s), (4.5 * s, 4.5 * s, 0.3 * s), mats["roof"])
    for x in (-1.25, 1.25):
        add_cube("Building_Window_Frame", (x * s, -2.015 * s, 2.0 * s),
                 (0.72 * s, 0.08 * s, 0.72 * s), mats["wood"])
        add_cube("Building_Window_Glass", (x * s, -2.065 * s, 2.0 * s),
                 (0.56 * s, 0.035 * s, 0.56 * s), mats["glass"])


def build_terrain_chunk(rng, scale, detail, mats):
    segments = 12 + detail * 4
    size = 8.0 * scale
    vertices = []
    faces = []
    for row in range(segments + 1):
        y = (row / segments - 0.5) * size
        for col in range(segments + 1):
            x = (col / segments - 0.5) * size
            waves = (math.sin(x / scale * 0.7) * 0.16
                     + math.cos(y / scale * 0.61) * 0.13
                     + math.sin((x + y) / scale * 0.38) * 0.08)
            noise = rng.uniform(-0.025, 0.025) * scale
            vertices.append((x, y, (waves * scale) + noise))
    width = segments + 1
    for row in range(segments):
        for col in range(segments):
            a = row * width + col
            faces.append((a, a + 1, a + 1 + width, a + width))
    mesh = bpy.data.meshes.new("Terrain_Chunk_Mesh")
    mesh.from_pydata(vertices, [], faces)
    for key in ("grass", "soil", "rock"):
        mesh.materials.append(mats[key])
    mesh.update()
    obj = bpy.data.objects.new("Terrain_Chunk", mesh)
    bpy.context.collection.objects.link(obj)
    for polygon in mesh.polygons:
        center_z = sum(mesh.vertices[index].co.z for index in polygon.vertices) / len(polygon.vertices)
        polygon.material_index = 2 if center_z > 0.22 * scale else 1 if center_z < -0.12 * scale else 0
        polygon.use_smooth = True


def make_materials():
    return {
        "stone": material("CRAF_Stone", (0.28, 0.31, 0.34)),
        "stone_light": material("CRAF_Stone_Light", (0.43, 0.46, 0.48)),
        "moss": material("CRAF_Moss", (0.16, 0.31, 0.14)),
        "wood": material("CRAF_Wood", (0.32, 0.18, 0.09)),
        "wood_light": material("CRAF_Wood_Light", (0.53, 0.32, 0.16)),
        "wood_dark": material("CRAF_Wood_Dark", (0.15, 0.075, 0.035)),
        "bark": material("CRAF_Bark", (0.22, 0.12, 0.055)),
        "leaf": material("CRAF_Leaf", (0.13, 0.34, 0.12)),
        "grass": material("CRAF_Grass", (0.24, 0.39, 0.16)),
        "soil": material("CRAF_Soil", (0.31, 0.23, 0.14)),
        "roof": material("CRAF_Roof", (0.25, 0.14, 0.11)),
        "plaster": material("CRAF_Plaster", (0.68, 0.58, 0.43)),
        "glass": material("CRAF_Glass", (0.12, 0.34, 0.46), roughness=0.25),
        "gold": material("CRAF_Gold", (0.62, 0.43, 0.12)),
        "metal": material("CRAF_Metal", (0.22, 0.24, 0.26), roughness=0.48),
        "rock": material("CRAF_Terrain_Rock", (0.38, 0.37, 0.33)),
    }


def main():
    args = parse_args()
    output = Path(args.output).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite an existing asset: {output}")
    temporary = output.with_name(output.stem + ".tmp.glb")
    if temporary.exists():
        raise FileExistsError(f"Temporary output already exists: {temporary}")

    rng = random.Random(args.seed)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    mats = make_materials()
    builders = {
        "rock": lambda: build_rock(rng, args.scale, args.detail, mats),
        "crate": lambda: build_crate(rng, args.scale, mats),
        "marker": lambda: build_marker(args.scale, mats),
        "barrel": lambda: build_barrel(args.scale, mats),
        "tree": lambda: build_tree(rng, args.scale, args.detail, mats),
        "bush": lambda: build_bush(rng, args.scale, args.detail, mats),
        "grass": lambda: build_grass(rng, args.scale, args.detail, mats),
        "building_module": lambda: build_building_module(args.scale, mats),
        "terrain_chunk": lambda: build_terrain_chunk(rng, args.scale, args.detail, mats),
    }
    builders[args.model]()

    collection = bpy.data.collections.new("GeneratedAsset")
    bpy.context.scene.collection.children.link(collection)
    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not mesh_objects:
        raise RuntimeError("procedural model did not create any mesh objects")
    for obj in mesh_objects:
        obj.name = f"{args.name[:48]}_{obj.name}"
        for old_collection in list(obj.users_collection):
            old_collection.objects.unlink(obj)
        collection.objects.link(obj)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objects[0]

    try:
        result = bpy.ops.export_scene.gltf(
            filepath=str(temporary),
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_yup=True,
        )
        if "FINISHED" not in result or not temporary.is_file() or temporary.stat().st_size < 20:
            raise RuntimeError(f"GLB export failed: {result}")
        os.link(temporary, output)
        temporary.unlink()
    finally:
        temporary.unlink(missing_ok=True)

    report = {
        "state": "generated",
        "model": args.model,
        "name": args.name,
        "seed": args.seed,
        "scale": args.scale,
        "detail": args.detail,
        "blender_version": bpy.app.version_string,
        "mesh_objects": len(mesh_objects),
        "vertices": sum(len(obj.data.vertices) for obj in mesh_objects),
        "polygons": sum(len(obj.data.polygons) for obj in mesh_objects),
        "materials": sorted({mat.name for obj in mesh_objects for mat in obj.data.materials if mat}),
        "file_bytes": output.stat().st_size,
        "output": str(output),
        "compute": "CPU-only; no model inference or GPU use",
    }
    print("CRAF_GENERATION=" + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
