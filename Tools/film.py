"""The story shots of the trailer. Each entry in SHOTS becomes a film sequence in /Game/Trailer, and all of them go into render queues.
Run in the open editor: python3 Tools/mcp.py py Tools/film.py     Then close the editor and run Tools/film_render.sh
To rebuild only some shots, list their names in Saved/BotTests/film_only.txt.
Distances are cm, times are seconds, X runs from the scarecrow's post towards the tree at 0,0. Heights are counted from the snow."""
import math
import os
import traceback
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT, FPS = "/Game/Trailer", 30
EAL = unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
log = open(ROOT + "Saved/BotTests/film.txt", "w")
V, R = unreal.Vector, unreal.Rotator
ANIMS = "/Game/Characters/Mannequins/Anims/Unarmed/"
WALK, JOG, IDLE = ANIMS + "Walk/MF_Unarmed_Walk_Fwd", ANIMS + "Jog/MF_Unarmed_Jog_Fwd", ANIMS + "MM_Idle"
SWING, CHARGE = ANIMS + "Attack/MM_Attack_03", ANIMS + "Attack/MM_ChargedAttack"
PACE = {}
for line in open(ROOT + "Saved/BotTests/film_setup.txt"):
    if line.startswith("CLIP") and "cm/s" in line:
        w = line.split(); PACE[w[1].split(".")[0]] = float(w[3])
KIND = {"hero": ("/Game/Trailer/SK_ScarecrowFilm", 1.0, 34), "elf_a": ("/Game/Art/Elves/SK_ElfA", .72, 32), "elf_b": ("/Game/Art/Elves/SK_ElfB", .72, 32), "santa": ("/Game/Art/Elves/SK_Santa", 1.9, 36)}
POST = (-2300, 500)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
snow = next(a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a.get_actor_label() == "NIGHT_Snow")
known = {}


