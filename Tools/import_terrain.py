"""Builds SM_SnowTerrain and its snow material. The ground also shows the footprints that RevoltSnow.cpp stamps into /Game/Revolt/VFX/T_Tracks (made by import_snow.py).
Run after make_terrain.py with UnrealEditor-Cmd -run=pythonscript -AllowCommandletRendering. REVOLT_ONLY=material remakes the material alone."""
import glob
import json
import os
import unreal

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Art/")
OUT = "/Game/Art/Terrain"
MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
SNOW = "/Game/Art/Snow/Fresh_Snow_ugkieimdy_8K_"

task = unreal.AssetImportTask()
task.filename, task.destination_path = sorted(glob.glob(ART + "Fab/snow/Fresh_Snow_ugkieimdy_*_Displacement.jpg"))[0], "/Game/Art/Snow"
task.destination_name = "Fresh_Snow_ugkieimdy_8K_Displacement"   # the project uses this name whatever size you downloaded
task.automated = task.replace_existing = task.save = True
TOOLS.import_asset_tasks([task])
for name in ("Displacement", "Roughness"):
    t = unreal.load_asset(SNOW + name)
    t.set_editor_property("srgb", False)
    t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
    EAL.save_loaded_asset(t, False)

mat = unreal.load_asset(OUT + "/M_SnowTerrain") if EAL.does_asset_exist(OUT + "/M_SnowTerrain") else TOOLS.create_asset("M_SnowTerrain", OUT, unreal.Material, unreal.MaterialFactoryNew())
MEL.delete_all_material_expressions(mat)


def E(kind, x, y):
    return MEL.create_material_expression(mat, getattr(unreal, "MaterialExpression" + kind), x, y)


def link(a, pin, b, into):
    if not MEL.connect_material_expressions(a, pin, b, into):
        raise RuntimeError("no link %s.%s -> %s.%s" % (a.get_name(), pin, b.get_name(), into))


def number(v, x, y):
    n = E("Constant", x, y); n.set_editor_property("r", v); return n


def colour(c, x, y):
    n = E("Constant3Vector", x, y); n.set_editor_property("constant", unreal.LinearColor(*c)); return n


def mix(a, ap, b, bp, t, tp, x, y):
    n = E("LinearInterpolate", x, y); link(a, ap, n, "A"); link(b, bp, n, "B"); link(t, tp, n, "Alpha"); return n


def times(a, ap, b, bp, x, y):
    n = E("Multiply", x, y); link(a, ap, n, "A"); link(b, bp, n, "B"); return n


where = E("WorldPosition", -2200, 0)
flat = E("ComponentMask", -2000, 0)
for c, on in (("r", True), ("g", True), ("b", False), ("a", False)):
    flat.set_editor_property(c, on)
link(where, "", flat, "")


def uv(size, y):
    n = E("Divide", -1800, y); n.set_editor_property("const_b", size); link(flat, "", n, "A"); return n


def tex(name, coords, kind, y):
    n = E("TextureSample", -1500, y)
    n.set_editor_property("texture", unreal.load_asset(SNOW + name))
    n.set_editor_property("sampler_type", getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + kind))
    link(coords, "", n, "UVs"); return n


near, far = uv(310.0, 0), uv(1370.0, 200)
paint = E("VertexColor", -1500, 1500)  # red = how trodden the snow is



def code(text, size, extra=(), **inputs):
    kind = lambda n: getattr(unreal.CustomMaterialOutputType, "CMOT_FLOAT%d" % n)
    c = E("Custom", -900, 1800 + 200 * len(text) % 900); c.set_editor_property("code", text); c.set_editor_property("output_type", kind(size)); pins = []
    for n in inputs:
        pin = unreal.CustomInput(); pin.set_editor_property("input_name", n); pins.append(pin)
    c.set_editor_property("inputs", pins); outs = []
    for n, size in extra:
        o = unreal.CustomOutput(); o.set_editor_property("output_name", n); o.set_editor_property("output_type", kind(size)); outs.append(o)
    if outs: c.set_editor_property("additional_outputs", outs)
    for n, (e, pin) in inputs.items(): link(e, pin, c, n)
    return c


# Footprints. T_Tracks: red = pressed in, green = pushed up. The look into each hollow is worked out by stepping along the view, so a print has real depth from any side.
tracks = E("TextureObject", -1500, 2000)
tracks.set_editor_property("texture", unreal.load_asset("/Game/Revolt/VFX/T_Tracks"))
tracks.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
press = code("""
float3 at = LWCToFloat(Where); float2 uv = at.xy / 5040.0 + 0.5;
Slope = 0;
if (any(abs(uv - 0.5) > 0.497)) return float2(0, 0);
const float deep = 8.0, texel = 1.0 / 4096.0;
float3 ray = -Eye; float2 slide = ray.xy / max(-ray.z, 0.22) * deep / 5040.0;
float2 a = uv; float before = 0, layer = 0; float hollow = Tracks.SampleLevel(TracksSampler, uv, 0).r;
if (hollow > 0.02)
{
    [loop] for (int i = 1; i <= 10; ++i)
    {
        layer = i / 10.0; float2 b = uv + slide * layer; float h = Tracks.SampleLevel(TracksSampler, b, 0).r;
        if (h <= layer) { float over = layer - h, under = max(hollow - before, 0.0001); a = lerp(a, b, under / (under + over)); break; }
        a = b; hollow = h; before = layer;
    }
}
float2 e = float2(texel, 0) * 0.9;
#define HIGH(p) dot(Tracks.SampleLevel(TracksSampler, p, 0).rg, float2(-deep, 3.2))
Slope = float2(HIGH(a + e.xy) - HIGH(a - e.xy), HIGH(a + e.yx) - HIGH(a - e.yx)) / (2 * 0.9 * 5040.0 * texel);
#undef HIGH
return Tracks.SampleLevel(TracksSampler, a, 0).rg;
""", 2, extra=[("Slope", 2)], Where=(where, ""), Eye=(E("CameraVectorWS", -1500, 2200), ""), Tracks=(tracks, ""))

