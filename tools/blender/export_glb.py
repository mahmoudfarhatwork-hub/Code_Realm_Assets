"""Export current Blender scene to a new GLB. Pass output path after Blender's `--`."""
import bpy
import os
import sys
from pathlib import Path

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(args) != 1:
    raise SystemExit("Usage: blender --background file.blend --python export_glb.py -- output.glb")
output = Path(args[0]).expanduser().resolve()
output.parent.mkdir(parents=True, exist_ok=True)
if output.exists():
    raise FileExistsError(f"Refusing to overwrite immutable asset: {output}")
temporary = output.with_name(output.stem + ".tmp" + output.suffix)
if temporary.exists():
    raise FileExistsError(f"Temporary export already exists: {temporary}")
try:
    result = bpy.ops.export_scene.gltf(filepath=str(temporary), export_format="GLB", export_apply=True)
    if "FINISHED" not in result or not temporary.is_file() or temporary.stat().st_size < 20:
        raise RuntimeError(f"GLB export failed: {result}")
    # Hard-link publication is atomic and cannot replace an output created by another worker.
    os.link(temporary, output)
    temporary.unlink()
    print(f"EXPORTED_GLB={output} SIZE={output.stat().st_size}")
finally:
    temporary.unlink(missing_ok=True)
