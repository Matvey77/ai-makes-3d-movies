"""Articulated Stylized Angry Mom (~1.64m tall) with real Blender Armature Rig.

Every limb & body part is bone-parented to `Mom_Rig` (`bpy.types.Armature`)
with exact `matrix_parent_inverse`, keeping clean stylized spherical joints with
zero skinning pinch during extreme comic poses (shockJump, wet-floor slip, sprint).
"""

import math
import bpy
import bmesh
from mathutils import Matrix, Vector
from b_utils import (
    make_collection,
    make_empty,
    make_box,
    make_sphere,
    make_cylinder,
    make_capsule,
    make_torus,
    make_uv_plane,
    assign_mat,
    set_smooth,
    link_obj,
)


def _bind_to_bone(obj, rig, bone_name: str):
    """Parent a rest-posed world object cleanly to an Armature bone without offset shift."""
    bpy.context.view_layer.update()
    pbone = rig.pose.bones[bone_name]
    dbone = rig.data.bones[bone_name]
    p_world = rig.matrix_world @ pbone.matrix @ Matrix.Translation((0.0, dbone.length, 0.0))
    obj.parent = rig
    obj.parent_type = "BONE"
    obj.parent_bone = bone_name
    obj.matrix_parent_inverse = p_world.inverted()


