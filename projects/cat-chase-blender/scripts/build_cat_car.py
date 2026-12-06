"""Detailed Blue Cat Ride-On builder for Blender 5.3.

Local coordinates (Blender Z-up, +X forward, +Y left/camera-side):
  CatCar_Root (on floor z = 0)
    └── CatCar_Suspension (anchors squash/stretch & drift roll to ground!)
          ├── Base (stadium rubber bumper, ribs, blue deck, white trim)
          ├── Body (sculpted chest, beveled hull, rump, champagne trim, mini LED pods, badges)
          ├── Wheels (4 lathe pods + 4 spinning 6-blade caps + chrome screws)
          ├── Footrests (diamond-plate metal pads + corner screws)
          ├── Saddle & Steering (quilted saddle, glowing start button, yoke pivot)
          ├── Spiral Tail
          └── Head & Headphones (sculpted cat head, 3D glassy eyes + double lashes, nose,
              3D bangs, beveled ears, white headband + cream seam + LED speaker cups + real cyan LED lights)
"""

import math
import bpy
from mathutils import Vector, Euler
from b_utils import (
    make_collection,
    make_empty,
    make_box,
    make_sphere,
    make_cylinder,
    make_torus,
    make_tube,
    make_lathe,
    make_extruded_poly,
    make_uv_disc,
    stadium_points_2d,
    quad_bezier_2d,
    cubic_bezier_2d,
    hex_lin,
)


