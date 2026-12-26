"""Imports the three house pieces and gives them real materials with settled snow. python3 Tools/mcp.py py Tools/import_houses.py"""
import os
import unreal

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Art/Fab/houses/")
TEX, OUT = "/Game/Fab/Fantasy_Medieval_Village_Houses/", "/Game/Art/Houses"
MEL, EAL, MP = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary, unreal.MaterialProperty
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
ST = unreal.MaterialSamplerType

if EAL.does_asset_exist(OUT + "/M_House"):
    mat = unreal.load_asset(OUT + "/M_House"); MEL.delete_all_material_expressions(mat)
else:
    mat = TOOLS.create_asset("M_House", OUT, unreal.Material, unreal.MaterialFactoryNew())


def E(kind, x, y, **props):
    n = MEL.create_material_expression(mat, getattr(unreal, "MaterialExpression" + kind), x, y)
    for k, v in props.items():
        n.set_editor_property(k, v)
    return n


def link(a, pin, b, into):
    if not MEL.connect_material_expressions(a, pin, b, into):
        raise RuntimeError("no link %s.%s -> %s.%s" % (a.get_name(), pin, b.get_name(), into))


def tex(name, y, sampler, default):
    return E("TextureSampleParameter2D", -1400, y, parameter_name=name, texture=unreal.load_asset(default), sampler_type=sampler)


def scalar(name, v, x, y):
    return E("ScalarParameter", x, y, parameter_name=name, default_value=v)


def mix(a, ap, b, bp, t, x, y):
    n = E("LinearInterpolate", x, y); link(a, ap, n, "A"); link(b, bp, n, "B"); link(t, "", n, "Alpha"); return n


def times(a, ap, b, bp, x, y):
    n = E("Multiply", x, y); link(a, ap, n, "A"); link(b, bp, n, "B"); return n


# glTF files store normals the other way up from Unreal, and pack roughness in green and metal in blue
for name in unreal.EditorAssetLibrary.list_assets(TEX, False):
    p = name.split(".")[0]
    if p.endswith(("_MetallicRoughness", "_Occlusion", "_Normal")):
        t = unreal.load_asset(p); nrm = p.endswith("_Normal")
        t.set_editor_property("srgb", False)
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP if nrm else unreal.TextureCompressionSettings.TC_MASKS)
        if nrm:
            t.set_editor_property("flip_green_channel", True)
        EAL.save_loaded_asset(t, False)

B = TEX + "MI_Damaged_Brick_Wall_ubpmfaudy_2K_"
base = tex("BaseColor", -600, ST.SAMPLERTYPE_COLOR, B + "BaseColor")
pack = tex("Packed", -200, ST.SAMPLERTYPE_MASKS, B + "MetallicRoughness")
nrm = tex("Normal", 200, ST.SAMPLERTYPE_NORMAL, B + "Normal")
occ = tex("Occlusion", 600, ST.SAMPLERTYPE_MASKS, B + "Occlusion")

