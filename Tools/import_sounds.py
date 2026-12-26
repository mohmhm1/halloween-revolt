"""Brings Art/Sound/*.wav into /Game/Art/Sound. Run in the open editor: python3 Tools/mcp.py py Tools/import_sounds.py"""
import glob
import os
import unreal

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Art/Sound/")
OUT = "/Game/Art/Sound"
tasks = []
for wav in sorted(glob.glob(ART + "*.wav")):
    task = unreal.AssetImportTask()
    task.filename, task.destination_path = wav, OUT
    task.automated = task.replace_existing = task.save = True
    tasks.append(task)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
made = 0
for wav in sorted(glob.glob(ART + "*.wav")):
    name = os.path.basename(wav)[:-4]
    sound = unreal.load_asset(f"{OUT}/{name}")
    if not isinstance(sound, unreal.SoundWave):
        print("SOUND missing", name); continue
    sound.set_editor_property("looping", name.startswith(("music", "wind")))
    unreal.EditorAssetLibrary.save_loaded_asset(sound, False); made += 1
print("SOUND imported", made, "of", len(tasks))
