"""Turns elf_a/elf_b_rigged.json into SK_ElfA and SK_ElfB on the mannequin skeleton, with their materials, and gives them to BP_Elf.
Run in the open editor after rig_elves.py: python3 Tools/mcp.py py Tools/import_elves.py
Or with the editor closed, for Santa alone (SK_Santa, which RevoltBoss.cpp uses):
REVOLT_ONLY=santa UnrealEditor-Cmd HalloweenRevolt.uproject -run=pythonscript -script=Tools/import_elves.py -AllowCommandletRendering"""
import json
import os
import unreal

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Art/Generated/")
OUT = "/Game/Art/Elves"
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
BW = unreal.GeometryScript_BoneWeights
MANNY = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")


def material(name):
    detail = 2048 if name == "santa" else 1024  # he fills the screen
    for part in ("color", "roughness"):
        task = unreal.AssetImportTask()
        task.filename, task.destination_path = f"{ART}{name}_{part}.png", OUT
        task.automated = task.replace_existing = task.save = True
        TOOLS.import_asset_tasks([task])
        texture = unreal.load_asset(f"{OUT}/{name}_{part}")
        texture.set_editor_property("max_texture_size", detail)
        if part == "roughness":
            texture.set_editor_property("srgb", False)
            texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        EAL.save_loaded_asset(texture, False)
    path = f"{OUT}/M_{name}"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    mat = TOOLS.create_asset(f"M_{name}", OUT, unreal.Material, unreal.MaterialFactoryNew())
    for y, part, kind, channel, prop in ((0, "color", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, "RGB", unreal.MaterialProperty.MP_BASE_COLOR),
                                         (300, "roughness", unreal.MaterialSamplerType.SAMPLERTYPE_MASKS, "G", unreal.MaterialProperty.MP_ROUGHNESS)):
        node = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -500, y)
        node.set_editor_property("texture", unreal.load_asset(f"{OUT}/{name}_{part}")); node.set_editor_property("sampler_type", kind)
        MEL.connect_material_property(node, channel, prop)
    mat.set_editor_property("used_with_skeletal_mesh", True); mat.set_editor_property("two_sided", True)
    MEL.recompile_material(mat); EAL.save_loaded_asset(mat, False)
    return mat


def character(name, asset_name):
    d = json.load(open(ART + name + "_rigged.json"))
    buffers = unreal.GeometryScriptSimpleMeshBuffers()
    buffers.set_editor_property("vertices", [unreal.Vector(*p) for p in d["points"]])
    buffers.set_editor_property("normals", [unreal.Vector(*p) for p in d["normals"]])
    buffers.set_editor_property("uv0", [unreal.Vector2D(*p) for p in d["uv"]])
    buffers.set_editor_property("triangles", [unreal.IntVector(*t) for t in d["tris"]])
    mesh = unreal.new_object(unreal.DynamicMesh)
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, buffers, 0)
    source = unreal.new_object(unreal.DynamicMesh)
    unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(MANNY, source, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
    BW.copy_bones_from_mesh(source, mesh)
    component = unreal.new_object(unreal.SkeletalMeshComponent); component.set_skeletal_mesh_asset(MANNY)
    bone = [component.get_bone_index(str(b)) for b in d["bones"]]
    assert min(bone) >= 0, "a bone is missing"
    BW.mesh_create_bone_weights(mesh, True)
    for i, (index, weight) in enumerate(zip(d["index"], d["weight"])):
        BW.set_vertex_bone_weights(mesh, i, [unreal.GeometryScriptBoneWeight(bone_index=bone[k], weight=w) for k, w in zip(index, weight) if w > 0.004])

    path = f"{OUT}/{asset_name}"
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    options = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions()
    options.set_editor_property("enable_recompute_normals", False); options.set_editor_property("enable_recompute_tangents", True)
    options.set_editor_property("use_mesh_bone_proportions", True)
    options.set_editor_property("materials", {"Elf": material(name)})
    unreal.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(mesh, MANNY.skeleton, path, options)
    asset = unreal.load_asset(path)

    # move the joints to where this elf has them; every bone keeps the mannequin's own rotation
    rig = unreal.SkeletonModifier(); rig.set_skeletal_mesh(asset)
    names, places = [], []
    for b in rig.get_all_bone_names():
        if str(b) in d["local"]:
            t = rig.get_bone_transform(b, False); t.translation = unreal.Vector(*d["local"][str(b)])
            names.append(b); places.append(t)
    print("ELF moved", rig.set_bones_transforms(names, places, True), "saved", rig.commit_skeleton_to_skeletal_mesh())
    asset.set_editor_property("physics_asset", unreal.load_asset("/Game/Characters/Mannequins/Rigs/PA_Mannequin"))
    EAL.save_loaded_asset(asset, False)
    check = unreal.SkeletonModifier(); check.set_skeletal_mesh(asset)
    print("ELF", asset_name, "tris", mesh.get_triangle_count(), "size", asset.get_bounds().box_extent,
          {b: [round(v, 1) for v in check.get_bone_transform(b, True).translation.to_tuple()] for b in ("pelvis", "head", "hand_l", "foot_l")})
    return asset


if os.environ.get("REVOLT_ONLY") == "santa":
    looks = [character("santa", "SK_Santa")]
else:
    looks = [character("elf_a", "SK_ElfA"), character("elf_b", "SK_ElfB")]
    blueprint = unreal.load_asset("/Game/Revolt/Blueprints/BP_Elf")
    elf = unreal.get_default_object(blueprint.generated_class())
    elf.set_editor_property("looks", looks)
    elf.set_editor_property("puppet_mesh", None); elf.set_editor_property("weapon_mesh", None)
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    EAL.save_loaded_asset(blueprint, False)
    elf = unreal.get_default_object(blueprint.generated_class())
    print("ELF blueprint looks", [a.get_name() for a in elf.get_editor_property("looks")], "puppet", elf.get_editor_property("puppet_mesh"), "weapon", elf.get_editor_property("weapon_mesh"))
    print("ELF done")

# fewer triangles for elves further away
lods = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
for look in looks:
    print("ELF distances", look.get_name(), lods.regenerate_lod(look, 4, True, False), lods.get_lod_count(look), [lods.get_num_verts(look, i) for i in range(lods.get_lod_count(look))])
    EAL.save_loaded_asset(look, False)
