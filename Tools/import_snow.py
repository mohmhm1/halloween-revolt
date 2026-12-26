"""Makes everything RevoltSnow.cpp uses, in /Game/Revolt/VFX: the boot stamp, the picture that collects footprints, the flakes and their material.
Run after make_snow.py with UnrealEditor-Cmd -run=pythonscript -AllowCommandletRendering, then import_terrain.py for the ground that shows the prints."""
import os
import random
import unreal as u

MEL, EAL = u.MaterialEditingLibrary, u.EditorAssetLibrary
TOOLS, FOLDER, P = u.AssetToolsHelpers.get_asset_tools(), "/Game/Revolt/VFX", u.MaterialProperty
FLAKES = 14000

task = u.AssetImportTask()
task.filename = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), "Art/Generated/boot.png")
task.destination_path, task.destination_name = FOLDER, "T_Boot"
task.automated = task.replace_existing = task.save = True
TOOLS.import_asset_tasks([task])
boot = u.load_asset(FOLDER + "/T_Boot")
for k, v in {"srgb": False, "compression_settings": u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP, "address_x": u.TextureAddress.TA_CLAMP, "address_y": u.TextureAddress.TA_WRAP}.items():
    boot.set_editor_property(k, v)
EAL.save_loaded_asset(boot, False)

tracks = u.load_asset(FOLDER + "/T_Tracks") if EAL.does_asset_exist(FOLDER + "/T_Tracks") else TOOLS.create_asset("T_Tracks", FOLDER, u.TextureRenderTarget2D, u.TextureRenderTargetFactoryNew())
for k, v in {"size_x": 4096, "size_y": 4096, "render_target_format": u.TextureRenderTargetFormat.RTF_RG8, "clear_color": u.LinearColor(0, 0, 0, 0),
             "address_x": u.TextureAddress.TA_CLAMP, "address_y": u.TextureAddress.TA_CLAMP}.items():
    tracks.set_editor_property(k, v)
EAL.save_loaded_asset(tracks, False)

name = "M_Snowflake"
mat = u.load_asset(f"{FOLDER}/{name}") if EAL.does_asset_exist(f"{FOLDER}/{name}") else TOOLS.create_asset(name, FOLDER, u.Material, u.MaterialFactoryNew())
MEL.delete_all_material_expressions(mat)
for k, v in {"blend_mode": u.BlendMode.BLEND_TRANSLUCENT, "two_sided": True, "translucency_lighting_mode": u.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL,
             "translucency_pass": u.MaterialTranslucencyPass.MTP_AFTER_MOTION_BLUR}.items():
    mat.set_editor_property(k, v)
row = 0


def node(kind, **settings):
    global row
    row += 130; e = MEL.create_material_expression(mat, getattr(u, "MaterialExpression" + kind), -900, row)
    for k, v in settings.items(): e.set_editor_property(k, v)
    return e


def join(a, pin, b, into): assert MEL.connect_material_expressions(a, pin, b, into), (pin, into)


def code(text, size, extra=(), **inputs):
    kind = lambda n: getattr(u.CustomMaterialOutputType, "CMOT_FLOAT%d" % n)
    c = node("Custom", code=text, output_type=kind(size)); pins = []
    for n in inputs: pin = u.CustomInput(); pin.set_editor_property("input_name", n); pins.append(pin)
    c.set_editor_property("inputs", pins)
    outs = []
    for n, s in extra: o = u.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", kind(s)); outs.append(o)
    if outs: c.set_editor_property("additional_outputs", outs)
    for n, e in inputs.items(): join(e, "", c, n)
    return c


# Where each flake is. Every flake lives in a box that slides along with the view and wraps round, near ones in a small box, far ones in a big one.
fly = code("""
float3 cam = LWCToFloat(Cam), here = LWCToFloat(Here);
float t = Drift.w, layer = Q.y;
float3 box = layer < 0.16 ? float3(620, 620, 420) : (layer < 0.52 ? float3(2100, 2100, 1300) : float3(5600, 5600, 2300));
float big = frac(Q.y * 91.7), fi = frac(Q.y * 37.3) * 6.2831853, rate = lerp(2.6, 1.3, frac(S.x * 53.1));
float size = lerp(0.26, 0.80, big * big);                 // half the width in cm: mostly small, a few fat clumps
float fall = lerp(62, 135, 0.35 * frac(S.y * 71.3) + 0.65 * big);
float carry = lerp(1.25, 0.85, big);                       // light ones ride the wind further
float3 p = float3(S, Q.x) * box + float3(Drift.xy * carry, -fall * t);
// eddies: neighbours swirl together
float3 w = 6.2831853 * p / box;
p += float3(sin(w.y * 2 + t * 0.7) + 0.5 * sin(w.z * 3 - t * 1.1), sin(w.x * 2 - t * 0.6) + 0.5 * sin(w.z * 2 + t * 0.9), 0.6 * sin(w.x * 3 + w.y * 2 + t * 0.8)) * lerp(16, 34, saturate(Wind.w - 0.5));
// each one's own flutter
p += float3(sin(rate * t + fi), cos(rate * 1.13 * t + fi * 2), 0.35 * sin(rate * 2 * t + fi)) * lerp(9, 3, big);
float3 ahead = View.ViewForward * box * 0.36;
float3 mid = cam + ahead, rel = p - mid;
rel -= box * floor(rel / box + 0.5);
float3 at = mid + rel, toEye = cam - at; float d = max(length(toEye), 1.0); toEye /= d;
float edge = saturate((1 - max(max(abs(rel.x) / box.x, abs(rel.y) / box.y), abs(rel.z) / box.z) * 2) * 6);
float shown = saturate((Wind.w - frac(Q.y * 173.9 + S.x)) * 12);
float close = saturate((d - 45) / 60);
// near the lens a flake is out of focus: wider, softer and thinner
float blur = 1.25 * saturate(1 - d / 420), least = d * 0.00062;
float r = max(size + blur, least);
float strength = edge * shown * close * pow(size / r, 1.35) * (blur > 0 ? 1.15 : 1);
// moving snow is drawn a little long, the way a camera sees it
float3 v = float3(Wind.xy * carry, -fall) - float3(0, 0, 0); v -= toEye * dot(v, toEye); float speed = max(length(v), 1.0);
float3 along = v / speed, across = normalize(cross(along, toEye));
float2 c = UV * 2 - 1;
float3 corner = along * c.y * (r + speed * 0.0065) + across * c.x * r;
if (strength < 0.004) corner = 0;
Look = float2(strength, saturate(blur / r));
return at + corner - here;
""", 3, extra=[("Look", 2)], UV=node("TextureCoordinate", coordinate_index=0), S=node("TextureCoordinate", coordinate_index=1), Q=node("TextureCoordinate", coordinate_index=2),
           Drift=node("VectorParameter", parameter_name="Drift", default_value=u.LinearColor(0, 0, 0, 0)), Wind=node("VectorParameter", parameter_name="Wind", default_value=u.LinearColor(40, 20, 0, .6)),
           Cam=node("CameraPositionWS"), Here=node("WorldPosition", world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS))
