"""Brings a changed scythe and hero into the open editor: python3 Tools/mcp.py py Tools/import_scythe.py"""
import unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
exec(open(ROOT + "Tools/import_hero.py").read().replace("__file__", "''"))
def look(name, metal):
    for part in ("color", "rough", "normal"):
        t = unreal.AssetImportTask(); t.filename = ROOT + "Art/Generated/scythe_%s_%s.png" % (name.lower(), part); t.destination_path = OUT; t.automated = t.replace_existing = t.save = True
        TOOLS.import_asset_tasks([t]); x = unreal.load_asset(OUT + "/scythe_%s_%s" % (name.lower(), part))
        x.set_editor_property("never_stream", True); EAL.save_loaded_asset(x, False)
        if part != "color":
            x.set_editor_property("srgb", False); x.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS if part == "rough" else unreal.TextureCompressionSettings.TC_NORMALMAP); EAL.save_loaded_asset(x, False)
    path = OUT + "/M_Scythe" + name
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    m = TOOLS.create_asset("M_Scythe" + name, OUT, unreal.Material, unreal.MaterialFactoryNew())
    def tex(part, y, kind):
        n = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSample, -500, y); n.set_editor_property("texture", unreal.load_asset(OUT + "/scythe_%s_%s" % (name.lower(), part))); n.set_editor_property("sampler_type", kind); return n
    MEL.connect_material_property(tex("color", 0, unreal.MaterialSamplerType.SAMPLERTYPE_COLOR), "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    r = tex("rough", 300, unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    MEL.connect_material_property(r, "R", unreal.MaterialProperty.MP_ROUGHNESS); MEL.connect_material_property(r, "G", unreal.MaterialProperty.MP_METALLIC)
    MEL.connect_material_property(tex("normal", 600, unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL), "RGB", unreal.MaterialProperty.MP_NORMAL)
    m.set_editor_property("two_sided", True); MEL.recompile_material(m); EAL.save_loaded_asset(m, False); return m
wood, steel = look("Wood", 0), look("Steel", 1)
blade = unreal.load_asset("/Game/Art/Hero/scythe")
for i in range(4): blade.set_material(i, steel if i else wood)
EAL.save_loaded_asset(blade, False)
hero = unreal.load_asset("/Game/Revolt/Blueprints/BP_Hero"); d = unreal.get_default_object(hero.generated_class())
d.mesh.set_skeletal_mesh_asset(unreal.load_asset("/Game/Art/Hero/SK_Scarecrow"))
unreal.BlueprintEditorLibrary.compile_blueprint(hero); EAL.save_loaded_asset(hero, False)
d = unreal.get_default_object(hero.generated_class()); print("HOLD", type(d.mesh).__name__, d.mesh.get_skeletal_mesh_asset(), blade.get_bounds())
