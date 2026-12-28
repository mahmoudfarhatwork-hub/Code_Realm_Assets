extends SceneTree

var _errors: Array[String] = []
var _mesh_nodes := 0
var _surfaces := 0

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var index_path := "res://candidate-index.json"
    if not FileAccess.file_exists(index_path):
        push_error("Missing candidate-index.json")
        quit(1)
        return
    var parsed = JSON.parse_string(FileAccess.get_file_as_string(index_path))
    if not (parsed is Dictionary) or not (parsed.get("assets") is Array):
        push_error("Candidate index has invalid JSON structure")
        quit(1)
        return
    var paths: Array = parsed["assets"]
    var loaded := 0
    for asset_path in paths:
        if not (asset_path is String):
            _errors.append("Asset path must be a string")
            continue
        var packed := ResourceLoader.load(asset_path) as PackedScene
        if packed == null:
            _errors.append("Could not load PackedScene: " + asset_path)
            continue
        var instance := packed.instantiate()
        if instance == null:
            _errors.append("Could not instantiate: " + asset_path)
            continue
        var nodes := instance.find_children("*", "MeshInstance3D", true, false)
        if nodes.is_empty():
            _errors.append("No MeshInstance3D nodes: " + asset_path)
        else:
            var asset_surfaces := 0
            for child in nodes:
                var mesh_node := child as MeshInstance3D
                if mesh_node == null or mesh_node.mesh == null:
                    _errors.append("Invalid MeshInstance3D: " + asset_path)
                    continue
                var count := mesh_node.mesh.get_surface_count()
                if count <= 0:
                    _errors.append("Empty mesh surface list: " + asset_path)
                else:
                    asset_surfaces += count
            if asset_surfaces > 0:
                loaded += 1
                _mesh_nodes += nodes.size()
                _surfaces += asset_surfaces
        instance.free()

    print("EXPANDED_GODOT_IMPORT_RESULT | files=%d | loaded=%d | mesh_nodes=%d | surfaces=%d | failed=%d" % [
        paths.size(), loaded, _mesh_nodes, _surfaces, _errors.size(),
    ])
    for detail in _errors:
        push_error("EXPANDED_GODOT_IMPORT_FAILURE | " + detail)
    if paths.is_empty() or loaded != paths.size() or not _errors.is_empty():
        quit(1)
        return
    print("EXPANDED_GODOT_IMPORT_PASS | count=%d" % loaded)
    quit(0)