def ground(x, y):
    k = (round(x / 10), round(y / 10))
    if k not in known:
        others = [a for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors() if a != snow] if not known else ground.others
        ground.others = others
        hit = unreal.SystemLibrary.line_trace_single(world, V(x, y, 2500), V(x, y, -1500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, others, unreal.DrawDebugTrace.NONE, True)
        known[k] = hit.to_tuple()[4].z if hit else 0.0
    return known[k]


def ease(t):
    return t * t * (3 - 2 * t)


def at(keys, t, smooth=True):
    """Value at a time from [(time, value or tuple), ...]"""
    if t <= keys[0][0]: return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            f = (t - a) / (b - a); f = ease(f) if smooth else f
            return tuple(p + (q - p) * f for p, q in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * f
    return keys[-1][1]


def breath(t, seed, slow=1.0):
    """A hand holding the camera: slow, never quite still"""
    return sum(math.sin(t * slow * f + seed * (3.1 + i)) * a for i, (f, a) in enumerate(((.9, .5), (1.7, .3), (3.3, .14), (5.9, .06))))


def curve(section, channel, keys):
    c = section.get_all_channels()[channel]
    for f, v in keys: c.add_key(unreal.FrameNumber(int(f)), float(v), 0.0, unreal.MovieSceneTimeUnit.DISPLAY_RATE, unreal.MovieSceneKeyInterpolation.LINEAR)


def track(binding, kind, name, start, end):
    t = binding.add_track(kind); t.set_property_name_and_path(name.split(".")[-1], name)
    s = t.add_section(); s.set_range(start, end); return s


PRE = 40  # frames that run before the shot, so that snow, light and walking have settled


def build(name, spec):
    path = OUT + "/" + name
    if EAL.does_asset_exist(path): EAL.delete_asset(path)
    seq = TOOLS.create_asset(name, OUT, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(FPS, 1)); last = int(round(spec["time"] * FPS))
    seq.set_playback_start(0); seq.set_playback_end(last)
    frames = range(-PRE, last + 3)

    def moves(binding, where, still=False):
        s = binding.add_track(unreal.MovieScene3DTransformTrack).add_section(); s.set_range(-PRE, last + 3)
        rows = [(f, where(f / FPS)) for f in ([0] if still else frames)]
        for c in range(9): curve(s, c, [(f, r[c]) for f, r in rows])

    def floats(binding, props):
        for prop, keys in props.items():
            keys = keys if isinstance(keys, list) else [(0, keys)]
            s = track(binding, unreal.MovieSceneFloatTrack, prop, -PRE, last + 3)
            curve(s, 0, [(f, at(keys, f / FPS)) for f in frames])

    # the lens
    cam = seq.add_spawnable_from_class(unreal.RevoltLens); lens = cam.get_object_template().get_editor_property("camera_component")
    film = unreal.CameraFilmbackSettings(); film.set_editor_property("sensor_width", 36.0); film.set_editor_property("sensor_height", 20.25); lens.set_editor_property("filmback", film)
    lens.set_editor_property("current_focal_length", spec["mm"]); lens.set_editor_property("current_aperture", spec.get("f", 2.8))
    focus = lens.get_editor_property("focus_settings"); focus.set_editor_property("focus_method", unreal.CameraFocusMethod.MANUAL); lens.set_editor_property("focus_settings", focus)
    look = lens.get_editor_property("post_process_settings")
    for k, v in {"motion_blur_amount": .5, "motion_blur_max": 5.0, "vignette_intensity": .55, "bloom_intensity": .75, **spec.get("grade", {})}.items():
        look.set_editor_property("override_" + k, True); look.set_editor_property(k, v)
    lens.set_editor_property("post_process_settings", look)
    hand, seed = spec.get("hand", 1.0), sum(map(ord, name))

    def eye(t):
        x, y, h = at(spec["eye"], t, len(spec["eye"]) > 2); return x + breath(t, seed) * 1.5 * hand, y + breath(t, seed + 7) * 1.5 * hand, ground(x, y) + h + breath(t, seed + 13) * 1.2 * hand

    def aim(t):
        x, y, h = at(spec["aim"], t, len(spec["aim"]) > 2); return x, y, ground(x, y) + h

    def camera(t):
        p, q = eye(t), aim(t); dx, dy, dz = (b - a for a, b in zip(p, q))
        return (*p, breath(t, seed + 21) * .12 * hand + at(spec.get("roll", [(0, 0.0)]), t), math.degrees(math.atan2(dz, math.hypot(dx, dy))) + breath(t, seed + 31) * .16 * hand, math.degrees(math.atan2(dy, dx)) + breath(t, seed + 41) * .16 * hand, 1, 1, 1)
    # keep the heading from jumping by a full turn
    old = [None]
    def steady(t):
        c = list(camera(t))
        if old[0] is not None:
            while c[5] - old[0] > 180: c[5] -= 360
            while c[5] - old[0] < -180: c[5] += 360
        old[0] = c[5]; return c
    moves(cam, steady)
    sharp = spec.get("focus")
    s = track(cam, unreal.MovieSceneFloatTrack, "Focus", -PRE, last + 3)
    def distance(t):
        q = aim(t)
        if sharp: x, y, h = at(sharp, t); q = (x, y, ground(x, y) + h)
        return math.dist(eye(t), q)
    curve(s, 0, [(f, distance(f / FPS)) for f in frames])
    cut = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section(); cut.set_range(-PRE, last + 3); cut.set_camera_binding_id(seq.get_binding_id(cam))

    # the set
    stage = seq.add_spawnable_from_class(unreal.RevoltFilmSet); d = stage.get_object_template(); given = dict(spec.get("set", {}))
    d.set_editor_property("storm", given.pop("storm", False))
    if "trail" in given: d.set_editor_property("trail", [V(x, y, 0) for x, y in given.pop("trail")])
    moves(stage, lambda t: (*given.get("from", POST), 0, 0, 0, 0, 1, 1, 1), True); given.pop("from", None); floats(stage, given)

    # the cast
    for n, who in enumerate(spec.get("cast", ())):
        mesh, size, boot = KIND[who["who"]]; size *= who.get("size", 1.0)
        b = seq.add_spawnable_from_class(unreal.RevoltExtra); b.set_display_name("%s %d" % (who["who"], n)); d = b.get_object_template()
        d.get_editor_property("body").set_skeletal_mesh_asset(unreal.load_asset("/Game/Art/Hero/SK_Scarecrow" if who["who"] == "hero" and who.get("scythe", True) else mesh)); d.set_editor_property("boot_length", boot)
        d.set_editor_property("hold_root", who.get("hold", True))
        if who["who"] == "hero" and who.get("scythe", True): d.get_editor_property("held").set_editor_property("static_mesh", unreal.load_asset("/Game/Art/Hero/scythe")); d.set_editor_property("grip", getattr(unreal.RevoltMove, who.get("grip", "REAPER")))
        spot = who["at"] if isinstance(who["at"], list) else [(0, who["at"])]
        clip = who.get("clip", IDLE); pace = PACE.get(clip, 0.0) * size

        def place(t, spot=spot, size=size, up=who.get("up", 0)):
            x, y, yaw = at(spot, t, False); return x, y, ground(x, y) + up, 0, 0, yaw, size, size, size
        # a walk goes on before and after the shot at the same speed
        if len(spot) > 1 and who.get("through", True):
            (a, p), (b2, q) = spot[0], spot[1]; k = (PRE / FPS + .2) / (b2 - a); spot.insert(0, (a - PRE / FPS - .2, (p[0] - (q[0] - p[0]) * k, p[1] - (q[1] - p[1]) * k, p[2])))
        moves(b, place, len(spot) == 1)
        rate = who.get("rate")
        if rate is None:
            v = math.dist(spot[1][1][:2], spot[2][1][:2]) / (spot[2][0] - spot[1][0]) if len(spot) > 2 else 0
            rate = v / pace if pace > 20 and v else 1.0
        tr = b.add_track(unreal.MovieSceneSkeletalAnimationTrack); clips = who.get("clips", [(-PRE / FPS, clip, rate, who.get("skip", n * .37))])
        for i, (t0, c, r, skip) in enumerate(clips):
            s = tr.add_section(); s.set_range(int(t0 * FPS), int(clips[i + 1][0] * FPS) if i + 1 < len(clips) else last + 3)
            p = s.get_editor_property("params"); p.set_editor_property("animation", unreal.load_asset(c))
            w = unreal.MovieSceneTimeWarpVariant(); w.set_fixed_play_rate(r); p.set_editor_property("play_rate", w)
            p.set_editor_property("first_loop_start_frame_offset", unreal.FrameNumber(int(skip * seq.get_tick_resolution().numerator))); s.set_editor_property("params", p)
        floats(b, who.get("do", {}))
        if who.get("ghost"):
            s = track(b, unreal.MovieSceneBoolTrack, "bGhost", -PRE, last + 3); c = s.get_all_channels()[0]; c.set_default(True)
            if who["ghost"] is not True: c.add_key(unreal.FrameNumber(-PRE), True); c.add_key(unreal.FrameNumber(int(who["ghost"] * FPS)), False)  # unseen until then

    for mesh, x, y, h, yaw in spec.get("props", ()):
        b = seq.add_spawnable_from_class(unreal.StaticMeshActor); c = b.get_object_template().get_editor_property("static_mesh_component"); c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); c.set_editor_property("static_mesh", unreal.load_asset(mesh))
        moves(b, lambda t: (x, y, ground(x, y) + h, 0, 0, yaw, 1, 1, 1), True)

    # (from, to, candela, colour, cone, softness)
    for lamp in spec.get("lights", ()):
        b = seq.add_spawnable_from_class(unreal.SpotLight); c = b.get_object_template().get_editor_property("spot_light_component")
        c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE); c.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS); c.set_editor_property("intensity", lamp["cd"])
        c.set_light_color(unreal.LinearColor(*lamp["rgb"])); c.set_editor_property("outer_cone_angle", lamp.get("cone", 35)); c.set_editor_property("inner_cone_angle", lamp.get("cone", 35) * .4)
        c.set_editor_property("source_radius", lamp.get("soft", 25)); c.set_editor_property("attenuation_radius", lamp.get("reach", 1600)); c.set_editor_property("volumetric_scattering_intensity", lamp.get("haze", .4))
        (x, y, h), (u, w, g) = lamp["from"], lamp["to"]; z, q = ground(x, y) + h, ground(u, w) + g
        moves(b, lambda t: (x, y, z, 0, math.degrees(math.atan2(q - z, math.hypot(u - x, w - y))), math.degrees(math.atan2(w - y, u - x)), 1, 1, 1), True)
    EAL.save_loaded_asset(seq, False)
    log.write("%s %d frames, %d bindings\n" % (name, last, len(seq.get_bindings())))
    return seq