# a vector parameter's first pin leaves the fourth number out
for n in ("Drift", "Wind"):
    p = [e for e in MEL.get_inputs_for_material_expression(mat, fly) if isinstance(e, u.MaterialExpressionVectorParameter) and str(e.get_editor_property("parameter_name")) == n][0]
    join(p, "RGBA", fly, n)
assert MEL.connect_material_property(fly, "return", P.MP_WORLD_POSITION_OFFSET) or MEL.connect_material_property(fly, "", P.MP_WORLD_POSITION_OFFSET)
look = node("VertexInterpolator"); join(fly, "Look", look, "")
flake = code("""
float2 c = UV * 2 - 1; float a = atan2(c.y, c.x), r = length(c);
float ragged = r * (1 + 0.16 * sin(a * 3 + S.x * 40) + 0.10 * sin(a * 5 + S.y * 60));
float crisp = smoothstep(1.0, 0.25, ragged), soft = smoothstep(1.0, 0.72, r) * lerp(0.75, 1, r);
return saturate(lerp(crisp, soft * 0.8, Look.y) * Look.x);
""", 1, UV=node("TextureCoordinate", coordinate_index=0), S=node("TextureCoordinate", coordinate_index=1), Look=look)
MEL.connect_material_property(flake, "", P.MP_OPACITY)
MEL.connect_material_property(node("Constant3Vector", constant=u.LinearColor(.86, .90, .96)), "", P.MP_BASE_COLOR)
MEL.connect_material_property(node("Constant3Vector", constant=u.LinearColor(.020, .025, .034)), "", P.MP_EMISSIVE_COLOR)
MEL.connect_material_property(node("Constant", r=1.0), "", P.MP_ROUGHNESS)
MEL.recompile_material(mat)
print("SNOW flake material", EAL.save_loaded_asset(mat, False))

random.seed(3)
points, corner, seed_a, seed_b, tris = [], [], [], [], []
for i in range(FLAKES):
    s = [random.random() for _ in range(4)]; n = i * 4
    for cx, cy in ((0, 0), (1, 0), (1, 1), (0, 1)):
        points.append(u.Vector(s[0] * 400 + cx, s[1] * 400 + cy, s[2] * 400)); corner.append(u.Vector2D(cx, cy)); seed_a.append(u.Vector2D(s[0], s[1])); seed_b.append(u.Vector2D(s[2], s[3]))
    tris += [u.IntVector(n, n + 1, n + 2), u.IntVector(n, n + 2, n + 3)]
b = u.GeometryScriptSimpleMeshBuffers()
for k, v in {"vertices": points, "uv0": corner, "uv1": seed_a, "uv2": seed_b, "triangles": tris}.items(): b.set_editor_property(k, v)
dyn = u.new_object(u.DynamicMesh); u.GeometryScript_MeshEdits.append_buffers_to_mesh(dyn, b, 0)
if EAL.does_asset_exist(FOLDER + "/SM_Snowflakes"): EAL.delete_asset(FOLDER + "/SM_Snowflakes")
o = u.GeometryScriptCreateNewStaticMeshAssetOptions()
for k, v in {"enable_recompute_normals": True, "enable_recompute_tangents": False, "enable_nanite": False, "enable_collision": False}.items(): o.set_editor_property(k, v)
u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn, FOLDER + "/SM_Snowflakes", o)
sm = u.load_asset(FOLDER + "/SM_Snowflakes")
sub = u.EditorStaticMeshLibrary
s = sub.get_lod_build_settings(sm, 0); s.set_editor_property("use_full_precision_u_vs", True); s.set_editor_property("generate_lightmap_u_vs", False); s.set_editor_property("remove_degenerates", False); sub.set_lod_build_settings(sm, 0, s)
sm.set_editor_property("positive_bounds_extension", u.Vector(20000, 20000, 20000)); sm.set_editor_property("negative_bounds_extension", u.Vector(20000, 20000, 20000))
sm.set_material(0, mat); EAL.save_loaded_asset(sm, False)
u.log_warning("SNOW done: %d corners, %d sets of UVs, reach %s" % (sub.get_number_verts(sm, 0), sub.get_num_uv_channels(sm, 0), sm.get_bounds().box_extent))
