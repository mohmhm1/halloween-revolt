"""The part of the setup that Unreal has to do itself. Setup/finish.sh runs it without a window: REVOLT_STEP=enemies, then REVOLT_STEP=assets."""
import glob
import os
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
EAL, TOOLS = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()


def enemies():
    """Epic's enemy becomes a child of this game's enemy, and three recordings that ship with Unreal are copied out for the voices"""
    path = "/Game/Variant_Combat/Blueprints/AI/BP_CombatEnemy"
    blueprint = unreal.load_asset(path)
    unreal.BlueprintEditorLibrary.reparent_blueprint(blueprint, unreal.RevoltEnemy.static_class())
    unreal.BlueprintEditorLibrary.compile_blueprint(blueprint)
    assert EAL.save_loaded_asset(blueprint, False)
    assert isinstance(unreal.get_default_object(blueprint.generated_class()), unreal.RevoltEnemy), "the enemy blueprint did not change parent"
    os.makedirs(ROOT + "Art/SoundSource", exist_ok=True)
    for i in (1, 2, 3):
        name = "HoffmanEfforts_PainMedium_0%d" % i
        task = unreal.AssetExportTask()
        task.object = unreal.load_asset("/NetworkPredictionExtras/Audio/Pain/" + name)
        task.filename, task.automated, task.prompt, task.replace_identical = ROOT + "Art/SoundSource/%s.wav" % name, True, False, True
        assert task.object and unreal.Exporter.run_asset_export_task(task), "could not copy " + name
    print("SETUP enemies done")


def assets():
    """Brings in the scanned snow, the houses and every sound"""
    for part, kind in (("BaseColor", None), ("Normal", "TC_NORMALMAP"), ("Roughness", "TC_MASKS"), ("Displacement", "TC_MASKS")):
        task = unreal.AssetImportTask()
        task.filename = sorted(glob.glob(ROOT + "Art/Fab/snow/Fresh_Snow_ugkieimdy_*_%s.jpg" % part))[0]
        task.destination_path, task.destination_name = "/Game/Art/Snow", "Fresh_Snow_ugkieimdy_8K_" + part
        task.automated = task.replace_existing = task.save = True
        TOOLS.import_asset_tasks([task])
        texture = unreal.load_asset("/Game/Art/Snow/Fresh_Snow_ugkieimdy_8K_" + part)
        texture.set_editor_property("max_texture_size", 2048)
        if kind:
            texture.set_editor_property("srgb", False)
            texture.set_editor_property("compression_settings", getattr(unreal.TextureCompressionSettings, kind))
        EAL.save_loaded_asset(texture, False)
    for script in ("import_houses.py", "import_sounds.py"):
        exec(compile(open(ROOT + "Tools/" + script).read(), script, "exec"), {"__name__": "__main__", "__file__": ROOT + "Tools/" + script})
    print("SETUP assets done")


{"enemies": enemies, "assets": assets}[os.environ["REVOLT_STEP"]]()
