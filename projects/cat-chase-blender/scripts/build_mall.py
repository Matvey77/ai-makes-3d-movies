"""Rich 36-meter Glossy Shopping Mall Promenade + Drift Obstacle + Smoke Pool for Blender 5.3.

Blender coordinates (Z-up, +X corridor forward, +Y camera side, back wall at y = -5.2):
  - Glossy porcelain tile floor with beige runner stripes + Planar LightProbe reflection!
  - 2 backlit luxury COACH boutiques with oak display tables, shelves & handbags
  - Sage-green feature walls, white promo kiosks, slanted SALE stands
  - Architectural columns with stone plinths, upper mezzanine glass balustrade,
    potted indoor mall ficus planters & overhead ceiling downlights
  - Hero drift obstacle at (x = 10.6, y = +0.15): glossy water puddle, yellow
    A-frame "ОСТОРОЖНО! МОКРЫЙ ПОЛ!" sign, and wobbling striped orange/white cone
  - 20-sphere deterministic 3D cartoon smoke puff pool
"""

import math
import bpy
from mathutils import Vector
from b_utils import (
    make_collection,
    make_empty,
    make_box,
    make_sphere,
    make_cylinder,
    make_uv_plane,
    make_uv_disc,
    link_obj,
)


def _add_potted_plant(name: str, loc, mats: dict, parent, col):
    g = make_empty(name, loc=loc, parent=parent, col=col)
    make_cylinder(f"{name}_Pot", 0.19, 0.25, 0.44, segs=24, loc=(0, 0, 0.22), mat=mats["planter_pot"], parent=g, col=col)
    make_cylinder(f"{name}_PotRim", 0.26, 0.26, 0.045, segs=24, loc=(0, 0, 0.435), mat=mats["dark_frame"], parent=g, col=col)
    make_cylinder(f"{name}_Soil", 0.22, 0.22, 0.04, segs=18, loc=(0, 0, 0.42), mat=mats["soil"], parent=g, col=col)
    make_cylinder(f"{name}_Stem", 0.026, 0.018, 0.56, segs=12, loc=(0, 0, 0.66), mat=mats["soil"], parent=g, col=col)
    foliage = [
        ((0.0, 0.0, 1.00), (0.24, 0.24, 0.19)),
        ((0.15, 0.10, 0.86), (0.18, 0.16, 0.14)),
        ((-0.15, -0.09, 0.88), (0.18, 0.17, 0.14)),
        ((0.09, -0.15, 0.78), (0.17, 0.16, 0.13)),
        ((-0.11, 0.15, 0.80), (0.16, 0.15, 0.13)),
        ((0.0, 0.06, 1.14), (0.15, 0.15, 0.13)),
        ((-0.05, -0.04, 0.72), (0.19, 0.18, 0.14)),
    ]
    for idx, (floc, fsc) in enumerate(foliage):
        make_sphere(f"{name}_Leaf_{idx}", r=1.0, scale=fsc, segs=18, rings=14, loc=floc, mat=mats["plant_leaf"], parent=g, col=col)


