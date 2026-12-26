"""Sets up the final filming: one queue for each shot, and only the textures each shot uses, so it fits in 16 GB. Run without the editor window by film_render.sh"""
import os
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
q = unreal.load_asset("/Game/Trailer/Q_Film"); log = open(ROOT + "Saved/BotTests/film_queue.txt", "w")
for job in q.get_jobs():
    name = str(job.get_editor_property("job_name")); job.set_is_enabled(True)
    c = job.get_configuration(); g = c.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
    g.set_editor_property("texture_streaming", unreal.MoviePipelineTextureStreamingMethod.FULLY_LOAD)
    k = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    # the film settings ask for a fog grid and spare picture buffers far larger than this size of picture needs
    for n, v in {"r.Streaming.PoolSize": 2000, "r.VolumetricFog.GridPixelSize": 8, "r.VolumetricFog.GridSizeZ": 128, "r.RenderTargetPoolMin": 300}.items(): k.add_or_update_console_variable(n, float(v))
EAL = unreal.EditorAssetLibrary; EAL.save_loaded_asset(q, False)
for name in [str(j.get_editor_property("job_name")) for j in q.get_jobs()]:
    if os.path.exists(ROOT + "Saved/Trailer/shots/" + name + ".mkv"): continue
    path = "/Game/Trailer/Q_" + name
    if EAL.does_asset_exist(path): continue  # film.py removes them when a shot changes
    one = EAL.duplicate_asset("/Game/Trailer/Q_Film", path)
    for j in list(one.get_jobs()):
        if str(j.get_editor_property("job_name")) != name: one.delete_job(j)
    if len(one.get_jobs()) == 1 and EAL.save_loaded_asset(one, False): log.write(name + "\n")
log.close()
