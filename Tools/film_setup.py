"""Imports what only the trailer needs: the post the scarecrow hangs from. Run in the open editor after make_cross.py: python3 Tools/mcp.py py Tools/film_setup.py"""
import json
import os
import unreal
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()); OUT = "/Game/Trailer"
TOOLS = unreal.AssetToolsHelpers.get_asset_tools(); EAL, MEL = unreal.EditorAssetLibrary, unreal.MaterialEditingLibrary
log = open(ROOT + "Saved/BotTests/film_setup.txt", "w")
task = unreal.AssetImportTask(); task.filename = ROOT + "Art/Generated/cross.obj"; task.destination_path = OUT; task.automated = task.replace_existing = task.save = True
TOOLS.import_asset_tasks([task])
if not EAL.does_asset_exist(OUT + "/M_Rope"):
    m = TOOLS.create_asset("M_Rope", OUT, unreal.Material, unreal.MaterialFactoryNew())
    c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -300, 0); c.set_editor_property("constant", unreal.LinearColor(.2, .125, .06, 1))
    r = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -300, 200); r.set_editor_property("r", .95)
    MEL.connect_material_property(c, "", unreal.MaterialProperty.MP_BASE_COLOR); MEL.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m); EAL.save_loaded_asset(m, False)
for a in EAL.list_assets(OUT, True):
    x = unreal.load_asset(a); log.write("%s %s\n" % (a, type(x).__name__))
    if isinstance(x, unreal.StaticMesh):
        for i, s in enumerate(x.static_materials):
            log.write("  slot %s\n" % s.material_slot_name)
            x.set_material(i, unreal.load_asset(OUT + "/M_Rope" if "rope" in str(s.material_slot_name).lower() else "/Game/Art/Houses/MI_Worn_Wooden_Beam_tgmsdc0fa_2K"))
        b = x.get_bounds(); log.write("  size %s at %s\n" % (b.box_extent, b.origin)); EAL.save_loaded_asset(x, False)
# how fast each walking clip really travels, so boots don't slide
APE = unreal.AnimPoseExtensions
def speed(path):
    s = unreal.load_asset(path); n = 60; L = s.get_play_length(); o = unreal.AnimPoseEvaluationOptions(); o.set_editor_property("optional_skeletal_mesh", unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"))
    at = lambda t: APE.get_bone_pose(APE.get_anim_pose_at_time(s, t, o), "root", unreal.AnimPoseSpaces.WORLD).translation
    a, b = at(0), at(L * .999); return L, ((b.x - a.x) ** 2 + (b.y - a.y) ** 2) ** .5 / L
A = "/Game/Characters/Mannequins/Anims/"
for a in EAL.list_assets(A + "Unarmed", True):
    if unreal.EditorAssetLibrary.find_asset_data(a).asset_class_path.asset_name == "AnimSequence":
        try: log.write("CLIP %s %.2fs %.0f cm/s\n" % ((a,) + speed(a)))
        except Exception as e: log.write("CLIP %s %s\n" % (a, str(e)[:150]))
e = unreal.get_default_object(EAL.load_blueprint_class("/Game/Revolt/Blueprints/BP_Elf"))
for p in ("enemy_scale", "size_variation", "looks", "puppet_mesh", "weapon_mesh", "puppet_weapon_mesh", "weapon_offset"):
    try: log.write("ELF %s %s\n" % (p, e.get_editor_property(p)))
    except Exception: pass
log.close()

# The scarecrow for the trailer: the same body without the strips that join his sleeves to his coat, which stretch when his arms go up
if not EAL.does_asset_exist("/Game/Trailer/SK_ScarecrowFilm") or os.path.getmtime(ROOT + "Art/Generated/hero_film_tris.json") > os.path.getmtime(ROOT + "Content/Trailer/SK_ScarecrowFilm.uasset"):
    src = open(ROOT + "Tools/import_hero.py").read(); src = src[src.index('d = json.load'):src.index('s = [a for a in EAL')]
    # his open hands, for the post
    src = src.replace('d["points"] = json.load(open(ART + "hero_grip.json"))["points"]; ', '').replace('path = OUT + "/SK_Scarecrow"', 'path = "/Game/Trailer/SK_ScarecrowFilm"')
    ART, OUT, mat = ROOT + "Art/Generated/", "/Game/Art/Hero", unreal.load_asset("/Game/Art/Hero/M_Scarecrow")
    exec(src)
