"""Swaps the toy pines for Quixel Megaplants: a decorated fir in the square and a spruce forest on the hills.
python3 Tools/mcp.py py Tools/forest.py"""
import math
import random
import unreal

ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
random.seed(8)
LIB = "/Game/Megaplant_Library/"
reg = unreal.AssetRegistryHelpers.get_asset_registry()
whole = [str(d.package_name) for d in reg.get_assets_by_path(LIB + "Tree_Norway_Spruce", True)
         if str(d.asset_class_path.asset_name) == "SkeletalMesh" and "/Instances/" not in str(d.package_name)]
meshes = sorted(((unreal.load_asset(p), p) for p in whole), key=lambda m: -m[0].get_bounds().box_extent.z)
tall = [m for m, p in meshes if m.get_bounds().box_extent.z * 2 > 500] or [meshes[0][0]]
print("FOREST using", [(p.split("/")[-1], int(m.get_bounds().box_extent.z * 2)) for m, p in meshes])

for a in ACT.get_all_level_actors():
    if a.get_actor_label().startswith(("pine_snow", "tree_decorated", "FOREST_")):
        ACT.destroy_actor(a)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 6000), unreal.Vector(x, y, -500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 True, [], unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else 0.0


def plant(name, mesh, x, y, height, solid=False):
    b = mesh.get_bounds()
    s = height / (b.box_extent.z * 2)
    a = ACT.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(x, y, ground(x, y) - 12 * s), unreal.Rotator(yaw=random.uniform(0, 360)))
    a.set_actor_label("FOREST_" + name)
    c = a.skeletal_mesh_component
    c.set_skeletal_mesh_asset(mesh)
    c.set_collision_profile_name("NoCollision")
    a.set_actor_scale3d(unreal.Vector(s, s, s))
    # Shadows cost half the frame. The far forest goes without; the main tree reuses its shadow instead of redrawing it.
    c.set_cast_shadow(solid)
    c.set_editor_property("shadow_cache_invalidation_behavior", unreal.ShadowCacheInvalidationBehavior.STATIC)
    if solid:
        t = ACT.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, 150))
        t.set_actor_label("FOREST_Trunk")
        t.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cylinder"))
        t.static_mesh_component.set_visibility(False)
        # As wide as the branches, so no one fights inside the tree. The game hides the tree when it blocks the view (ClearView).
        t.set_actor_scale3d(unreal.Vector(8, 8, 4)); t.tags = ["CameraIgnores"]; a.tags = ["VillageTree"]
    return a


plant("ChristmasTree", unreal.load_asset(LIB + "Tree_Nordmann_Fir/Tree_Nordmann_Fir_01/Tree_Nordmann_Fir_01_A_Decorated"), 0, 0, 1150, True)
spots = []
while len(spots) < 58:
    a, r = random.uniform(0, 2 * math.pi), 3220 + 3000 * random.random() ** 1.6
    x, y = math.cos(a) * r, math.sin(a) * r
    if all(math.hypot(x - u, y - v) > 300 for u, v in spots):
        spots.append((x, y))
        plant("Spruce", random.choice(tall), x, y, random.uniform(900, 1700))
print("FOREST planted", len(spots))
