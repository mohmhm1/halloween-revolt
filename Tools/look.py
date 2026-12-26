"""The night: snow terrain, sky, moon, fog, lamps and grading. Applies itself to the open village level and can be re-run any time.
python3 Tools/mcp.py py Tools/look.py"""
import math
import unreal

ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
MOVABLE = unreal.ComponentMobility.MOVABLE
V, R, C = unreal.Vector, unreal.Rotator, unreal.LinearColor
OLD = ("Ground", "Square", "NightSky", "Moonlight", "NightFill", "Mist", "NightLook", "TreeGlow", "DoorGlow", "LampLight", "Snowfall", "NIGHT_")

for a in ACT.get_all_level_actors():
    if a.get_actor_label().startswith(OLD):
        ACT.destroy_actor(a)


def add(kind, name, at=(0, 0, 0), turn=(0, 0, 0)):
    a = ACT.spawn_actor_from_class(kind, V(*at), R(roll=turn[0], pitch=turn[1], yaw=turn[2]))
    a.set_actor_label("NIGHT_" + name)
    return a


def put(thing, **values):
    for k, v in values.items():
        thing.set_editor_property(k, v)


ground = add(unreal.StaticMeshActor, "Snow")
ground.static_mesh_component.set_static_mesh(unreal.load_asset("/Game/Art/Terrain/SM_SnowTerrain"))
ground.static_mesh_component.set_collision_profile_name("BlockAll")

# Low moon behind the village, so drifts, roofs and characters get a cold rim and long shadows
moon = add(unreal.DirectionalLight, "Moon", (0, 0, 3000), (0, -21, 152))
m = moon.light_component
m.set_mobility(MOVABLE)
m.set_intensity(1.15)
m.set_light_color(C(0.42, 0.62, 1.0))
put(m, atmosphere_sun_light=True, light_source_angle=1.1, volumetric_scattering_intensity=1.4, dynamic_shadow_distance_movable_light=14000.0)

add(unreal.SkyAtmosphere, "Air")
clouds = add(unreal.VolumetricCloud, "Clouds")

fill = add(unreal.SkyLight, "SkyFill", (0, 0, 2000)).light_component
fill.set_mobility(MOVABLE)
put(fill, real_time_capture=True, intensity=1.0, lower_hemisphere_is_black=False, volumetric_scattering_intensity=0.6)

fog = add(unreal.ExponentialHeightFog, "Fog", (0, 0, -40)).component
put(fog, fog_density=0.05, fog_height_falloff=0.16, start_distance=0.0, fog_inscattering_luminance=C(0.004, 0.008, 0.018),
    enable_volumetric_fog=True, volumetric_fog_scattering_distribution=0.55, volumetric_fog_albedo=unreal.Color(r=205, g=218, b=240, a=255),
    volumetric_fog_extinction_scale=2.2, volumetric_fog_distance=7000.0)


def glow(name, at, candela, reach, kelvin, size, shadows=True, mist=1.0):
    p = add(unreal.PointLight, name, at).point_light_component
    p.set_mobility(MOVABLE)
    put(p, intensity_units=unreal.LightUnits.CANDELAS, use_temperature=True, temperature=kelvin, source_radius=size, soft_source_radius=size,
        volumetric_scattering_intensity=mist)
    p.set_intensity(candela)
    p.set_light_color(C(1, 1, 1))
    p.set_attenuation_radius(reach)
    p.set_cast_shadows(shadows)


for i in range(8):   # street lamps: small, hot, falling off fast, with haloes in the mist
    a = math.radians(i * 45 + 22.5)
    glow("Lamp%d" % i, (math.cos(a) * 1330, math.sin(a) * 1330, 318), 9, 1150, 2650, 7, shadows=False, mist=5.0)
for i, angle in enumerate((22, 68, 112, 158, 202, 248, 292, 338)):   # firelight spilling from the houses
    a, r = math.radians(angle), 2350 + (i % 2) * 180 - 470
    glow("Door%d" % i, (math.cos(a) * r, math.sin(a) * r, 170), 3.5, 720, 2400, 30, shadows=False, mist=2.5)
for i in range(3):   # the tree lights the middle of the square
    a = math.radians(i * 120 + 40)
    glow("Tree%d" % i, (math.cos(a) * 330, math.sin(a) * 330, 260 + i * 170), 6, 1200, 2700, 40, shadows=False, mist=2.5)

# The falling snow is not placed here: the game mode brings its own (RevoltSnow.cpp)

look = add(unreal.PostProcessVolume, "Grade")
put(look, unbound=True)
s = look.get_editor_property("settings")
for k, v in {
    "auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL, "auto_exposure_apply_physical_camera_exposure": False, "auto_exposure_bias": 1.0,
    "white_temp": 6100.0,
    "color_contrast": unreal.Vector4(1.12, 1.12, 1.12, 1), "color_saturation": unreal.Vector4(0.9, 0.9, 0.9, 1),
    "color_gain_shadows": unreal.Vector4(0.90, 0.98, 1.14, 1), "color_gain_highlights": unreal.Vector4(1.05, 1.0, 0.94, 1),
    "bloom_intensity": 0.55, "bloom_threshold": -1.0, "vignette_intensity": 0.35, "film_grain_intensity": 0.0, "sharpen": 0.5,
    "motion_blur_amount": 0.0, "ambient_occlusion_intensity": 0.6,
    "lumen_scene_lighting_quality": 1.0, "lumen_final_gather_quality": 1.0,
}.items():
    s.set_editor_property("override_" + k, True)
    s.set_editor_property(k, v)
look.set_editor_property("settings", s)
print("LOOK applied")