# Clean snow, broken up at a larger scale. Where feet have been all day it is packed and grey-brown, under a thin new fall that each step presses away.
high = tex("Displacement", near, "MASKS", 760)
worn = code("float thin = saturate(Paint * 1.15 - 0.30 + (High - 0.5) * 1.1); return saturate(lerp(thin * 0.15, Paint * 0.8, smoothstep(0.25, 0.9, Press.x)) * (1 - Press.y * 0.9));", 1,
            Paint=(paint, "R"), High=(high, "R"), Press=(press, "return"))
colour_of = code("""
float3 clean = Base * float3(0.80, 0.87, 0.97) * lerp(0.72, 1.0, Broad);
float3 grit = lerp(float3(0.10, 0.105, 0.115), float3(0.40, 0.43, 0.48), High);
float3 c = lerp(clean, grit, Worn);
c = lerp(c, float3(0.80, 0.86, 0.95), Press.y * 0.7);          // fresh crumbs on the rim
return c * lerp(1, float3(0.50, 0.54, 0.62), smoothstep(0.1, 1, Press.x));   // packed, and shaded by its own walls
""", 3, Base=(tex("BaseColor", near, "COLOR", 0), "RGB"), Broad=(tex("Displacement", far, "MASKS", 500), "R"), High=(high, "R"), Worn=(worn, ""), Press=(press, "return"))
facing = code("float3 n = Bumps; n.xy = n.xy * (1 - 0.6 * saturate(Press.x * 1.5)) - Slope * 0.85; return normalize(n);", 3, Bumps=(tex("Normal", near, "NORMAL", 1000), "RGB"), Slope=(press, "Slope"), Press=(press, "return"))
P = unreal.MaterialProperty
for e, prop in ((colour_of, P.MP_BASE_COLOR), (facing, P.MP_NORMAL),
                (code("return lerp(lerp(0.88, 0.6, Worn), 0.7, Press.x * 0.6);", 1, Worn=(worn, ""), Press=(press, "return")), P.MP_ROUGHNESS),
                (code("return 1 - 0.55 * Press.x;", 1, Press=(press, "return")), P.MP_AMBIENT_OCCLUSION), (number(0.25, -500, 1300), P.MP_SPECULAR)):
    assert MEL.connect_material_property(e, "", prop) or MEL.connect_material_property(e, "return", prop), prop
# Raised detail from the scan itself, through Nanite tessellation
MEL.connect_material_property(tex("Displacement", near, "MASKS", 1250), "R", unreal.MaterialProperty.MP_DISPLACEMENT)
mat.set_editor_property("enable_tessellation", True)
scale = mat.get_editor_property("displacement_scaling")
scale.set_editor_property("magnitude", 7.0)
scale.set_editor_property("center", 0.5)
mat.set_editor_property("displacement_scaling", scale)
MEL.recompile_material(mat)
EAL.save_loaded_asset(mat, False)

if os.environ.get("REVOLT_ONLY") != "material":
    d = json.load(open(ART + "Generated/terrain.json"))
    b = unreal.GeometryScriptSimpleMeshBuffers()
    b.set_editor_property("vertices", [unreal.Vector(*p) for p in d["points"]])
    b.set_editor_property("uv0", [unreal.Vector2D(p[0] / 300, p[1] / 300) for p in d["points"]])
    b.set_editor_property("vertex_colors", [unreal.LinearColor(p, 0, 0, 1) for p in d["path"]])
    b.set_editor_property("triangles", [unreal.IntVector(*t) for t in d["tris"]])
    mesh = unreal.new_object(unreal.DynamicMesh)
    unreal.GeometryScript_MeshEdits.append_buffers_to_mesh(mesh, b, 0)
    if EAL.does_asset_exist(OUT + "/SM_SnowTerrain"):
        EAL.delete_asset(OUT + "/SM_SnowTerrain")
    o = unreal.GeometryScriptCreateNewStaticMeshAssetOptions()
    n = o.get_editor_property("nanite_settings")
    n.set_editor_property("enabled", True)
    for k, v in {"enable_recompute_normals": True, "enable_recompute_tangents": True, "enable_nanite": True, "enable_collision": True,
                 "collision_mode": unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE, "nanite_settings": n}.items():
        o.set_editor_property(k, v)
    print("TERRAIN", unreal.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(mesh, OUT + "/SM_SnowTerrain", o))
    sm = unreal.load_asset(OUT + "/SM_SnowTerrain")
    sm.set_material(0, mat)
    EAL.save_loaded_asset(sm, False)
    print("TERRAIN size", sm.get_bounds().box_extent, "nanite", sm.get_editor_property("nanite_settings").enabled)
