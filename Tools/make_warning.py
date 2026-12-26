"""Makes M_Warning, the red mark the boss's attacks paint on the snow before they land.
Needs a renderer: run it in the open editor (python3 Tools/mcp.py py Tools/make_warning.py), or with UnrealEditor-Cmd -run=pythonscript -AllowCommandletRendering"""
import unreal

MEL, EAL = unreal.MaterialEditingLibrary, unreal.EditorAssetLibrary
FOLDER, NAME = "/Game/Revolt/VFX", "M_Warning"
if EAL.does_asset_exist(f"{FOLDER}/{NAME}"):
    EAL.delete_asset(f"{FOLDER}/{NAME}")
mat = unreal.AssetToolsHelpers.get_asset_tools().create_asset(NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_DEFERRED_DECAL)
mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)

uv = MEL.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0)
inputs = [("UV", uv)]
# Fill: how much of the wind-up is over. Strip: 0 draws a circle, 1 a lane. Fade: overall strength.
for i, (name, value) in enumerate((("Fill", 0.5), ("Strip", 0.0), ("Fade", 1.0))):
    p = MEL.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -900, 150 + 120 * i)
    p.set_editor_property("parameter_name", name); p.set_editor_property("default_value", value)
    inputs.append((name, p))
code = MEL.create_material_expression(mat, unreal.MaterialExpressionCustom, -500, 0)
code.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT1)
code.set_editor_property("code", """
float2 p = UV * 2 - 1;
float r = length(p);
float circle = saturate((1 - r) * 40) * (0.12 + 0.88 * saturate((r - 0.93) * 40) + 0.3 * saturate((Fill - r) * 30));
float side = abs(p.y), along = UV.x;  // a decal's UV.x runs along its Z axis
float lane = saturate((1 - side) * 20) * (0.12 + 0.88 * saturate((side - 0.88) * 20) + 0.3 * saturate((Fill - along) * 30));
return saturate(lerp(circle, lane, Strip)) * Fade;
""")
pins = []
for name, _ in inputs:
    pin = unreal.CustomInput(); pin.set_editor_property("input_name", name); pins.append(pin)
code.set_editor_property("inputs", pins)
for name, node in inputs:
    assert MEL.connect_material_expressions(node, "", code, name), name
red = MEL.create_material_expression(mat, unreal.MaterialExpressionConstant3Vector, -500, 300)
red.set_editor_property("constant", unreal.LinearColor(1.5, 0.035, 0.012))
glow = MEL.create_material_expression(mat, unreal.MaterialExpressionMultiply, -250, 200)
MEL.connect_material_expressions(code, "", glow, "A"); MEL.connect_material_expressions(red, "", glow, "B")
MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
MEL.connect_material_property(code, "", unreal.MaterialProperty.MP_OPACITY)
MEL.connect_material_property(red, "", unreal.MaterialProperty.MP_BASE_COLOR)
MEL.recompile_material(mat)
print("WARNING saved", EAL.save_loaded_asset(mat, False))
