"""Lays out the realistic village and removes the toy pieces. Safe to run again. python3 Tools/mcp.py py Tools/village.py"""
import math
import random
import unreal

ACT = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
random.seed(11)
H, F = "/Game/Art/Houses/%s/%s/StaticMeshes/%s", "/Game/Fab/Megascans/3D/"
MESH = {k: unreal.load_asset(H % (k, k, k)) for k in ("lamp", "bridge", "house_tower", "house_wide")}
for k, p in {"pile_a": "Snow_Pile_A_xgxhcjxqx/High/xgxhcjxqx_tier_1/StaticMeshes/xgxhcjxqx_tier_1", "pile_b": "Snow_Pile_B_xeslbfbqx/High/xeslbfbqx_tier_1/StaticMeshes/xeslbfbqx_tier_1",
             "bank": "Snow_Embankment_uhqffeyfa/High/uhqffeyfa_tier_1/StaticMeshes/uhqffeyfa_tier_1",
             "cobble": "Street_Cobblestone_sbeuj/Medium/sbeuj_tier_2/StaticMeshes/sbeuj_tier_2", "fence": "Modular_Wooden_Fence_xfrobaziy/Medium/xfrobaziy_tier_2/StaticMeshes/xfrobaziy_LOD0_TIER2_000",
             "post": "Modular_Wooden_Fence_xfrobaziy/Medium/xfrobaziy_tier_2/StaticMeshes/xfrobaziy_LOD0_TIER2_001"}.items():
    MESH[k] = unreal.load_asset(F + p)