def _rounded_rect_2d(w: float, h: float, r: float, segs: int = 6):
    hw, hh = w * 0.5, h * 0.5
    pts = []
    corners = [
        (hw - r, -hh + r, -math.pi * 0.5, 0.0),
        (hw - r, hh - r, 0.0, math.pi * 0.5),
        (-hw + r, hh - r, math.pi * 0.5, math.pi),
        (-hw + r, -hh + r, math.pi, math.pi * 1.5),
    ]
    for cx, cy, a0, a1 in corners:
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * (i / segs)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def build_cat_car(mats: dict) -> dict:
    col = make_collection("Hero_CatCar")
    root = make_empty("CatCar_Root", loc=(0, 0, 0), col=col)
    susp = make_empty("CatCar_Suspension", loc=(0, 0, 0), parent=root, col=col)

    def add_screw(name, loc, rot=(0, 0, 0), parent=susp):
        return make_cylinder(name, 0.0045, 0.0045, 0.004, segs=12, loc=loc, rot=rot, mat=mats["chrome_screw"], parent=parent, col=col)

    # --- 1. BASE (Bumper + Rubber Ribs + Blue Deck + White Trim) ---
    bumper_pts = stadium_points_2d(0.265, 0.315, curve_segs=26)
    make_extruded_poly(
        "Cat_Bumper", bumper_pts, depth=0.118, axis="Z", bevel=0.020, bevel_segs=5,
        loc=(0, 0, 0.022), mat=mats["black_rubber"], parent=susp, col=col,
    )

    for idx, rz in enumerate((0.064, 0.098)):
        rib_pts = [(x, y, rz) for x, y in stadium_points_2d(0.265, 0.317, curve_segs=28)]
        make_tube(f"Cat_BumperRib_{idx}", rib_pts, 0.0052, samples=76, radial_segs=8, closed=True, mat=mats["black_rubber"], parent=susp, col=col)

    deck_pts = stadium_points_2d(0.256, 0.292, curve_segs=26)
    make_extruded_poly(
        "Cat_Deck", deck_pts, depth=0.056, axis="Z", bevel=0.015, bevel_segs=5,
        loc=(0, 0, 0.130), mat=mats["blue_shell"], parent=susp, col=col,
    )

    trim_pts = [(x, y, 0.148) for x, y in stadium_points_2d(0.262, 0.314, curve_segs=26)]
    make_tube("Cat_WhiteDeckTrim", trim_pts, 0.0098, samples=80, radial_segs=10, closed=True, mat=mats["white_gloss"], parent=susp, col=col)

    front_u = []
    for i in range(25):
        a = -math.pi * 0.56 + (i / 24) * math.pi * 1.12
        front_u.append((0.26 + math.cos(a) * 0.236, -math.sin(a) * 0.236, 0.188))
    make_tube("Cat_FrontWhiteU", front_u, 0.0088, samples=36, radial_segs=8, mat=mats["white_gloss"], parent=susp, col=col)

    # --- 2. BODY (Sculpted Chest + Beveled Hull + Rump + Trim + Mini LED Pods + Badges) ---
    def chest_deform(ux, uy, uz):
        taper = 1.0 - 0.17 * max(0.0, uz)
        x = ux * 0.205 * taper + 0.022 * math.cos(uz * 5.0)
        y = uy * 0.214 * taper
        z = uz * 0.205
        return (x, y, z)

    make_sphere(
        "Cat_Chest", segs=36, rings=26, deform_fn=chest_deform,
        loc=(0.268, 0.0, 0.340), mat=mats["blue_shell"], parent=susp, col=col,
    )

    hull_pts = [(-0.42, 0.184), (0.35, 0.184)]
    hull_pts += quad_bezier_2d((0.35, 0.184), (0.445, 0.21), (0.44, 0.32), 10)
    hull_pts += quad_bezier_2d((0.44, 0.32), (0.38, 0.46), (0.19, 0.462), 12)
    hull_pts += cubic_bezier_2d((0.19, 0.462), (0.05, 0.45), (-0.06, 0.375), (-0.19, 0.38), 14)
    hull_pts += cubic_bezier_2d((-0.19, 0.38), (-0.31, 0.385), (-0.37, 0.45), (-0.425, 0.455), 14)
    hull_pts += quad_bezier_2d((-0.425, 0.455), (-0.475, 0.435), (-0.475, 0.32), 10)
    hull_pts += quad_bezier_2d((-0.475, 0.32), (-0.47, 0.20), (-0.42, 0.184), 8)
    make_extruded_poly(
        "Cat_Hull", hull_pts, depth=0.365, axis="Y", center_axis=True, bevel=0.042, bevel_segs=6,
        loc=(0, 0, 0), mat=mats["blue_shell"], parent=susp, col=col,
    )

    make_sphere(
        "Cat_Rump", r=0.195, scale=(1.12, 1.09, 0.88), segs=32, rings=22,
        loc=(-0.295, 0.0, 0.308), mat=mats["blue_shell"], parent=susp, col=col,
    )

    # Side champagne arches, mini LED pods, and fender sensors (side_y = +1 left/camera, -1 right)
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        arch_pts = [
            (0.062, side_y * 0.200, 0.192),
            (0.044, side_y * 0.208, 0.280),
            (-0.025, side_y * 0.210, 0.328),
            (-0.145, side_y * 0.212, 0.348),
            (-0.275, side_y * 0.210, 0.402),
            (-0.382, side_y * 0.175, 0.462),
            (-0.435, side_y * 0.095, 0.488),
            (-0.452, 0.0, 0.494),
        ]
        make_tube(f"Cat_ChampagneArch_{tag}", arch_pts, 0.0088, samples=48, radial_segs=8, mat=mats["champagne_trim"], parent=susp, col=col)
        make_box(f"Cat_PodRecess_{tag}", (0.21, 0.022, 0.105), loc=(-0.055, side_y * 0.184, 0.244), bevel=0.004, mat=mats["dark_housing"], parent=susp, col=col)

        for idx, (px, pz, pr) in enumerate(((0.002, 0.252, 0.040), (-0.092, 0.248, 0.036))):
            pod = make_empty(f"Cat_MiniPod_{tag}_{idx}", loc=(px, side_y * 0.195, pz), rot=(side_y * 0.10, 0, 0), parent=susp, col=col)
            make_cylinder(f"Cat_MiniPodBody_{tag}_{idx}", pr, pr * 1.07, 0.034, segs=24, rot=(math.pi * 0.5, 0, 0), mat=mats["pearl_gray"], parent=pod, col=col)
            disc_rot = (-math.pi * 0.5, 0, 0) if side_y > 0 else (math.pi * 0.5, 0, 0)
            make_uv_disc(f"Cat_MiniPodLED_{tag}_{idx}", pr * 0.79, segs=24, loc=(0, side_y * 0.018, 0), rot=disc_rot, mat=mats["speaker_led"], parent=pod, col=col)

        make_cylinder(
            f"Cat_Sensor_{tag}", 0.014, 0.015, 0.012, segs=16,
            loc=(0.352, side_y * 0.205, 0.248), rot=(0, math.pi * 0.5, side_y * 0.52),
            mat=mats["dark_housing"], parent=susp, col=col,
        )

    # Chest medallion & nose oval badge (facing +X)
    med = make_empty("Cat_Medallion", loc=(0.476, 0, 0.402), rot=(0, -0.22, 0), parent=susp, col=col)
    m_back = make_cylinder("Cat_MedBack", 0.044, 0.048, 0.014, segs=28, rot=(0, math.pi * 0.5, 0), mat=mats["white_gloss"], parent=med, col=col)
    m_back.scale = (1.24, 0.88, 1.0)
    make_uv_disc("Cat_MedFace", 0.042, segs=28, loc=(0.0085, 0, 0), rot=(math.pi * 0.5, 0, math.pi * 0.5), scale=(0.88, 1.22, 1.0), mat=mats["medallion"], parent=med, col=col)

    nb = make_empty("Cat_NoseBadge", loc=(0.488, 0, 0.278), rot=(0, -0.28, 0), parent=susp, col=col)
    nb_back = make_cylinder("Cat_NoseBadgeBack", 0.056, 0.058, 0.012, segs=32, rot=(0, math.pi * 0.5, 0), mat=mats["silver_metal"], parent=nb, col=col)
    nb_back.scale = (0.78, 1.20, 1.0)
    make_uv_disc("Cat_NoseBadgeFace", 0.055, segs=32, loc=(0.0075, 0, 0), rot=(math.pi * 0.5, 0, math.pi * 0.5), scale=(1.20, 0.78, 1.0), mat=mats["nose_badge"], parent=nb, col=col)

    # --- 3. WHEELS (4 Lathe Wheel Wells + 4 Spinning 6-Blade Caps) ---
    wheel_caps = []
    wheel_specs = [
        ("FL", 0.21, 0.196, 0.258, 0.114, 1),
        ("FR", 0.21, -0.196, 0.258, 0.114, -1),
        ("RL", -0.30, 0.193, 0.256, 0.106, 1),
        ("RR", -0.30, -0.193, 0.256, 0.106, -1),
    ]
    for wname, wx, wy, wz, wr, side_y in wheel_specs:
        pod = make_empty(f"Cat_WheelPod_{wname}", loc=(wx, wy, wz), parent=susp, col=col)
        prof = [
            (wr * 0.72, 0.0),
            (wr * 1.04, side_y * 0.014),
            (wr * 1.08, side_y * 0.048),
            (wr * 0.99, side_y * 0.082),
            (wr * 0.80, side_y * 0.095),
            (wr * 0.72, side_y * 0.085),
        ]
        make_lathe(f"Cat_WheelHousing_{wname}", prof, segs=36, axis="Y", mat=mats["pearl_gray"], parent=pod, col=col)
        for idx, ang in enumerate((math.pi * 0.5, math.pi * 1.08, -math.pi * 0.08)):
            add_screw(f"Cat_WheelScrew_{wname}_{idx}", (math.cos(ang) * wr * 0.95, side_y * 0.080, math.sin(ang) * wr * 0.95), rot=(math.pi * 0.5, 0, 0), parent=pod)

        cap_pivot = make_empty(f"Cat_WheelCapPivot_{wname}", loc=(0, side_y * 0.088, 0), parent=pod, col=col)
        cap_rot = (-math.pi * 0.5, 0, 0) if side_y > 0 else (math.pi * 0.5, 0, 0)
        make_uv_disc(f"Cat_WheelCap_{wname}", wr * 0.77, segs=32, rot=cap_rot, mat=mats["wheel_cap"], parent=cap_pivot, col=col)
        wheel_caps.append((cap_pivot, side_y))

    # --- 4. FOOTRESTS ---
    pad_pts = _rounded_rect_2d(0.31, 0.12, 0.016, segs=5)
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        pad_g = make_empty(f"Cat_Footrest_{tag}", loc=(-0.045, side_y * 0.238, 0.186), rot=(-side_y * 0.06, 0, 0), parent=susp, col=col)
        make_extruded_poly(f"Cat_FootrestPad_{tag}", pad_pts, depth=0.010, axis="Z", bevel=0.0025, bevel_segs=2, mat=mats["footrest"], parent=pad_g, col=col)
        for idx, (sx, sy) in enumerate(((-0.135, -0.044), (0.135, -0.044), (-0.135, 0.044), (0.135, 0.044))):
            add_screw(f"Cat_FootScrew_{tag}_{idx}", (sx, sy, 0.012), parent=pad_g)

    # --- 5. SADDLE & STEERING YOKE ---
    saddle_pts = [(-0.375, 0.456)]
    saddle_pts += quad_bezier_2d((-0.375, 0.456), (-0.28, 0.398), (-0.16, 0.395), 10)
    saddle_pts += quad_bezier_2d((-0.16, 0.395), (-0.02, 0.396), (0.11, 0.438), 10)
    saddle_pts += quad_bezier_2d((0.11, 0.438), (0.13, 0.462), (0.09, 0.468), 6)
    saddle_pts += quad_bezier_2d((0.09, 0.468), (-0.04, 0.434), (-0.16, 0.434), 10)
    saddle_pts += quad_bezier_2d((-0.16, 0.434), (-0.28, 0.438), (-0.358, 0.486), 10)
    saddle_pts += quad_bezier_2d((-0.358, 0.486), (-0.396, 0.494), (-0.375, 0.456), 6)
    make_extruded_poly(
        "Cat_Saddle", saddle_pts, depth=0.256, axis="Y", center_axis=True, bevel=0.028, bevel_segs=5,
        mat=mats["saddle_leather"], parent=susp, col=col,
    )

    make_cylinder("Cat_StartBtnBezel", 0.018, 0.016, 0.008, segs=22, loc=(-0.005, 0, 0.470), rot=(0, 0.14, 0), mat=mats["chrome_screw"], parent=susp, col=col)
    make_cylinder("Cat_StartBtnCore", 0.010, 0.010, 0.009, segs=20, loc=(-0.005, 0, 0.472), rot=(0, 0.14, 0), mat=mats["start_btn_led"], parent=susp, col=col)

    make_cylinder("Cat_ShaftFlange", 0.036, 0.030, 0.014, segs=20, loc=(0.118, 0, 0.458), rot=(0, -0.42, 0), mat=mats["silver_metal"], parent=susp, col=col)
    make_cylinder("Cat_Shaft", 0.015, 0.014, 0.11, segs=20, loc=(0.098, 0, 0.498), rot=(0, -0.42, 0), mat=mats["silver_metal"], parent=susp, col=col)

    steer_pivot = make_empty("Cat_SteeringPivot", loc=(0.068, 0, 0.562), rot=(0, -0.48, 0), parent=susp, col=col)
    make_cylinder("Cat_SteerPod", 0.034, 0.036, 0.066, segs=22, loc=(0, 0, -0.044), mat=mats["dark_housing"], parent=steer_pivot, col=col)
    make_box("Cat_YokeBar", (0.056, 0.155, 0.022), loc=(0, 0, -0.004), bevel=0.004, mat=mats["silver_metal"], parent=steer_pivot, col=col)
    make_sphere("Cat_SteerCap", r=0.052, scale=(1.02, 1.12, 0.58), theta_max=math.pi * 0.56, loc=(0, 0, 0.002), mat=mats["white_gloss"], parent=steer_pivot, col=col)
    make_cylinder("Cat_SteerDial", 0.022, 0.020, 0.008, segs=18, loc=(0, 0, 0.032), mat=mats["chrome_screw"], parent=steer_pivot, col=col)
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        make_torus(f"Cat_GripLoop_{tag}", 0.030, 0.0115, major_segs=26, minor_segs=12, loc=(0, side_y * 0.095, 0.002), scale=(1.25, 0.92, 1.0), mat=mats["dark_housing"], parent=steer_pivot, col=col)

    # --- 6. SPIRAL TAIL ---
    make_sphere("Cat_TailBase", r=0.068, scale=(1.1, 0.72, 1.3), segs=20, rings=16, loc=(-0.445, 0, 0.495), mat=mats["blue_shell"], parent=susp, col=col)
    tail_pts = [
        (-0.415, 0, 0.44), (-0.485, 0, 0.475), (-0.528, 0, 0.545),
        (-0.492, 0, 0.606), (-0.432, 0, 0.598), (-0.422, 0, 0.548), (-0.456, 0, 0.535),
    ]
    make_tube("Cat_SpiralTail", tail_pts, lambda t: 0.038 * (1.0 - 0.32 * t), samples=44, radial_segs=16, mat=mats["blue_shell"], parent=susp, col=col)
    make_sphere("Cat_TailTip", r=0.0255, segs=16, rings=12, loc=(-0.456, 0, 0.535), mat=mats["blue_shell"], parent=susp, col=col)

    # --- 7. HEAD & HEADPHONES ---
    head = make_empty("Cat_HeadAssembly", loc=(0.328, 0, 0.618), rot=(0, 0.14, 0), parent=susp, col=col)

    def head_deform(ux, uy, uz):
        cheek_boost = 1.0 + 0.068 * math.exp(-((uz + 0.24) / 0.44) ** 2)
        muzzle_out = 1.0 + 0.058 * max(0.0, ux) * math.exp(-((uz + 0.20) / 0.55) ** 2)
        return (ux * 0.208 * muzzle_out, uy * 0.214 * cheek_boost, uz * 0.194)

    make_sphere("Cat_Head", segs=56, rings=40, deform_fn=head_deform, uv_front_x=True, mat=mats["cat_head"], parent=head, col=col)

    # 3D Glossy Eyes + Bezels + Double Eyelashes (true protruding 3D dome lenses so head never clips them!)
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        az = side_y * 0.65
        ex, ey, ez = math.cos(az) * 0.207, math.sin(az) * 0.215, -0.022
        eye_dir = Vector((math.cos(az) * 1.5 - ex, math.sin(az) * 1.55 - ey, -0.042 - ez)).normalized()
        eye_rot = eye_dir.to_track_quat("Z", "Y").to_euler()
        eye_p = make_empty(f"Cat_Eye_{tag}", loc=(ex, ey, ez), rot=eye_rot, parent=head, col=col)

        make_torus(f"Cat_EyeBezel_{tag}", 0.064, 0.009, major_segs=36, minor_segs=12, loc=(0, 0, 0.004), scale=(0.88, 1.08, 0.72), mat=mats["pearl_gray"], parent=eye_p, col=col)
        # Sculpted outward-curving 3D glossy eye dome with planar front UVs!
        lens_mat = mats["cat_eye_L"] if side_y > 0 else mats["cat_eye_R"]
        lens_obj = make_sphere(
            f"Cat_EyeIris_{tag}", r=1.0, scale=(0.062 * 0.88, 0.062 * 1.08, 0.024),
            theta_max=math.pi * 0.50, segs=32, rings=16, loc=(0, 0, 0.003),
            mat=lens_mat, parent=eye_p, col=col,
        )
        # Re-map dome UVs cleanly from local XY so iris & catchlights center perfectly!
        uv_layer = lens_obj.data.uv_layers.active.data
        rx_e, ry_e = 0.062 * 0.88, 0.062 * 1.08
        for poly in lens_obj.data.polygons:
            for li in poly.loop_indices:
                vco = lens_obj.data.vertices[lens_obj.data.loops[li].vertex_index].co
                uv_layer[li].uv = (0.5 + vco.x / (2.0 * rx_e), 0.5 + vco.y / (2.0 * ry_e))
        lens_obj.data.update()

        # Eyelashes pointing outward away from nose
        ldir = 1.0 if side_y > 0 else -1.0
        add_screw(f"Cat_EyeScrew_{tag}", (ldir * 0.038, 0.042, 0.012), rot=(0, 0, 0), parent=eye_p)
        u_lash = [(ldir * 0.036, 0.046, 0.012), (ldir * 0.058, 0.060, 0.006), (ldir * 0.076, 0.074, -0.003)]
        l_lash = [(ldir * 0.042, 0.036, 0.012), (ldir * 0.066, 0.044, 0.005), (ldir * 0.088, 0.050, -0.004)]
        make_tube(f"Cat_UpperLash_{tag}", u_lash, lambda t: 0.0080 * (1 - 0.78 * t), samples=12, radial_segs=8, mat=mats["black_rubber"], parent=eye_p, col=col)
        make_tube(f"Cat_LowerLash_{tag}", l_lash, lambda t: 0.0086 * (1 - 0.78 * t), samples=12, radial_segs=8, mat=mats["black_rubber"], parent=eye_p, col=col)

    # 3D Cat Nose
    make_sphere("Cat_Nose", r=0.019, scale=(0.75, 1.15, 0.90), segs=20, rings=14, loc=(0.217, 0, -0.046), mat=mats["black_rubber"], parent=head, col=col)

    # 3D Pearl-Gray Forehead Bangs (3 sculpted lobes)
    bangs = make_empty("Cat_Bangs", loc=(0.146, 0, 0.126), rot=(0, 0.62, 0), parent=head, col=col)
    for idx, (bp, bs, br) in enumerate((
        ((0.002, 0.0, 0.014), (0.072, 0.042, 0.036), 0.0),
        ((-0.012, 0.044, 0.006), (0.062, 0.036, 0.032), 0.26),
        ((-0.012, -0.044, 0.006), (0.062, 0.036, 0.032), -0.26),
    )):
        make_sphere(f"Cat_BangLobe_{idx}", r=1.0, scale=bs, segs=22, rings=16, loc=bp, rot=(0, 0, br), mat=mats["pearl_gray"], parent=bangs, col=col)

    # 3D Beveled Cat Ears
    ear_pts = [(-0.056, 0.0)]
    ear_pts += quad_bezier_2d((-0.056, 0.0), (-0.034, 0.088), (0.0, 0.126), 10)
    ear_pts += quad_bezier_2d((0.0, 0.126), (0.038, 0.088), (0.058, 0.0), 10)
    ear_pts += quad_bezier_2d((0.058, 0.0), (0.0, -0.014), (-0.056, 0.0), 6)

    ear_in = [(-0.046, 0.008)]
    ear_in += quad_bezier_2d((-0.046, 0.008), (-0.026, 0.080), (0.0, 0.114), 8)
    ear_in += quad_bezier_2d((0.0, 0.114), (0.026, 0.080), (0.046, 0.008), 8)

    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        ear_p = make_empty(f"Cat_Ear_{tag}", loc=(-0.026, side_y * 0.122, 0.138), rot=(-side_y * 0.34, 0.10, side_y * 0.18), parent=head, col=col)
        make_extruded_poly(f"Cat_EarOuter_{tag}", ear_pts, depth=0.046, axis="X", center_axis=True, bevel=0.014, bevel_segs=4, mat=mats["blue_shell"], parent=ear_p, col=col)
        make_extruded_poly(f"Cat_EarFace_{tag}", ear_in, depth=0.014, axis="X", center_axis=False, bevel=0.004, bevel_segs=2, loc=(0.015, 0, 0.002), mat=mats["pearl_gray"], parent=ear_p, col=col)

    # Headphones: White Band + Cream Center Seam + Dark Grooves + Lathe Ear Cups + Glowing LED Grills + Real Cyan Point Lights!
    band_pts = []
    for i in range(33):
        ang = -math.pi * 0.5 + (i / 32) * math.pi
        band_pts.append((0.022 + 0.024 * math.cos(ang), -math.sin(ang) * 0.228, math.cos(ang) * 0.214 - 0.014))
    bm_obj = make_tube("Cat_Headband", band_pts, 0.023, samples=52, radial_segs=14, mat=mats["white_gloss"], parent=head, col=col)
    bm_obj.scale = (1.22, 1.0, 1.0)

    def offset_band(r_off, x_off):
        out = []
        for x, y, z in band_pts:
            ln = math.hypot(z + 0.014, y) or 1.0
            out.append((x + x_off, y + (y / ln) * r_off, z + ((z + 0.014) / ln) * r_off))
        return out

    make_tube("Cat_HeadbandCream", offset_band(0.022, 0.0), 0.0085, samples=48, radial_segs=8, mat=mats["cream_strip"], parent=head, col=col)
    for idx, dx in enumerate((-0.010, 0.010)):
        make_tube(f"Cat_HeadbandGroove_{idx}", offset_band(0.0225, dx), 0.0026, samples=48, radial_segs=6, mat=mats["dark_housing"], parent=head, col=col)

    cup_prof = [
        (0.066, 0.0), (0.095, 0.008), (0.098, 0.036),
        (0.088, 0.058), (0.068, 0.062), (0.062, 0.054),
    ]
    led_lights = []
    for side_y in (1, -1):
        tag = "L" if side_y > 0 else "R"
        cup = make_empty(f"Cat_EarCup_{tag}", loc=(0.004, side_y * 0.204, -0.044), rot=(-side_y * 0.08, 0, side_y * 0.05), parent=head, col=col)
        prof = [(r, side_y * ax) for r, ax in cup_prof]
        make_lathe(f"Cat_EarCupShell_{tag}", prof, segs=36, axis="Y", mat=mats["pearl_gray"], parent=cup, col=col)
        make_torus(
            f"Cat_EarCupHood_{tag}", 0.098, 0.0135, major_segs=28, minor_segs=10, arc=math.pi * 0.62,
            loc=(0.004, side_y * 0.026, 0.006), rot=(math.pi * 0.5, -math.pi * 0.19, 0),
            mat=mats["white_gloss"], parent=cup, col=col,
        )
        g_rot = (-math.pi * 0.5, 0, 0) if side_y > 0 else (math.pi * 0.5, 0, 0)
        make_uv_disc(f"Cat_EarCupLED_{tag}", 0.065, segs=32, loc=(0, side_y * 0.058, 0), rot=g_rot, mat=mats["speaker_led"], parent=cup, col=col)

        # Real cyan point light casting live glowing reflections onto mall floor & boy's shirt!
        ldata = bpy.data.lights.new(f"Cat_LEDLight_{tag}", type="POINT")
        ldata.color = hex_lin(0x28A6FF)[:3]
        ldata.energy = 12.0
        ldata.shadow_soft_size = 0.08
        lobj = bpy.data.objects.new(f"Cat_LEDLight_{tag}", ldata)
        lobj.location = (0, side_y * 0.11, 0)
        col.objects.link(lobj)
        lobj.parent = cup
        led_lights.append(ldata)

    # Local anchor coordinates inside CatCar_Suspension for Rider alignment
    bpy.context.view_layer.update()
    steer_mat = steer_pivot.matrix_local
    anchors = {
        "saddle_center": Vector((-0.175, 0.0, 0.448)),
        "start_button": Vector((-0.005, 0.0, 0.475)),
        "left_grip": steer_mat @ Vector((0.0, 0.095, 0.006)),
        "right_grip": steer_mat @ Vector((0.0, -0.095, 0.006)),
        "left_footrest": Vector((-0.050, 0.236, 0.195)),
        "right_footrest": Vector((-0.050, -0.236, 0.195)),
    }

    return {
        "col": col,
        "root": root,
        "suspension": susp,
        "steering_pivot": steer_pivot,
        "wheel_caps": wheel_caps,
        "led_lights": led_lights,
        "anchors": anchors,
    }