# snow: anything that faces up catches it, broken up by the surface's own bumps
bump = E("Transform", -1050, 300, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_TANGENT, transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
link(nrm, "RGB", bump, "")
upz = E("ComponentMask", -850, 300, r=False, g=False, b=True, a=False); link(bump, "", upz, "")
edge = E("SmoothStep", -650, 300); link(scalar("SnowFrom", .42, -850, 400), "", edge, "Min"); link(scalar("SnowTo", .72, -850, 480), "", edge, "Max"); link(upz, "", edge, "Value")
snow = times(edge, "", scalar("Snow", 1.0, -650, 480), "", -450, 300)

tint = times(base, "RGB", E("VectorParameter", -1050, -480, parameter_name="Tint", default_value=unreal.LinearColor(1, 1, 1, 1)), "", -850, -600)
white = E("Constant3Vector", -650, -480, constant=unreal.LinearColor(.80, .85, .92))
out = mix(tint, "", white, "", snow, -250, -600); MEL.connect_material_property(out, "", MP.MP_BASE_COLOR)
rough = mix(pack, "G", E("Constant", -650, -160, r=.72), "", snow, -250, -200); MEL.connect_material_property(rough, "", MP.MP_ROUGHNESS)
metal = mix(pack, "B", E("Constant", -650, -60, r=0), "", snow, -250, -60); MEL.connect_material_property(metal, "", MP.MP_METALLIC)
MEL.connect_material_property(nrm, "RGB", MP.MP_NORMAL)
MEL.connect_material_property(occ, "R", MP.MP_AMBIENT_OCCLUSION)

# lit windows: only the blue glass in the window texture glows, so the lattice stays dark. GlowAll lights the whole surface, for lamp glass.
pane = E("Custom", -850, 900, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1, description="Panes",
         code="float2 a = step(float2(.70, .225), UV) * step(UV, float2(.925, .485)); return a.x * a.y * saturate((Base.b - Base.r * .97) * 90) * lerp(.55, 1.25, saturate((UV.y - .225) / .26));")
ins = []
for n in ("UV", "Base"):
    c = unreal.CustomInput(); c.set_editor_property("input_name", n); ins.append(c)
pane.set_editor_property("inputs", ins)
link(E("TextureCoordinate", -1050, 900), "", pane, "UV"); link(base, "RGB", pane, "Base")
which = mix(pane, "", E("Constant", -650, 1000, r=1), "", scalar("GlowAll", 0, -650, 1080), -450, 900)
warm = times(E("VectorParameter", -450, 1080, parameter_name="GlowColour", default_value=unreal.LinearColor(1.0, .36, .085, 1)), "", scalar("Glow", 0, -450, 1240), "", -250, 1080)
glow = times(which, "", warm, "", -100, 900); MEL.connect_material_property(glow, "", MP.MP_EMISSIVE_COLOR)
mat.set_editor_property("used_with_nanite", True)
MEL.recompile_material(mat); EAL.save_loaded_asset(mat, False)

BLANK = ("/Engine/EngineResources/WhiteSquareTexture", "/Engine/EngineMaterials/DefaultNormal")


def instance(slot):
    name = "MI_" + slot.replace("MI_", "", 1)
    path = OUT + "/" + name
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else TOOLS.create_asset(name, OUT, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, mat)
    lit, slot = slot.startswith("Lit_"), slot.replace("Lit_", "")
    if lit:
        MEL.set_material_instance_scalar_parameter_value(mi, "Glow", 1.9)
    if slot == "LampGlass":
        MEL.set_material_instance_scalar_parameter_value(mi, "Glow", 6.0); MEL.set_material_instance_scalar_parameter_value(mi, "GlowAll", 1.0); MEL.set_material_instance_scalar_parameter_value(mi, "Snow", 0.0)
    if slot == "Snow":
        MEL.set_material_instance_scalar_parameter_value(mi, "SnowFrom", -1.2); MEL.set_material_instance_scalar_parameter_value(mi, "SnowTo", -1.1)
    if slot == "Iron":
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(.02, .02, .022, 1))
    if "Worn_Wooden_Beam" in slot:   # freshly sawn in the scan; these have stood through winters
        MEL.set_material_instance_vector_parameter_value(mi, "Tint", unreal.LinearColor(.34, .29, .26, 1))
    for param, end in (("BaseColor", "BaseColor"), ("Packed", "MetallicRoughness"), ("Normal", "Normal"), ("Occlusion", "Occlusion")):
        p = TEX + slot + "_" + end
        MEL.set_material_instance_texture_parameter_value(mi, param, unreal.load_asset(p if EAL.does_asset_exist(p) else BLANK[param == "Normal"]))
    MEL.update_material_instance(mi); EAL.save_loaded_asset(mi, False)
    return mi


for name in ("lamp", "bridge", "house_tower", "house_wide"):
    fresh = not EAL.does_directory_exist(OUT + "/" + name) or not EAL.list_assets(OUT + "/" + name, True)   # delete the folder to bring in a changed model
    if fresh:
        task = unreal.AssetImportTask()
        task.filename, task.destination_path = ART + name + ".glb", OUT + "/" + name
        task.automated = task.replace_existing = True
        TOOLS.import_asset_tasks([task])
    found = [p.split(".")[0] for p in EAL.list_assets(OUT + "/" + name, True)]
    mesh = next(m for m in map(unreal.load_asset, found) if isinstance(m, unreal.StaticMesh))
    for i, s in enumerate(mesh.static_materials):
        slot = str(s.material_slot_name)
        mesh.set_material(i, instance(slot))
    if not fresh:
        EAL.save_loaded_asset(mesh, False)
        continue
    ns = mesh.get_editor_property("nanite_settings"); ns.set_editor_property("enabled", True)
    mesh.set_editor_property("nanite_settings", ns)
    mesh.get_editor_property("body_setup").set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    EAL.save_loaded_asset(mesh, False)
    b = mesh.get_bounding_box()
    print("HOUSE", mesh.get_path_name(), [int(v) for v in (b.min.x, b.min.y, b.min.z, b.max.x, b.max.y, b.max.z)], [str(s.material_slot_name) for s in mesh.static_materials])

# the scanned piles are photographed in daylight; bring them down to the ground snow's brightness
for p in EAL.list_assets("/Game/Fab/Megascans/3D", True):
    if "Snow_" in p and "/MI_" in p:
        mi = unreal.load_asset(p.split(".")[0]); MEL.set_material_instance_vector_parameter_value(mi, "BaseColor Tint", unreal.LinearColor(.62, .66, .74, 1)); EAL.save_loaded_asset(mi, False)
print("HOUSES ready")
