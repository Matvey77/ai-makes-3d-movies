"""Stylized Boy Rider builder for Blender 5.3 (parented to CatCar_Suspension).

Includes:
  - Sculpted joggers with crease relief, cuffs, red hip tag
  - Mint/yellow/dark multi-part sneakers with dial closure resting on footrests
  - Articulated upper-body pivot (T-shirt with basketball graphic, left sleeve logo,
    arms gripping handlebars, ribbed sky-blue watch on right wrist)
  - Articulated head pivot with 3D bangs, sideburns, ears, nose, and 3 clean swappable
    mood shells ('smug', 'shocked', 'gleeful') animated via hide_render/scale!
"""

import math
import bpy
from mathutils import Vector, Matrix
from b_utils import (
    make_collection,
    make_empty,
    make_box,
    make_sphere,
    make_cylinder,
    make_capsule,
    make_torus,
    make_tube,
    make_extruded_poly,
    quad_bezier_2d,
)


def _make_sneaker(name: str, mats: dict, side_y: int, loc, parent, col):
    shoe = make_empty(name, loc=loc, rot=(0, 0, side_y * 0.16), parent=parent, col=col)

    front_pts = [(-0.015, -0.036)]
    front_pts += quad_bezier_2d((-0.015, -0.036), (0.042, -0.039), (0.082, -0.028), 8)
    front_pts += quad_bezier_2d((0.082, -0.028), (0.102, 0.0), (0.082, 0.028), 8)
    front_pts += quad_bezier_2d((0.082, 0.028), (0.042, 0.039), (-0.015, 0.036), 8)
    make_extruded_poly(f"{name}_FrontSole", front_pts, depth=0.020, axis="Z", bevel=0.004, bevel_segs=2, loc=(0, 0, 0.004), mat=mats["sneaker_mint"], parent=shoe, col=col)

    rear_pts = [(-0.078, -0.029)]
    rear_pts += quad_bezier_2d((-0.078, -0.029), (-0.045, -0.037), (0.004, -0.036), 6)
    rear_pts.append((0.004, 0.036))
    rear_pts += quad_bezier_2d((0.004, 0.036), (-0.045, 0.037), (-0.078, 0.029), 6)
    rear_pts += quad_bezier_2d((-0.078, 0.029), (-0.094, 0.0), (-0.078, -0.029), 6)
    make_extruded_poly(f"{name}_RearSole", rear_pts, depth=0.024, axis="Z", bevel=0.004, bevel_segs=2, loc=(0, 0, 0.004), mat=mats["sneaker_yellow"], parent=shoe, col=col)

    def upper_deform(ux, uy, uz):
        z = uz * 0.22 if uz < 0 else uz
        toe_slope = (1.0 - 0.34 * ux) if ux > 0 else 1.0
        return (ux * 0.088, uy * 0.037 * (1.0 - 0.12 * max(0.0, ux)), z * 0.048 * toe_slope)

    make_sphere(f"{name}_Upper", segs=24, rings=16, deform_fn=upper_deform, loc=(0.004, 0, 0.024), mat=mats["sneaker_upper"], parent=shoe, col=col)
    make_cylinder(f"{name}_Collar", 0.036, 0.030, 0.036, segs=18, loc=(-0.038, 0, 0.052), rot=(0, 0.14, 0), mat=mats["sneaker_dark"], parent=shoe, col=col)
    make_cylinder(f"{name}_Dial", 0.014, 0.013, 0.009, segs=16, loc=(-0.003, 0, 0.068), rot=(0, 0.58, 0), mat=mats["sneaker_dark"], parent=shoe, col=col)
    return shoe


