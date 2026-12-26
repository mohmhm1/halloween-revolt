"""Imports the blood picture and makes the materials for blood and for the scythe's trail, in /Game/Revolt/VFX.
Run after make_blood.py, in the open editor (python3 Tools/mcp.py py Tools/import_blood.py) or with UnrealEditor-Cmd -run=pythonscript -AllowCommandletRendering"""
import os
import unreal as u

MEL, EAL = u.MaterialEditingLibrary, u.EditorAssetLibrary
TOOLS, FOLDER, P = u.AssetToolsHelpers.get_asset_tools(), "/Game/Revolt/VFX", u.MaterialProperty
task = u.AssetImportTask()
task.filename = os.path.join(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()), "Art/Generated/blood_splats.png")
task.destination_path, task.destination_name = FOLDER, "T_Blood"
task.automated = task.replace_existing = task.save = True
TOOLS.import_asset_tasks([task])
blood = u.load_asset(FOLDER + "/T_Blood")
blood.set_editor_property("srgb", False)
blood.set_editor_property("compression_settings", u.TextureCompressionSettings.TC_MASKS)
blood.set_editor_property("never_stream", True)  # or the first stain is a black square for one picture
EAL.save_loaded_asset(blood, False)


class Mat:
    def __init__(self, name, **settings):
        if EAL.does_asset_exist(f"{FOLDER}/{name}"): EAL.delete_asset(f"{FOLDER}/{name}")
        self.name, self.m, self.y = name, TOOLS.create_asset(name, FOLDER, u.Material, u.MaterialFactoryNew()), 0
        for k, v in settings.items(): self.m.set_editor_property(k, v)

    def node(self, kind, **settings):
        self.y += 130; e = MEL.create_material_expression(self.m, getattr(u, "MaterialExpression" + kind), -900, self.y)
        for k, v in settings.items(): e.set_editor_property(k, v)
        return e

    def number(self, name, value): return self.node("ScalarParameter", parameter_name=name, default_value=value)
    def colour(self, r, g, b): return self.node("Constant3Vector", constant=u.LinearColor(r, g, b))

    def code(self, text, size=1, **inputs):
        c = self.node("Custom", code=text, output_type=getattr(u.CustomMaterialOutputType, "CMOT_FLOAT%d" % size))
        pins = []
        for n in inputs: pin = u.CustomInput(); pin.set_editor_property("input_name", n); pins.append(pin)
        c.set_editor_property("inputs", pins)
        for n, e in inputs.items(): assert MEL.connect_material_expressions(e, "", c, n), n
        return c

    def out(self, e, prop): assert MEL.connect_material_property(e, "", prop), prop
    def save(self, *usages):
        for x in usages: MEL.set_material_usage(self.m, x)
        MEL.recompile_material(self.m); print("BLOOD saved", self.name, EAL.save_loaded_asset(self.m, False))


USE, BLEND, UNLIT = u.MaterialUsage, u.BlendMode, u.MaterialShadingModel.MSM_UNLIT
INK = "float3 thin = float3(0.33, 0.012, 0.010), thick = float3(0.085, 0.0016, 0.0013); return lerp(thin, thick, saturate(H * H * 1.1));"

# Stains on the snow. Tile picks one of the eight shapes; Fade takes it away.
m = Mat("M_BloodStain", material_domain=u.MaterialDomain.MD_DEFERRED_DECAL, blend_mode=BLEND.BLEND_TRANSLUCENT)
uv = m.code("float t = floor(Tile + 0.5); return (UV * 0.99 + 0.005 + float2(fmod(t, 4), floor(t / 4))) / float2(4, 2);", 2, UV=m.node("TextureCoordinate"), Tile=m.number("Tile", 0))
tex = m.node("TextureSample", texture=blood, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS); MEL.connect_material_expressions(uv, "", tex, "UVs")
h = m.node("ComponentMask", r=True, g=False, b=False, a=False); MEL.connect_material_expressions(tex, "RGB", h, "")
m.out(m.code(INK, 3, H=h), P.MP_BASE_COLOR)
m.out(m.code("return saturate(H * 3.0) * Fade;", 1, H=h, Fade=m.number("Fade", 1)), P.MP_OPACITY)
m.out(m.code("return lerp(0.55, 0.12, saturate(H * 1.4));", 1, H=h), P.MP_ROUGHNESS)
m.save()