lights, spruces, skip = {}, [], []
for a in ACT.get_all_level_actors():
    n = a.get_actor_label()
    if n.startswith(("VILLAGE_", "TMP_", "cabin", "fence_snow", "lantern_post", "bench_snow", "signpost")):
        ACT.destroy_actor(a)
    elif n.startswith(("NIGHT_Lamp", "NIGHT_Door")):
        lights[n[6:]] = a
    elif n.startswith("FOREST_"):
        spruces.append(a)
    elif n == "EdgeWall":
        skip.append(a)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single(world, unreal.Vector(x, y, 6000), unreal.Vector(x, y, -500), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
                                                 True, skip, unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z if hit else 0.0


def put(kind, name, x, y, z, yaw=0.0, s=1.0, solid=False, shadow=True, tip=0.0):
    a = ACT.spawn_actor_from_object(MESH[kind], unreal.Vector(x, y, z), unreal.Rotator(pitch=tip, yaw=yaw))
    a.set_actor_label("VILLAGE_" + name); a.set_actor_scale3d(unreal.Vector(*(s if isinstance(s, tuple) else (s, s, s))))
    c = a.static_mesh_component
    if not solid:
        c.set_collision_profile_name("NoCollision"); c.set_editor_property("can_ever_affect_navigation", False)
    c.set_cast_shadow(shadow)
    return a


def polar(deg, r):
    return math.cos(math.radians(deg)) * r, math.sin(math.radians(deg)) * r


# Every house faces the square (its front is local -X). The pair joined by the bridge makes the gate the elves come through.
spots = []   # x, y, yaw, half depth, half width, kind
GATE, GR = 45.0, 2950
gx, gy = polar(GATE, GR)
for kind, dx, dy, dz in (("house_tower", -72, -801, 0), ("bridge", 0, 0, 543), ("house_wide", -108, 970, 0)):
    c, s = math.cos(math.radians(GATE)), math.sin(math.radians(GATE))
    x, y = gx + dx * c - dy * s, gy + dx * s + dy * c
    put(kind, "gate_" + kind, x, y, dz - 12, GATE, solid=True)
    if kind != "bridge":
        spots.append((x, y, GATE, kind))
for i, (deg, r, kind) in enumerate(((104, 2700, "house_tower"), (148, 3050, "house_wide"), (192, 2700, "house_tower"), (234, 2700, "house_tower"), (280, 3050, "house_wide"), (326, 2700, "house_tower"))):
    x, y = polar(deg, r)
    put(kind, "house%d" % i, x, y, -12, deg, solid=True)
    spots.append((x, y, deg, kind))
SIZE = {"house_tower": (509, 528), "house_wide": (961, 705)}


def inside(x, y, room):
    for hx, hy, yaw, kind in spots:
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        u, v = (x - hx) * c + (y - hy) * s, -(x - hx) * s + (y - hy) * c
        if abs(u) < SIZE[kind][0] + room and abs(v) < SIZE[kind][1] + room:
            return True
    return False


gone = 0
for a in spruces:
    p = a.get_actor_location()
    if math.hypot(p.x, p.y) > 1000 and (inside(p.x, p.y, 160) or (abs(math.degrees(math.atan2(p.y, p.x)) - GATE) < 7 and math.hypot(p.x, p.y) < 4300)):
        ACT.destroy_actor(a); gone += 1

# firelight in front of each door, and a lantern where each light already hangs
for i, (hx, hy, yaw, kind) in enumerate(spots):
    if "Door%d" % i in lights:
        x, y = hx - math.cos(math.radians(yaw)) * (SIZE[kind][0] + 60), hy - math.sin(math.radians(yaw)) * (SIZE[kind][0] + 60)
        lights["Door%d" % i].set_actor_location(unreal.Vector(x, y, 230), False, False)
for i in range(8):
    deg = i * 45 + 22.5
    x, y = polar(deg, 1330 + 62)
    z = min(ground(x, y), 40) - 12
    put("lamp", "lamp%d" % i, x, y, z, deg, solid=True, shadow=False)
    lx, ly = polar(deg, 1330)
    lights["Lamp%d" % i].set_actor_location(unreal.Vector(lx, ly, z + 262), False, False)
    put("pile_b", "lampsnow%d" % i, *polar(deg + 1, 1400), z - 2, random.uniform(0, 360), random.uniform(.17, .24))

# the scanned fence fills the gaps between houses
step, r = 163, 3000
for i in range(int(2 * math.pi * r / step)):
    deg = math.degrees(i * step / r); x, y = polar(deg, r)
    if inside(x, y, 60) or abs(deg - GATE) < 7:
        continue
    put("fence", "fence%d" % i, x, y, ground(x, y) - 14, deg + 90 + random.uniform(-2, 2), (1, 1, random.uniform(.95, 1.08)), shadow=False, tip=random.uniform(-1.5, 1.5))
    if i % 4 == 0:
        dx, dy = polar(deg, r + 90)
        put(random.choice(("pile_a", "pile_b", "bank")), "fencesnow%d" % i, dx, dy, ground(dx, dy) - 18, deg + 90, random.uniform(.45, .75), shadow=False)

# snow shovelled up and blown against the walls
for i, (hx, hy, yaw, kind) in enumerate(spots):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); dep, wid = SIZE[kind]
    for k, (u, v, what, scale, turn) in enumerate(((-dep + 170, -wid * .72, "bank", .85, 90), (-dep + 190, wid * .78, "pile_a", .42, 30), (-dep * .1, -wid - 20, "pile_b", .7, 0), (dep * .2, wid + 20, "pile_a", .55, 200))):
        put(what, "wallsnow%d_%d" % (i, k), hx + u * c - v * s, hy + u * s + v * c, -12, yaw + turn + random.uniform(-15, 15), scale * random.uniform(.9, 1.15), shadow=False)

# a cobbled street from the tree out through the gate, kerbs on the outside, half lost under the snow
c, s = math.cos(math.radians(GATE)), math.sin(math.radians(GATE))
for i in range(6):
    along = 720 + i * 478
    for side in (-1, 1):
        x, y = along * c - side * 212 * s, along * s + side * 212 * c
        z = sum(ground(x + dx, y + dy) for dx, dy in ((0, 0), (170, 0), (-170, 0), (0, 170), (0, -170))) / 5
        put("cobble", "street%d_%d" % (i, side), x, y, z - 6, GATE + side * 90, (1.0, 1.0, 1.0), shadow=False)
print("VILLAGE done; spruces moved out of the way:", gone, "ground under lamps", [int(ground(*polar(k * 45, 1900))) for k in range(8)])