MOON, WARM, RED, FIRE = (.45, .65, 1.0), (1.0, .55, .22), (1.0, .08, .04), (1.0, .42, .12)
PX, PY = POST
exec(open(ROOT + "Tools/film_shots.py").read())
if os.path.exists(ROOT + "Saved/BotTests/film_extra.py"): exec(open(ROOT + "Saved/BotTests/film_extra.py").read())  # shots being tried out

try: only = open(ROOT + "Saved/BotTests/film_only.txt").read().split()
except OSError: only = []
for name, spec in SHOTS.items():
    if only and name not in only: continue
    if EAL.does_asset_exist(OUT + "/Q_" + name): EAL.delete_asset(OUT + "/Q_" + name)
    try: build(name, spec)
    except Exception as e:
        log.write("FAILED %s\n%s\n" % (name, traceback.format_exc()))

# two queues: a rough look with a few small frames of each shot, and the real thing
for queue, size, samples, step, steps_dir in (("Q_Look", (1280, 720), 1, 1, "look"), ("Q_Film", (2560, 1440), 8, 1, "film")):
    if EAL.does_asset_exist(OUT + "/" + queue): EAL.delete_asset(OUT + "/" + queue)
    q = TOOLS.create_asset(queue, OUT, unreal.MoviePipelineQueue, None)
    for name in SHOTS:
        if only and name not in only or not EAL.does_asset_exist(OUT + "/" + name): continue
        job = q.allocate_new_job(unreal.MoviePipelineExecutorJob); job.set_editor_property("sequence", unreal.SoftObjectPath("%s/%s.%s" % (OUT, name, name)))
        job.set_editor_property("map", unreal.SoftObjectPath("/Game/Revolt/Lvl_Village.Lvl_Village")); job.set_editor_property("job_name", name); c = job.get_configuration()
        o = c.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting); o.set_editor_property("output_resolution", unreal.IntPoint(*size)); o.set_editor_property("output_directory", unreal.DirectoryPath(ROOT + "Saved/Trailer/" + steps_dir + "/" + name)); o.set_editor_property("file_name_format", "{frame_number}")
        if queue == "Q_Look": o.set_editor_property("output_frame_step", max(1, int(SHOTS[name]["time"] * FPS / SHOTS[name].get("looks", 4))))
        c.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase); c.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_JPG if queue == "Q_Look" else unreal.MoviePipelineImageSequenceOutput_PNG)
        a = c.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting); a.set_editor_property("temporal_sample_count", samples); a.set_editor_property("spatial_sample_count", 1)
        a.set_editor_property("use_camera_cut_for_warm_up", True); a.set_editor_property("render_warm_up_frames", True); a.set_editor_property("engine_warm_up_count", 16); a.set_editor_property("render_warm_up_count", 16)
        g = c.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting); g.set_editor_property("cinematic_quality_settings", queue == "Q_Film")  # film_queue.py adds the texture setting for the final run
        k = c.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
        for n, v in {"r.Nanite.Tessellation": 0, "r.ScreenPercentage": 100, "r.DepthOfFieldQuality": 4, "r.MotionBlurQuality": 4, "r.SecondaryScreenPercentage.GameViewport": 100}.items(): k.add_or_update_console_variable(n, float(v))
    EAL.save_loaded_asset(q, False); log.write("%s %d jobs\n" % (queue, len(q.get_jobs())))
log.close()