def build_rider(anchors: dict, susp_parent, mats: dict) -> dict:
    col = make_collection("Hero_Rider")
    root = make_empty("Boy_Root", loc=(0, 0, 0), parent=susp_parent, col=col)

    pelvis_pos = anchors["saddle_center"] + Vector((-0.015, 0.0, 0.042))
    shoulder_center = pelvis_pos + Vector((0.088, 0.0, 0.285))
    neck_base = shoulder_center + Vector((0.014, 0.0, 0.024))

    # Pelvis & Joggers
    make_sphere("Boy_Pelvis", r=0.102, scale=(1.06, 1.18, 0.72), segs=24, rings=18, loc=pelvis_pos, mat=mats["boy_joggers"], parent=root, col=col)
    make_box("Boy_HipRedTag", (0.032, 0.008, 0.013), loc=(pelvis_pos.x - 0.045, 0.116, pelvis_pos.z + 0.008), rot=(0.1, -0.42, -0.22), bevel=0.0015, mat=mats["boy_red_tag"], parent=root, col=col)

    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        hip = pelvis_pos + Vector((0.015, side_y * 0.072, 0.004))
        foot_anchor = anchors["left_footrest"] if side_y > 0 else anchors["right_footrest"]
        ankle = foot_anchor + Vector((-0.026, -side_y * 0.004, 0.064))
        knee = Vector(((hip.x + ankle.x) * 0.5 + 0.122, side_y * 0.210, pelvis_pos.z - 0.018))
        leg_pts = [
            hip,
            hip.lerp(knee, 0.5) + Vector((0.012, side_y * 0.016, 0.014)),
            knee,
            knee.lerp(ankle, 0.5) + Vector((0.014, side_y * 0.014, -0.002)),
            ankle,
        ]
        def leg_rad(t):
            if t < 0.44:
                return 0.066 - 0.004 * (t / 0.44)
            if t < 0.85:
                return 0.062 - 0.012 * ((t - 0.44) / 0.41)
            return 0.048 - 0.013 * ((t - 0.85) / 0.15)
        make_tube(f"Boy_Leg_{tag}", leg_pts, leg_rad, samples=34, radial_segs=18, crease_amp=0.045, mat=mats["boy_joggers"], parent=root, col=col)
        make_torus(f"Boy_AnkleCuff_{tag}", 0.036, 0.0115, major_segs=20, minor_segs=10, loc=ankle + Vector((0, 0, 0.004)), mat=mats["boy_cuff"], parent=root, col=col)
        _make_sneaker(f"Boy_Sneaker_{tag}", mats, side_y, (foot_anchor.x + 0.012, foot_anchor.y, foot_anchor.z + 0.002), root, col)

    # Upper Body Pivot (for lean into drift, launch kickback, start button tap)
    upper = make_empty("Boy_UpperBody", loc=pelvis_pos, parent=root, col=col)
    to_local = lambda v: v - pelvis_pos

    torso_h = 0.285
    def torso_deform(x, y, z, t_norm):
        spine_shift_x = 0.082 * (t_norm ** 1.15)
        waist = 0.95 + 0.08 * math.sin(t_norm * math.pi)
        back_tuck = (0.92 + 0.08 * t_norm) if x < 0 else 1.0
        return (x * 0.84 * waist * back_tuck + spine_shift_x, y * (1.06 + 0.14 * t_norm), z)

    make_cylinder(
        "Boy_Torso", 0.098, 0.088, torso_h, segs=36, rings=16,
        deform_fn=torso_deform, loc=(0, 0, 0.148), mat=mats["boy_tshirt"], parent=upper, col=col,
    )

    make_sphere("Boy_ShoulderYoke", r=0.098, scale=(0.84, 1.24, 0.44), segs=24, rings=16, loc=to_local(shoulder_center) + Vector((-0.004, 0, -0.006)), rot=(0, 0.22, 0), mat=mats["boy_white_cloth"], parent=upper, col=col)
    make_torus("Boy_CollarRing", 0.039, 0.0072, major_segs=22, minor_segs=10, loc=to_local(neck_base) + Vector((-0.006, 0, -0.008)), rot=(0, 0.20, 0), mat=mats["boy_white_cloth"], parent=upper, col=col)

    # Arms + Sky-Blue Watch on Right Wrist (side_y = -1)
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        sh = to_local(shoulder_center) + Vector((-0.006, side_y * 0.104, -0.012))
        grip = to_local(anchors["left_grip"] if side_y > 0 else anchors["right_grip"])
        elbow = (
            sh.lerp(grip, 0.45) + Vector((-0.042, 0.046, -0.078))
            if side_y > 0
            else sh.lerp(grip, 0.50) + Vector((-0.015, -0.046, -0.042))
        )

        # Short sleeve cylinder oriented from shoulder toward elbow
        sleeve_end = sh.lerp(elbow, 0.72)
        s_dir = sleeve_end - sh
        s_quat = s_dir.normalized().to_track_quat("-Z", "Y")
        make_cylinder(
            f"Boy_Sleeve_{tag}", 0.050, 0.040, s_dir.length, segs=22,
            loc=sh + s_dir * 0.5, rot=s_quat.to_euler(),
            mat=mats["boy_sleeve"] if side_y > 0 else mats["boy_white_cloth"],
            parent=upper, col=col,
        )
        make_sphere(f"Boy_ShoulderCap_{tag}", r=0.042, scale=(1.0, 1.0, 0.92), segs=18, rings=12, loc=sh, mat=mats["boy_white_cloth"], parent=upper, col=col)

        wrist = grip + Vector((-0.018, side_y * 0.004, 0.002))
        arm_pts = [sh.lerp(elbow, 0.5), elbow, wrist]
        make_tube(f"Boy_Arm_{tag}", arm_pts, lambda t: 0.025 * (1.0 - 0.24 * t), samples=22, radial_segs=14, mat=mats["boy_skin"], parent=upper, col=col)

        # Sky-blue ribbed wristwatch on right wrist
        if side_y < 0:
            w_pos = elbow.lerp(wrist, 0.62)
            w_dir = (wrist - elbow).normalized()
            w_rot = w_dir.to_track_quat("Z", "Y").to_euler()
            watch = make_empty("Boy_Watch", loc=w_pos, rot=w_rot, parent=upper, col=col)
            for idx, dz in enumerate((-0.009, 0.0, 0.009)):
                make_torus(f"Boy_WatchRib_{idx}", 0.0255, 0.0055, major_segs=20, minor_segs=8, loc=(0, 0, dz), mat=mats["boy_watch_band"], parent=watch, col=col)
            make_box("Boy_WatchCase", (0.030, 0.015, 0.032), loc=(0.012, 0.024, 0), bevel=0.003, mat=mats["boy_watch_band"], parent=watch, col=col)
            make_box("Boy_WatchFace", (0.022, 0.003, 0.024), loc=(0.012, 0.032, 0), mat=mats["boy_watch_face"], parent=watch, col=col)

        make_sphere(f"Boy_Hand_{tag}", r=0.022, scale=(1.18, 1.05, 0.85), segs=14, rings=10, loc=grip, mat=mats["boy_skin"], parent=upper, col=col)

    # Neck & Head Pivot
    make_cylinder("Boy_Neck", 0.035, 0.028, 0.066, segs=18, loc=to_local(neck_base) + Vector((0.006, 0, 0.032)), rot=(0, 0.14, 0), mat=mats["boy_skin"], parent=upper, col=col)
    head_pivot = make_empty("Boy_HeadPivot", loc=to_local(neck_base) + Vector((0.014, 0, 0.125)), parent=upper, col=col)

    def boy_skull_deform(ux, uy, uz):
        jaw = (1.0 + 0.16 * uz) if uz < 0 else 1.0
        chin = 1.04 if (uz < -0.55 and ux > 0.2) else 1.0
        return (ux * 0.086 * jaw * chin, uy * 0.079 * jaw, uz * 0.097)

    # Three clean mood skulls (swapped instantaneously via hide_render & scale!)
    face_objs = {}
    for mood in ("smug", "shocked", "gleeful"):
        sk = make_sphere(
            f"Boy_Skull_{mood}", segs=40, rings=30, deform_fn=boy_skull_deform, uv_front_x=True,
            mat=mats[f"boy_face_{mood}"], parent=head_pivot, col=col,
        )
        face_objs[mood] = sk

    # Sculpted 3D Nose, Ears, Hair Dome, Nape, Bang Locks & Sideburns
    make_sphere("Boy_Nose", r=0.0115, scale=(0.95, 0.85, 0.82), segs=14, rings=10, loc=(0.085, 0, -0.012), mat=mats["boy_skin"], parent=head_pivot, col=col)
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        make_sphere(f"Boy_Ear_{tag}", r=0.019, scale=(0.58, 0.44, 1.06), segs=14, rings=10, loc=(-0.008, side_y * 0.078, -0.008), rot=(0, 0, side_y * 0.28), mat=mats["boy_skin"], parent=head_pivot, col=col)

    def hair_deform(ux, uy, uz):
        return (ux * 0.093 * (1.06 if ux < 0 else 1.0), uy * 0.086, uz * 0.103)

    make_sphere("Boy_HairDome", segs=36, rings=24, theta_max=math.pi * 0.50, deform_fn=hair_deform, loc=(-0.005, 0, 0.015), rot=(0, -0.24, 0), mat=mats["boy_hair"], parent=head_pivot, col=col)
    make_sphere("Boy_HairNape", r=0.078, scale=(0.98, 1.05, 0.98), segs=22, rings=14, loc=(-0.026, 0, 0.002), mat=mats["boy_hair"], parent=head_pivot, col=col)

    for i in range(9):
        frac = (i / 8.0) * 2.0 - 1.0
        ang = frac * 0.68
        make_sphere(
            f"Boy_BangLock_{i}", r=0.0155, scale=(0.24, 1.25, 1.18), segs=12, rings=10,
            loc=(math.cos(ang) * 0.072, math.sin(ang) * 0.067, 0.058 - abs(frac) * 0.006),
            rot=(0, 0.45, ang), mat=mats["boy_hair"], parent=head_pivot, col=col,
        )

    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        make_capsule(f"Boy_Sideburn_{tag}", 0.010, 0.032, segs=12, loc=(0.012, side_y * 0.073, 0.018), rot=(0, 0.18, 0), mat=mats["boy_hair"], parent=head_pivot, col=col)

    return {
        "col": col,
        "root": root,
        "upper_body": upper,
        "head_pivot": head_pivot,
        "pelvis_base_z": pelvis_pos.z,
        "face_objs": face_objs,
    }