# Drops in the air
m = Mat("M_BloodDrop"); m.out(m.colour(.12, .003, .002), P.MP_BASE_COLOR); m.out(m.node("Constant", r=.12), P.MP_ROUGHNESS)
m.save(USE.MATUSAGE_INSTANCED_STATIC_MESHES)

# The mist that hangs for a moment. Custom number 0 on each copy is how faded it is.
m = Mat("M_BloodMist", blend_mode=BLEND.BLEND_TRANSLUCENT, shading_model=UNLIT, two_sided=True)
tex = m.node("TextureSample", texture=blood, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS)
g = m.node("ComponentMask", r=False, g=True, b=False, a=False); MEL.connect_material_expressions(tex, "RGB", g, "")
m.out(m.colour(.05, .0015, .001), P.MP_EMISSIVE_COLOR)
m.out(m.code("float r = length(UV * 2 - 1); return saturate(1 - r) * saturate(G * 2.4 - 0.7) * Left * 0.75;", 1, UV=m.node("TextureCoordinate"), G=g, Left=m.node("PerInstanceCustomData", data_index=0, const_default_value=1.0)), P.MP_OPACITY)
m.save(USE.MATUSAGE_INSTANCED_STATIC_MESHES)

# Spatter laid over a body or the blade. Wet: 0 clean, 1 drenched.
m = Mat("M_BloodSpatter", blend_mode=BLEND.BLEND_TRANSLUCENT, translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
where = m.code("return UV * Size * float2(0.5, 1) + Seed * float2(0.37, 0.61);", 2, UV=m.node("TextureCoordinate"), Size=m.number("Size", 2.5), Seed=m.number("Seed", 0))
tex = m.node("TextureSample", texture=blood, sampler_type=u.MaterialSamplerType.SAMPLERTYPE_MASKS); MEL.connect_material_expressions(where, "", tex, "UVs")
g = m.node("ComponentMask", r=False, g=True, b=False, a=False); MEL.connect_material_expressions(tex, "RGB", g, "")
h = m.code("return saturate((G - lerp(0.95, 0.42, Wet)) * 7);", 1, G=g, Wet=m.number("Wet", 0))
m.out(m.code(INK, 3, H=h), P.MP_BASE_COLOR); m.out(m.code("return H * 0.92;", 1, H=h), P.MP_OPACITY); m.out(m.node("Constant", r=.2), P.MP_ROUGHNESS)
m.save(USE.MATUSAGE_SKELETAL_MESH, USE.MATUSAGE_NANITE)

# The ember trail behind a combination attack. Head: where the blade is, in turns. Span: how long the tail is.
m = Mat("M_Trail", blend_mode=BLEND.BLEND_ADDITIVE, shading_model=UNLIT, two_sided=True)
t = m.code("""float2 p = UV * 2 - 1; float r = length(p);
float behind = frac((Head - atan2(p.y, p.x) / 6.2831853) * Way);
float tail = saturate(1 - behind / max(Span, 0.01));
float edge = (0.12 * smoothstep(0.55, 0.9, r) + smoothstep(0.86, 0.95, r)) * smoothstep(1.0, 0.965, r);
return edge * tail * tail * Fade;""", 1, UV=m.node("TextureCoordinate"), Head=m.number("Head", 0), Way=m.number("Way", 1), Span=m.number("Span", .5), Fade=m.number("Fade", 1))
m.out(m.code("return lerp(float3(0.5, 0.07, 0.01), float3(1.3, 0.5, 0.14), T) * T * 0.75;", 3, T=t), P.MP_EMISSIVE_COLOR)
m.save()
