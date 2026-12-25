"""Structural geometry QA for GLB assets.

This is a technical eligibility check, not an aesthetic score or an approval decision.
Optional surface attributes are reported as coverage/warnings so blockout geometry can
be inspected without being mistaken for final production assets.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import struct
from typing import Any

from .glb import JSON_CHUNK, inspect_glb

_INTEGER_COMPONENT_TYPES = {5121, 5123, 5125}
_COMPONENT_TYPES = {5120, 5121, 5122, 5123, 5125, 5126}
_COMPONENT_BYTE_WIDTH = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
_TYPE_COMPONENT_COUNT = {
    "SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4,
    "MAT2": 4, "MAT3": 9, "MAT4": 16,
}


def _read_document(path: Path) -> dict[str, Any]:
    inspect_glb(path)
    with path.open("rb") as stream:
        stream.seek(12)
        chunk_length, chunk_type = struct.unpack("<II", stream.read(8))
        if chunk_type != JSON_CHUNK:
            raise ValueError("GLB first chunk is not JSON")
        payload = stream.read(chunk_length).rstrip(b" ")
    document = json.loads(payload.decode("utf-8"))
    if not isinstance(document, dict):
        raise ValueError("GLB JSON root must be an object")
    return document


def inspect_glb_geometry(path: str | Path) -> dict[str, Any]:
    """Measure GLB primitive geometry and reject broken geometry references.

    Counts are aggregated per primitive (shared accessors can therefore be counted more
    than once). Bounds are the union of POSITION accessor min/max values in local accessor
    space; node transforms are intentionally not applied here.
    """
    document = _read_document(Path(path))
    accessors = document.get("accessors", [])
    meshes = document.get("meshes", [])
    buffer_views = document.get("bufferViews", [])
    materials = document.get("materials", [])

    if not isinstance(accessors, list) or not isinstance(meshes, list):
        raise ValueError("GLB accessors and meshes must be arrays")
    if not isinstance(buffer_views, list) or not isinstance(materials, list):
        raise ValueError("GLB bufferViews and materials must be arrays")

    errors: list[str] = []
    warnings: list[str] = []
    primitive_count = vertices = triangles = 0
    normal_primitives = uv_primitives = material_primitives = 0
    bounds_min = [math.inf, math.inf, math.inf]
    bounds_max = [-math.inf, -math.inf, -math.inf]
    bounds_count = 0

    def accessor_at(index: Any, label: str, expected_type: str | None = None) -> dict[str, Any] | None:
        if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(accessors):
            errors.append(f"{label} references an invalid accessor index")
            return None
        accessor = accessors[index]
        if not isinstance(accessor, dict):
            errors.append(f"{label} accessor must be an object")
            return None
        valid = True
        count = accessor.get("count")
        if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
            errors.append(f"{label} accessor count must be a positive integer")
            valid = False
        component_type = accessor.get("componentType")
        if isinstance(component_type, bool) or not isinstance(component_type, int) or component_type not in _COMPONENT_TYPES:
            errors.append(f"{label} accessor has an invalid componentType")
            valid = False
        if expected_type is not None and accessor.get("type") != expected_type:
            errors.append(f"{label} accessor type must be {expected_type}")
            valid = False
        view_index = accessor.get("bufferView")
        if view_index is not None and (
            isinstance(view_index, bool) or not isinstance(view_index, int)
            or not 0 <= view_index < len(buffer_views)
        ):
            errors.append(f"{label} accessor references an invalid bufferView")
            valid = False
        elif view_index is None and "sparse" not in accessor:
            errors.append(f"{label} accessor has neither bufferView nor sparse data")
            valid = False
        elif view_index is not None and valid:
            view = buffer_views[view_index]
            if not isinstance(view, dict):
                errors.append(f"{label} bufferView must be an object")
                valid = False
            else:
                accessor_offset = accessor.get("byteOffset", 0)
                view_length = view.get("byteLength")
                component_width = _COMPONENT_BYTE_WIDTH[component_type]
                component_count = _TYPE_COMPONENT_COUNT.get(accessor.get("type"))
                if (
                    isinstance(accessor_offset, bool) or not isinstance(accessor_offset, int)
                    or accessor_offset < 0 or accessor_offset % component_width != 0
                ):
                    errors.append(f"{label} accessor byteOffset is invalid or misaligned")
                    valid = False
                if isinstance(view_length, bool) or not isinstance(view_length, int) or view_length <= 0:
                    errors.append(f"{label} bufferView byteLength is invalid")
                    valid = False
                if component_count is None:
                    errors.append(f"{label} accessor has an unsupported type")
                    valid = False
                if valid:
                    element_size = component_width * component_count
                    stride = view.get("byteStride", element_size)
                    if isinstance(stride, bool) or not isinstance(stride, int):
                        errors.append(f"{label} bufferView byteStride must be an integer")
                        valid = False
                    elif "byteStride" in view and (stride < 4 or stride > 252 or stride % 4 != 0):
                        errors.append(f"{label} bufferView byteStride must be a multiple of four from 4 to 252")
                        valid = False
                    elif stride < element_size:
                        errors.append(f"{label} bufferView byteStride is smaller than an accessor element")
                        valid = False
                    if valid:
                        required_end = accessor_offset + stride * (count - 1) + element_size
                        if required_end > view_length:
                            errors.append(f"{label} accessor data exceeds its bufferView")
                            valid = False
        return accessor if valid else None

    for mesh_index, mesh in enumerate(meshes):
        if not isinstance(mesh, dict):
            errors.append(f"mesh {mesh_index} must be an object")
            continue
        primitives = mesh.get("primitives")
        if not isinstance(primitives, list) or not primitives:
            errors.append(f"mesh {mesh_index} has no primitives")
            continue
        for primitive_index, primitive in enumerate(primitives):
            label = f"mesh {mesh_index} primitive {primitive_index}"
            primitive_count += 1
            if not isinstance(primitive, dict):
                errors.append(f"{label} must be an object")
                continue
            attributes = primitive.get("attributes")
            if not isinstance(attributes, dict):
                errors.append(f"{label} attributes must be an object")
                continue
            position = accessor_at(attributes.get("POSITION"), f"{label} POSITION", "VEC3")
            if position is None:
                continue
            position_count = position["count"]
            vertices += position_count

            minimum, maximum = position.get("min"), position.get("max")
            if minimum is None or maximum is None:
                warnings.append(f"{label} POSITION bounds are not declared")
            elif (
                not isinstance(minimum, list) or not isinstance(maximum, list)
                or len(minimum) != 3 or len(maximum) != 3
                or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
                       for v in minimum + maximum)
                or any(float(minimum[i]) > float(maximum[i]) for i in range(3))
            ):
                errors.append(f"{label} POSITION bounds are invalid")
            else:
                bounds_count += 1
                for axis in range(3):
                    bounds_min[axis] = min(bounds_min[axis], float(minimum[axis]))
                    bounds_max[axis] = max(bounds_max[axis], float(maximum[axis]))

            for attribute_name, expected_type in (("NORMAL", "VEC3"), ("TEXCOORD_0", "VEC2")):
                attribute_index = attributes.get(attribute_name)
                if attribute_index is None:
                    continue
                attribute = accessor_at(attribute_index, f"{label} {attribute_name}", expected_type)
                if attribute is None:
                    continue
                if attribute["count"] != position_count:
                    errors.append(f"{label} {attribute_name} count does not match POSITION")
                elif attribute_name == "NORMAL":
                    normal_primitives += 1
                else:
                    uv_primitives += 1

            mode = primitive.get("mode", 4)
            if isinstance(mode, bool) or not isinstance(mode, int) or mode not in range(7):
                errors.append(f"{label} has an invalid primitive mode")
                continue
            index = primitive.get("indices")
            if index is None:
                element_count = position_count
            else:
                index_accessor = accessor_at(index, f"{label} indices", "SCALAR")
                if index_accessor is None:
                    continue
                if index_accessor["componentType"] not in _INTEGER_COMPONENT_TYPES:
                    errors.append(f"{label} indices must use an unsigned integer componentType")
                    continue
                element_count = index_accessor["count"]

            if mode == 4:
                if element_count % 3:
                    errors.append(f"{label} triangle index/vertex count is not divisible by three")
                triangles += element_count // 3
            elif mode in (5, 6):
                triangles += max(0, element_count - 2)

            material_index = primitive.get("material")
            if material_index is None:
                warnings.append(f"{label} has no material assignment")
            elif (
                isinstance(material_index, bool) or not isinstance(material_index, int)
                or not 0 <= material_index < len(materials)
            ):
                errors.append(f"{label} references an invalid material")
            else:
                material_primitives += 1

    if not meshes:
        errors.append("GLB contains no meshes")
    if primitive_count == 0:
        errors.append("GLB contains no mesh primitives")
    if triangles == 0:
        errors.append("GLB contains no triangle geometry")
    if normal_primitives < primitive_count:
        warnings.append("one or more primitives do not contain matching NORMAL data")
    if uv_primitives < primitive_count:
        warnings.append("one or more primitives do not contain matching TEXCOORD_0 data")
    if material_primitives < primitive_count:
        warnings.append("one or more primitives have no valid material assignment")

    bounds = None
    if bounds_count:
        bounds = {
            "min": [round(value, 6) for value in bounds_min],
            "max": [round(value, 6) for value in bounds_max],
            "span": [round(bounds_max[i] - bounds_min[i], 6) for i in range(3)],
            "basis": "POSITION accessor bounds; local accessor space, node transforms not applied",
        }

    def coverage(count: int) -> float:
        return round(100.0 * count / primitive_count, 2) if primitive_count else 0.0

    return {
        "passed": not errors,
        "mesh_count": len(meshes),
        "primitive_count": primitive_count,
        "vertex_count": vertices,
        "triangle_count": triangles,
        "normals_coverage_percent": coverage(normal_primitives),
        "uv_coverage_percent": coverage(uv_primitives),
        "material_coverage_percent": coverage(material_primitives),
        "bounds": bounds,
        "errors": errors,
        "warnings": sorted(set(warnings)),
        "note": "Technical geometry inspection only; no visual quality score or human approval is implied.",
    }
