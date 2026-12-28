"""Basic Blender scene checks; specialized topology/rig checks remain separate gates."""
import bpy
import json
import math

issues = []
warnings = []
mesh_objects = [obj for obj in bpy.data.objects if obj.type == "MESH"]
armatures = [obj for obj in bpy.data.objects if obj.type == "ARMATURE"]

if not mesh_objects:
    issues.append("scene contains no mesh objects")

for obj in mesh_objects:
    if obj.data is None:
        issues.append(f"{obj.name}: missing mesh datablock")
        continue
    if len(obj.data.vertices) == 0 or len(obj.data.polygons) == 0:
        issues.append(f"{obj.name}: empty mesh")
    if any(poly.area <= 0.0 for poly in obj.data.polygons):
        issues.append(f"{obj.name}: zero-area polygon detected")
    if any(not math.isfinite(component) for vertex in obj.data.vertices for component in vertex.co):
        issues.append(f"{obj.name}: non-finite vertex coordinate")
    if any(abs(axis) < 1e-8 for axis in obj.scale):
        issues.append(f"{obj.name}: zero or near-zero scale axis")
    if len(obj.data.materials) == 0:
        warnings.append(f"{obj.name}: no material slots")

for armature in armatures:
    if armature.data is None or len(armature.data.bones) == 0:
        warnings.append(f"{armature.name}: empty armature")

report = {
    "blend_file": bpy.data.filepath,
    "blender_version": bpy.app.version_string,
    "objects": len(bpy.data.objects),
    "meshes": len(mesh_objects),
    "armatures": len(armatures),
    "actions": len(bpy.data.actions),
    "issues": issues,
    "warnings": warnings,
    "passed": not issues,
}
print("SCENE_VALIDATION=" + json.dumps(report))
if issues:
    raise RuntimeError("Blender scene validation failed")
