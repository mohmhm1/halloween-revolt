"""Turns hero_rigged.json into SK_Scarecrow on the mannequin skeleton, with its materials, and imports the scythe.
Run in the open editor after rig_hero.py: python3 Tools/mcp.py py Tools/import_hero.py"""
import json
import os
import unreal

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Art/Generated/")
OUT = "/Game/Art/Hero"
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()

for name in ("hero_color.png", "hero_roughness.png", "hero_glow.png", "scythe.obj"):
    task = unreal.AssetImportTask()
    task.filename, task.destination_path = ART + name, OUT
    task.automated = task.replace_existing = task.save = True
    TOOLS.import_asset_tasks([task])
for name in ("hero_roughness", "hero_glow"):
    texture = unreal.load_asset(OUT + "/" + name)
    texture.set_editor_property("srgb", False)
    texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    EAL.save_loaded_asset(texture, False)

path = OUT + "/M_Scarecrow"
if EAL.does_asset_exist(path):
    EAL.delete_asset(path)
mat = TOOLS.create_asset("M_Scarecrow", OUT, unreal.Material, unreal.MaterialFactoryNew())
def sample(texture, y, kind):
    node = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -700, y)
    node.set_editor_property("texture", unreal.load_asset(OUT + "/" + texture)); node.set_editor_property("sampler_type", kind)
    return node
colour = sample("hero_color", 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
rough = sample("hero_roughness", 300, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
glow = sample("hero_glow", 600, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
power = MEL.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -700, 900)
power.set_editor_property("parameter_name", "GlowColor"); power.set_editor_property("default_value", unreal.LinearColor(14, 4.2, 0.6, 1))
times = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -300, 700)
MEL.connect_material_expressions(glow, "R", times, "A"); MEL.connect_material_expressions(power, "", times, "B")
MEL.connect_material_property(colour, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.connect_material_property(rough, "G", unreal.MaterialProperty.MP_ROUGHNESS)
MEL.connect_material_property(times, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mat.set_editor_property("used_with_skeletal_mesh", True); mat.set_editor_property("two_sided", True)
MEL.recompile_material(mat); EAL.save_loaded_asset(mat, False)

d = json.load(open(ART + "hero_rigged.json"))
# hands closed around the scythe, and without the strips that joined his sleeves to his coat and stretched when his arms went up
d["points"] = json.load(open(ART + "hero_grip.json"))["points"]; d["tris"] = json.load(open(ART + "hero_film_tris.json"))
buffers = unreal.GeometryScriptSimpleMeshBuffers()
buffers.set_editor_property("vertices", [unreal.Vector(*p) for p in d["points"]])
buffers.set_editor_property("uv0", [unreal.Vector2D(*p) for p in d["uv"]])
buffers.set_editor_property("triangles", [unreal.IntVector(*t) for t in d["tris"]])
mesh = unreal.new_object(unreal.DynamicMesh)
print("HERO append", unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, buffers, 0))
print("HERO points", mesh.get_vertex_count() if hasattr(mesh, "get_vertex_count") else "?", "tris", mesh.get_triangle_count())

BW = unreal.GeometryScript_BoneWeights
manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
source = unreal.new_object(unreal.DynamicMesh)
unreal.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(manny, source, unreal.GeometryScriptCopyMeshFromAssetOptions(), unreal.GeometryScriptMeshReadLOD())
print("HERO bones", BW.copy_bones_from_mesh(source, mesh))
component = unreal.new_object(unreal.SkeletalMeshComponent); component.set_skeletal_mesh_asset(manny)
bone = [component.get_bone_index(str(b)) for b in d["bones"]]
print("HERO bone numbers", dict(zip(d["bones"], bone)))
BW.mesh_create_bone_weights(mesh, True)
for i, (index, weight) in enumerate(zip(d["index"], d["weight"])):
    entry = [unreal.GeometryScriptBoneWeight(bone_index=bone[k], weight=w) for k, w in zip(index, weight) if w > 0.004]
    BW.set_vertex_bone_weights(mesh, i, entry)

path = OUT + "/SK_Scarecrow"
if EAL.does_asset_exist(path):
    EAL.delete_asset(path)
options = unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions()
options.set_editor_property("enable_recompute_normals", True); options.set_editor_property("enable_recompute_tangents", True)
options.set_editor_property("use_mesh_bone_proportions", True)
options.set_editor_property("materials", {"Scarecrow": mat})
made = unreal.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(mesh, manny.skeleton, path, options)
print("HERO asset", made)
asset = unreal.load_asset(path)
asset.set_editor_property("physics_asset", unreal.load_asset("/Game/Characters/Mannequins/Rigs/PA_Mannequin"))
EAL.save_loaded_asset(asset, False)
b = asset.get_bounds(); print("HERO size", b.box_extent, b.origin)
s = [a for a in EAL.list_assets(OUT) if "scythe" in a.lower()]; print("HERO scythe", s)
for a in s:
    o = unreal.load_asset(a)
    if isinstance(o, unreal.StaticMesh): print("HERO scythe size", o.get_bounds().box_extent, o.get_bounds().origin, [str(m.material_slot_name) for m in o.static_materials])