def _make_cardigan_shell(name: str, mats: dict, loc, col):
    """Open coral-red cardigan hugging back & sides (+X open to reveal cream blouse), with real Solidify thickness!"""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    segs = 28
    # Angle goes from +0.24*pi (left chest) around back (+/-pi) to -0.24*pi (right chest)
    a_start = math.pi * 0.24
    a_span = math.tau - 2.0 * a_start
    r_top, r_bot, h = 0.138, 0.122, 0.44
    ring_b, ring_t = [], []
    for i in range(segs + 1):
        a = a_start + (i / segs) * a_span
        ca, sa = math.cos(a), math.sin(a)
        ring_b.append(bm.verts.new((ca * r_bot * 0.84, sa * r_bot * 1.24, -h * 0.5)))
        ring_t.append(bm.verts.new((ca * r_top * 0.84, sa * r_top * 1.24, h * 0.5)))
    for i in range(segs):
        bm.faces.new((ring_b[i], ring_b[i + 1], ring_t[i + 1], ring_t[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    link_obj(obj, col)
    assign_mat(obj, mats["mom_cardigan"])
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = 0.012
    sol.offset = 0.5
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.003
    bev.segments = 2
    set_smooth(obj)
    return obj


def _make_handbag(name: str, mats: dict, loc, col):
    bag = make_empty(name, loc=loc, col=col)
    make_box(f"{name}_Body", (0.26, 0.12, 0.20), loc=(0, 0, -0.13), bevel=0.012, bevel_segs=3, mat=mats["mom_bag"], parent=bag, col=col)
    make_box(f"{name}_Flap", (0.268, 0.128, 0.064), loc=(0, 0, -0.05), bevel=0.008, bevel_segs=3, mat=mats["mom_bag"], parent=bag, col=col)
    make_box(f"{name}_Clasp", (0.040, 0.134, 0.032), loc=(0, 0, -0.08), bevel=0.004, bevel_segs=2, mat=mats["gold"], parent=bag, col=col)
    make_torus(f"{name}_Handle", 0.072, 0.011, major_segs=24, minor_segs=10, arc=math.pi, loc=(0, 0, -0.02), rot=(math.pi * 0.5, 0, 0), mat=mats["mom_bag"], parent=bag, col=col)
    return bag


def build_mom(mats: dict) -> dict:
    col = make_collection("Hero_Mom")
    root = make_empty("Mom_Root", loc=(0, 0, 0), col=col)

    # --- 1. CREATE ARMATURE RIG (Vertical +Z edit bones -> uniform predictable local axes!) ---
    # For every edit bone with head=(hx,hy,hz) and tail=(hx,hy,hz+0.12), roll=0:
    #   bone local +X = world +X (roll)
    #   bone local +Y = world +Z (yaw)
    #   bone local +Z = world -Y (pitch: +rot around bone Z = pitch around world -Y!)
    # We map Three.js (rx, ry, rz) cleanly in animate_chase.py via helper `three_rot_to_bone_euler`.
    arm_data = bpy.data.armatures.new("Mom_Armature")
    rig = bpy.data.objects.new("Mom_Rig", arm_data)
    link_obj(rig, col)
    rig.parent = root

    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        def add_bone(name, head_pos, parent_name=None, length=0.14):
            b = arm_data.edit_bones.new(name)
            b.head = Vector(head_pos)
            b.tail = Vector(head_pos) + Vector((0.0, 0.0, length))
            b.roll = 0.0
            if parent_name:
                b.parent = arm_data.edit_bones[parent_name]
                b.use_connect = False
            return b

        # Pelvis sits at z = 0.88m (soles touch z = 0.00m!)
        pelvis_z = 0.88
        add_bone("pelvis", (0.0, 0.0, pelvis_z), None, 0.16)
        add_bone("torso", (0.0, 0.0, pelvis_z + 0.03), "pelvis", 0.24)
        add_bone("head", (0.01, 0.0, pelvis_z + 0.03 + 0.635), "torso", 0.14)
        add_bone("bun", (0.01 - 0.055, 0.0, pelvis_z + 0.03 + 0.635 + 0.125), "head", 0.08)

        # Left (+Y) & Right (-Y) Legs
        for tag, sy in (("L", 1.0), ("R", -1.0)):
            hip_z = pelvis_z - 0.04
            knee_z = hip_z - 0.37
            foot_z = knee_z - 0.415
            add_bone(f"hip.{tag}", (0.0, sy * 0.095, hip_z), "pelvis", 0.14)
            add_bone(f"knee.{tag}", (0.0, sy * 0.095, knee_z), f"hip.{tag}", 0.14)
            add_bone(f"foot.{tag}", (0.032, sy * 0.095, foot_z), f"knee.{tag}", 0.08)

        # Left (+Y) & Right (-Y) Arms
        for tag, sy in (("L", 1.0), ("R", -1.0)):
            sh_z = pelvis_z + 0.03 + 0.43
            el_z = sh_z - 0.26
            hand_z = el_z - 0.235
            add_bone(f"shoulder.{tag}", (0.0, sy * 0.172, sh_z), "torso", 0.12)
            add_bone(f"elbow.{tag}", (0.0, sy * 0.172, el_z), f"shoulder.{tag}", 0.12)
            add_bone(f"hand.{tag}", (0.0, sy * 0.172, hand_z), f"elbow.{tag}", 0.06)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")

    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"

    # --- 2. BUILD SCULPTED BODY PARTS IN REST POSE & BIND TO BONES ---
    # Pelvis
    pelvis_mesh = make_sphere("Mom_Pelvis", r=0.145, scale=(0.86, 1.16, 0.74), segs=24, rings=18, loc=(0, 0, pelvis_z), mat=mats["mom_pants"], col=col)
    _bind_to_bone(pelvis_mesh, rig, "pelvis")

    # Legs (Thighs, Knees, Shins, Sneakers)
    for tag, sy in (("L", 1.0), ("R", -1.0)):
        hip_z = pelvis_z - 0.04
        knee_z = hip_z - 0.37
        foot_z = knee_z - 0.415
        y = sy * 0.095

        thigh = make_capsule(f"Mom_Thigh_{tag}", 0.066, 0.28, segs=20, loc=(0, y, hip_z - 0.185), mat=mats["mom_pants"], col=col)
        _bind_to_bone(thigh, rig, f"hip.{tag}")

        kcap = make_sphere(f"Mom_KneeCap_{tag}", r=0.058, segs=16, rings=12, loc=(0, y, knee_z), mat=mats["mom_pants"], col=col)
        shin = make_capsule(f"Mom_Shin_{tag}", 0.054, 0.29, segs=20, loc=(0, y, knee_z - 0.185), mat=mats["mom_pants"], col=col)
        _bind_to_bone(kcap, rig, f"knee.{tag}")
        _bind_to_bone(shin, rig, f"knee.{tag}")

        foot_g = make_empty(f"Mom_Foot_{tag}", loc=(0.032, y, foot_z), col=col)
        make_box(f"Mom_Sole_{tag}", (0.21, 0.088, 0.032), loc=(0, 0, -0.028), bevel=0.006, mat=mats["mom_shoe_white"], parent=foot_g, col=col)
        make_sphere(f"Mom_ShoeUpper_{tag}", r=0.088, scale=(1.16, 0.48, 0.56), segs=18, rings=12, mat=mats["mom_shoe_white"], parent=foot_g, col=col)
        make_box(f"Mom_ShoeStripe_{tag}", (0.11, 0.092, 0.018), loc=(-0.01, 0, -0.008), bevel=0.003, mat=mats["mom_shoe_accent"], parent=foot_g, col=col)
        _bind_to_bone(foot_g, rig, f"foot.{tag}")

    # Torso (Blouse + Layered Solidified Coral Cardigan + Shoulders + Neck)
    torso_z = pelvis_z + 0.03
    blouse = make_cylinder(
        "Mom_Blouse", 0.105, 0.125, 0.46, segs=28,
        deform_fn=lambda x, y, z, t: (x * 0.76, y * 1.15, z),
        loc=(0, 0, torso_z + 0.24), mat=mats["mom_blouse"], col=col,
    )
    cardigan = _make_cardigan_shell("Mom_Cardigan", mats, loc=(0, 0, torso_z + 0.235), col=col)
    shoulders = make_sphere("Mom_Shoulders", r=0.145, scale=(0.74, 1.24, 0.44), segs=24, rings=16, loc=(0, 0, torso_z + 0.44), mat=mats["mom_cardigan"], col=col)
    neck = make_cylinder("Mom_Neck", 0.046, 0.038, 0.09, segs=18, loc=(0, 0, torso_z + 0.51), mat=mats["mom_skin"], col=col)
    for o in (blouse, cardigan, shoulders, neck):
        _bind_to_bone(o, rig, "torso")

    # Arms (Cardigan sleeves + Skin forearms + Hands)
    for tag, sy in (("L", 1.0), ("R", -1.0)):
        sh_z = torso_z + 0.43
        el_z = sh_z - 0.26
        hand_z = el_z - 0.235
        y = sy * 0.172

        scap = make_sphere(f"Mom_ShCap_{tag}", r=0.056, segs=16, rings=12, loc=(0, y, sh_z), mat=mats["mom_cardigan"], col=col)
        uarm = make_capsule(f"Mom_UpperArm_{tag}", 0.044, 0.18, segs=18, loc=(0, y, sh_z - 0.13), mat=mats["mom_cardigan"], col=col)
        _bind_to_bone(scap, rig, f"shoulder.{tag}")
        _bind_to_bone(uarm, rig, f"shoulder.{tag}")

        farm = make_capsule(f"Mom_Forearm_{tag}", 0.034, 0.17, segs=16, loc=(0, y, el_z - 0.115), mat=mats["mom_skin"], col=col)
        _bind_to_bone(farm, rig, f"elbow.{tag}")

        hand = make_sphere(f"Mom_Hand_{tag}", r=0.036, scale=(1.05, 0.85, 1.15), segs=14, rings=10, loc=(0, y, hand_z), mat=mats["mom_skin"], col=col)
        _bind_to_bone(hand, rig, f"hand.{tag}")

    # Handbag attached to Right Hand (side_y = -1) + separate world-space Flying Bag for slip gag!
    r_hand_pos = (0.0, -0.172, torso_z + 0.43 - 0.26 - 0.235)
    handbag = _make_handbag("Mom_Handbag", mats, loc=r_hand_pos, col=col)
    _bind_to_bone(handbag, rig, "hand.R")

    flying_bag = _make_handbag("Mom_FlyingBag", mats, loc=(0, 0, -5.0), col=col)
    flying_bag.parent = root

    # Head, Expressive Dual-Mood Faces, Hair Cap, Gold Hoops, Anger Vein, Steam Puffs, High Bun
    head_pos = Vector((0.01, 0.0, torso_z + 0.635))
    head_group = make_empty("Mom_HeadParts", loc=head_pos, col=col)

    def mom_skull_deform(ux, uy, uz):
        jaw = (1.0 + 0.22 * uz) if uz < 0 else 1.0
        return (ux * 0.104 * jaw, uy * 0.094 * jaw, uz * 0.118)

    face_objs = {}
    for mood in ("angry", "exhausted"):
        sk = make_sphere(
            f"Mom_Skull_{mood}", segs=40, rings=30, deform_fn=mom_skull_deform, uv_front_x=True,
            mat=mats[f"mom_face_{mood}"], parent=head_group, col=col,
        )
        face_objs[mood] = sk

    make_sphere("Mom_Nose", r=0.013, scale=(1.2, 0.80, 0.82), segs=14, rings=10, loc=(0.104, 0, -0.014), mat=mats["mom_skin"], parent=head_group, col=col)
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        make_sphere(f"Mom_Ear_{tag}", r=0.021, scale=(0.55, 0.42, 1.05), segs=14, rings=10, loc=(-0.008, side_y * 0.092, -0.008), mat=mats["mom_skin"], parent=head_group, col=col)
        make_torus(f"Mom_Earring_{tag}", 0.0125, 0.0032, major_segs=18, minor_segs=8, loc=(-0.006, side_y * 0.096, -0.028), rot=(math.pi * 0.5, 0, 0), mat=mats["gold"], parent=head_group, col=col)

    make_sphere("Mom_HairCap", r=1.0, scale=(0.112, 0.102, 0.124), theta_max=math.pi * 0.56, segs=36, rings=24, loc=(-0.010, 0, 0.014), rot=(0, -0.26, 0), mat=mats["mom_hair"], parent=head_group, col=col)
    make_sphere("Mom_BackHair", r=0.092, scale=(0.95, 1.02, 1.0), segs=22, rings=16, loc=(-0.032, 0, -0.006), mat=mats["mom_hair"], parent=head_group, col=col)

    # Pulsing 3D Red Anger Vein (💢) facing camera (+Y/+X angled)
    anger_vein = make_uv_plane(
        "Mom_AngerVein", 0.14, 0.14,
        loc=(0.058, 0.118, 0.108), rot=(math.pi * 0.5, 0, math.pi * 0.78),
        mat=mats["anger_vein"], parent=head_group, col=col,
    )

    # 6 Deterministic Rising Steam Puffs above Mom's head
    steam_root = make_empty("Mom_SteamRoot", loc=(0, 0, 0.15), parent=head_group, col=col)
    steam_puffs = []
    for i in range(6):
        sp = make_sphere(f"Mom_Steam_{i}", r=0.055, segs=16, rings=12, loc=(0, 0, 0), mat=mats["steam_puff"], parent=steam_root, col=col)
        steam_puffs.append(sp)

    _bind_to_bone(head_group, rig, "head")

    # High Bouncing Hair Bun + Coral Scrunchie bound to 'bun' bone
    bun_pos = head_pos + Vector((-0.055, 0.0, 0.125))
    bun_group = make_empty("Mom_BunGroup", loc=bun_pos, col=col)
    make_sphere("Mom_Bun", r=0.064, scale=(1.06, 1.06, 0.88), segs=22, rings=16, mat=mats["mom_hair"], parent=bun_group, col=col)
    make_torus("Mom_Scrunchie", 0.044, 0.012, major_segs=22, minor_segs=10, loc=(0, 0, -0.032), mat=mats["mom_cardigan"], parent=bun_group, col=col)
    _bind_to_bone(bun_group, rig, "bun")

    return {
        "col": col,
        "root": root,
        "rig": rig,
        "face_objs": face_objs,
        "handbag": handbag,
        "flying_bag": flying_bag,
        "anger_vein": anger_vein,
        "steam_puffs": steam_puffs,
    }