def build_mall(mats: dict) -> dict:
    col = make_collection("Mall_Set")
    root = make_empty("Mall_Root", loc=(0, 0, 0), col=col)

    # --- 1. GLOSSY PORCELAIN FLOOR (x = -10..+32, y = -7..+7, z = 0) ---
    make_uv_plane(
        "Mall_Floor", 42.0, 14.0, loc=(11.0, 0.0, 0.0), rot=(0, 0, 0),
        uv_repeat=(6.6, 2.5), mat=mats["mall_floor"], parent=root, col=col,
    )

    # Planar Reflection LightProbe aligned cleanly to floor z = 0 for razor-sharp EEVEE tile reflections!
    probe_data = bpy.data.lightprobes.new("Mall_FloorPlanarProbe", "PLANE")
    probe_data.influence_distance = 0.55
    probe_data.clip_start = 0.01
    probe_obj = bpy.data.objects.new("Mall_FloorPlanarProbe", probe_data)
    probe_obj.location = (11.0, 0.0, 0.002)
    probe_obj.scale = (24.0, 9.0, 1.0)
    link_obj(probe_obj, col)
    probe_obj.parent = root

    # --- 2. FAR MALL WALL, MEZZANINE BALUSTRADE, BOUTIQUES, KIOSKS & COLUMNS (y = -5.2) ---
    wall_y = -5.2
    face_cam_rot = (math.pi * 0.5, 0, math.pi)  # +Y normal, u=0 on +X (screen left), u=1 on -X (screen right)!

    make_uv_plane("Mall_BackWall", 46.0, 6.2, loc=(11.0, wall_y, 3.1), rot=face_cam_rot, mat=mats["wall_white"], parent=root, col=col)
    # Dark floor baseboard skirting along the far wall
    make_box("Mall_Baseboard", (46.0, 0.06, 0.16), loc=(11.0, wall_y + 0.03, 0.08), mat=mats["dark_frame"], parent=root, col=col)

    # Architectural upper mezzanine ledge + glass railing (adds genuine 2-story shopping mall depth!)
    make_box("Mall_MezzLedge", (46.0, 0.35, 0.22), loc=(11.0, wall_y + 0.16, 3.42), bevel=0.015, mat=mats["pillar"], parent=root, col=col)
    make_box("Mall_MezzGlass", (46.0, 0.03, 0.92), loc=(11.0, wall_y + 0.28, 3.98), mat=mats["glass_rail"], parent=root, col=col)
    make_box("Mall_MezzHandrail", (46.0, 0.06, 0.045), loc=(11.0, wall_y + 0.28, 4.46), bevel=0.008, mat=mats["silver_metal"], parent=root, col=col)

    # Overhead ceiling slab so planar reflections catch real mall architecture above
    make_box("Mall_Ceiling", (46.0, 16.0, 0.2), loc=(11.0, 0.0, 4.65), mat=mats["wall_white"], parent=root, col=col)

    # Sage-green atrium sections & white promo kiosks (x = 1.2, 13.5)
    for idx, gx in enumerate((1.2, 13.5)):
        make_uv_plane(f"Mall_GreenPanel_{idx}", 4.6, 3.35, loc=(gx, wall_y + 0.03, 1.675), rot=face_cam_rot, mat=mats["sage_green"], parent=root, col=col)
        kiosk = make_empty(f"Mall_Kiosk_{idx}", loc=(gx, wall_y + 0.85, 0.0), parent=root, col=col)
        make_box(f"Mall_KioskBody_{idx}", (1.82, 0.62, 1.18), loc=(0, 0, 0.59), bevel=0.015, mat=mats["wall_white"], parent=kiosk, col=col)
        make_uv_plane(f"Mall_KioskFront_{idx}", 1.76, 1.14, loc=(0, 0.316, 0.59), rot=face_cam_rot, mat=mats["kiosk_front"], parent=kiosk, col=col)

    # Luxury COACH Flagship Boutiques (x = 7.6, 19.2)
    for idx, bx in enumerate((7.6, 19.2)):
        make_box(f"Mall_CoachPortalTop_{idx}", (4.48, 0.28, 0.20), loc=(bx, wall_y + 0.14, 3.06), bevel=0.01, mat=mats["dark_frame"], parent=root, col=col)
        for j, dx in enumerate((-2.15, 2.15)):
            make_box(f"Mall_CoachPortalCol_{idx}_{j}", (0.18, 0.28, 3.06), loc=(bx + dx, wall_y + 0.14, 1.53), bevel=0.008, mat=mats["dark_frame"], parent=root, col=col)
        make_uv_plane(f"Mall_CoachInterior_{idx}", 4.14, 2.98, loc=(bx, wall_y + 0.04, 1.49), rot=face_cam_rot, mat=mats["boutique_wall"], parent=root, col=col)
        make_uv_plane(f"Mall_CoachCove_{idx}", 3.84, 0.18, loc=(bx, wall_y + 0.06, 2.76), rot=face_cam_rot, mat=mats["boutique_cove"], parent=root, col=col)

        # Warm backlit oak display cabinets + luxury display handbags
        for i in (-1, 0, 1):
            sx = bx + i * 1.24
            make_box(f"Mall_OakCab_{idx}_{i}", (0.96, 0.36, 0.92), loc=(sx, wall_y + 0.22, 0.46), bevel=0.010, mat=mats["warm_wood"], parent=root, col=col)
            make_box(f"Mall_OakUpper_{idx}_{i}", (0.96, 0.26, 0.06), loc=(sx, wall_y + 0.18, 1.65), bevel=0.006, mat=mats["warm_wood"], parent=root, col=col)
            bmat = mats["bag_black"] if i == 0 else mats["bag_brown"]
            make_box(f"Mall_DispBag_{idx}_{i}", (0.26, 0.12, 0.22), loc=(sx, wall_y + 0.24, 1.03), bevel=0.012, mat=bmat, parent=root, col=col)
            make_box(f"Mall_DispBagClasp_{idx}_{i}", (0.04, 0.13, 0.03), loc=(sx, wall_y + 0.24, 1.06), mat=mats["gold"], parent=root, col=col)

        # Crisp dark luxury fascia bar + backlit COACH sign (high contrast & boutique realism!)
        make_box(f"Mall_CoachFascia_{idx}", (2.68, 0.06, 0.58), loc=(bx, wall_y + 0.08, 2.38), bevel=0.008, mat=mats["dark_frame"], parent=root, col=col)
        make_uv_plane(f"Mall_CoachSign_{idx}", 2.24, 0.56, loc=(bx, wall_y + 0.118, 2.38), rot=face_cam_rot, mat=mats["coach_sign"], parent=root, col=col)
        # Adjacent glowing lightbox display
        make_box(f"Mall_LightboxFrame_{idx}", (1.36, 0.10, 3.04), loc=(bx - 2.92, wall_y + 0.06, 1.54), bevel=0.008, mat=mats["dark_frame"], parent=root, col=col)
        make_uv_plane(f"Mall_Lightbox_{idx}", 1.24, 2.92, loc=(bx - 2.92, wall_y + 0.115, 1.54), rot=face_cam_rot, mat=mats["lightbox_emit"], parent=root, col=col)

    # Slanted red-header promo boards
    for idx, sx in enumerate((-2.0, -3.0, 10.6, 16.0)):
        stand = make_empty(f"Mall_Stand_{idx}", loc=(sx, wall_y + 0.65, 0.0), parent=root, col=col)
        make_box(f"Mall_StandBase_{idx}", (0.86, 0.26, 0.06), loc=(0, 0, 0.03), bevel=0.006, mat=mats["dark_frame"], parent=stand, col=col)
        make_box(f"Mall_StandPanel_{idx}", (0.84, 0.05, 1.82), loc=(0, 0, 1.05), rot=(0.07, 0, 0), bevel=0.008, mat=mats["wall_white"], parent=stand, col=col)
        make_uv_plane(f"Mall_StandPoster_{idx}", 0.76, 1.70, loc=(0, 0.030, 1.05), rot=(math.pi * 0.5 + 0.07, 0, math.pi), mat=mats["promo_board"], parent=stand, col=col)

    make_uv_plane("Mall_FarPoster", 2.8, 3.35, loc=(-4.8, wall_y + 0.03, 1.675), rot=face_cam_rot, mat=mats["dark_poster"], parent=root, col=col)

    # Architectural columns spaced down the promenade + potted indoor plants beside select columns!
    for idx, px in enumerate((-3.5, 4.2, 11.4, 16.8, 23.0)):
        make_box(f"Mall_Pillar_{idx}", (0.62, 0.62, 4.65), loc=(px, -3.55, 2.325), bevel=0.020, bevel_segs=3, mat=mats["pillar"], parent=root, col=col)
        make_box(f"Mall_PillarPlinth_{idx}", (0.70, 0.70, 0.24), loc=(px, -3.55, 0.12), bevel=0.012, mat=mats["dark_frame"], parent=root, col=col)
        if idx in (1, 3, 4):
            _add_potted_plant(f"Mall_Planter_{idx}", (px + 0.62, -3.55, 0.0), mats, root, col)

    # Overhead recessed ceiling downlights (visible in glossy floor planar reflection!)
    dl_idx = 0
    for ix in range(-4, 27, 2):
        for dy in (-2.8, -0.2, 2.4):
            make_uv_disc(f"Mall_Downlight_{dl_idx}", 0.18, segs=18, loc=(float(ix), dy, 4.52), rot=(math.pi, 0, 0), mat=mats["downlight_emit"], parent=root, col=col)
            dl_idx += 1

    # --- 3. HERO DRIFT OBSTACLE AT (x = 10.6, y = +0.15) ---
    obs_root = make_empty("Obstacle_Root", loc=(10.6, 0.15, 0.0), parent=root, col=col)

    # Glossy water puddle
    make_uv_disc("Obstacle_Puddle", 1.02, segs=36, loc=(-0.32, -0.08, 0.005), scale=(1.42, 0.92, 1.0), mat=mats["puddle"], parent=obs_root, col=col)

    # Yellow folding A-frame caution sign ("ОСТОРОЖНО! МОКРЫЙ ПОЛ!")
    sign_pivot = make_empty("Obstacle_SignPivot", loc=(0.32, -0.28, 0.0), rot=(0, 0, -0.42), parent=obs_root, col=col)
    for idx, sy in enumerate((1, -1)):
        # Parent sticker directly to tilted board so it NEVER clips through the board!
        rot_x = sy * 0.26
        board = make_box(f"Obstacle_SignBoard_{idx}", (0.38, 0.022, 0.64), loc=(0, sy * 0.105, 0.30), rot=(rot_x, 0, 0), bevel=0.005, mat=mats["sign_yellow"], parent=sign_pivot, col=col)
        if sy > 0:
            # Local +Y face of board faces camera: rot=(pi/2, 0, pi) reads left-to-right!
            make_uv_plane(f"Obstacle_SignSticker_{idx}", 0.355, 0.605, loc=(0, 0.013, 0), rot=(math.pi * 0.5, 0, math.pi), mat=mats["sign_face"], parent=board, col=col)
        else:
            make_uv_plane(f"Obstacle_SignSticker_{idx}", 0.355, 0.605, loc=(0, -0.013, 0), rot=(math.pi * 0.5, 0, 0), mat=mats["sign_face"], parent=board, col=col)

    # Striped orange/white traffic cone (wobbles hilariously on boy's close drift at t = 14.0s!)
    cone_pivot = make_empty("Obstacle_ConePivot", loc=(-0.22, 0.10, 0.0), parent=obs_root, col=col)
    make_box("Obstacle_ConeBase", (0.30, 0.30, 0.032), loc=(0, 0, 0.016), bevel=0.006, mat=mats["cone_orange"], parent=cone_pivot, col=col)
    make_cylinder("Obstacle_ConeBody", 0.11, 0.024, 0.46, segs=24, loc=(0, 0, 0.245), mat=mats["cone_orange"], parent=cone_pivot, col=col)
    make_cylinder("Obstacle_ConeStripe1", 0.074, 0.058, 0.075, segs=24, loc=(0, 0, 0.275), mat=mats["cone_white"], parent=cone_pivot, col=col)
    make_cylinder("Obstacle_ConeStripe2", 0.099, 0.085, 0.065, segs=24, loc=(0, 0, 0.145), mat=mats["cone_white"], parent=cone_pivot, col=col)

    # --- 4. DETERMINISTIC 3D SMOKE / DRIFT PUFF POOL (20 sculpted cartoon puffs!) ---
    smoke_col = make_collection("FX_Smoke")
    smoke_pool = []
    for i in range(20):
        # Slightly lumpy stylized cloud puff
        def puff_deform(ux, uy, uz, seed=i):
            wob = 1.0 + 0.12 * math.sin(ux * 5 + seed) * math.cos(uy * 5 - seed)
            return (ux * 0.115 * wob, uy * 0.115 * wob, uz * 0.105 * wob)
        p = make_sphere(f"Smoke_Puff_{i:02d}", segs=18, rings=12, deform_fn=puff_deform, loc=(0, 0, -5.0), mat=mats["smoke_puff"], col=smoke_col)
        smoke_pool.append(p)

    return {
        "col": col,
        "root": root,
        "probe": probe_obj,
        "sign_pivot": sign_pivot,
        "cone_pivot": cone_pivot,
        "smoke_pool": smoke_pool,
    }
