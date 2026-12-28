"""Blender background smoke test: verifies interpreter, version, and glTF exporter."""
import bpy
import json
import sys

version = bpy.app.version
has_exporter = hasattr(bpy.ops.export_scene, "gltf")
report = {
    "version": bpy.app.version_string,
    "python": sys.version,
    "scene_count": len(bpy.data.scenes),
    "gltf_export_operator": has_exporter,
    "supported_lts_series": version >= (5, 2, 5) and version < (5, 3, 0),
}
print("BLENDER_DOCTOR=" + json.dumps(report))
if not report["supported_lts_series"]:
    raise RuntimeError("Expected Blender 5.2.x LTS for the initial production baseline")
if not has_exporter:
    raise RuntimeError("glTF exporter is unavailable")
