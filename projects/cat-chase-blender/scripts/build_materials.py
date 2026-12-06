"""Version-proof Blender 5.3 PBR material library for cat-chase-blender."""

import os
import bpy
from b_utils import hex_lin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX_DIR = os.path.join(ROOT, "textures")


def _load_image(filename: str, non_color: bool = False):
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    return img


def _new_mat(name: str):
    mat = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    return mat, nt, bsdf


def _set_sock(bsdf, names, value):
    if isinstance(names, str):
        names = (names,)
    for nm in names:
        s = bsdf.inputs.get(nm)
        if s is not None:
            s.default_value = value
            return s
    return None


def make_pbr_mat(name: str, color_hex: int, roughness: float = 0.5, metallic: float = 0.0,
                 coat: float = 0.0, coat_roughness: float = 0.05,
                 emissive_hex: int = None, emissive_strength: float = 0.0,
                 alpha: float = 1.0, ior: float = 1.45, transmission: float = 0.0):
    mat, nt, bsdf = _new_mat(name)
    _set_sock(bsdf, "Base Color", hex_lin(color_hex))
    _set_sock(bsdf, "Roughness", roughness)
    _set_sock(bsdf, "Metallic", metallic)
    _set_sock(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_sock(bsdf, ("Coat Roughness", "Clearcoat Roughness"), coat_roughness)
    _set_sock(bsdf, "IOR", ior)
    _set_sock(bsdf, ("Transmission Weight", "Transmission"), transmission)
    if alpha < 1.0:
        _set_sock(bsdf, "Alpha", alpha)
        if hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    if emissive_hex is not None:
        _set_sock(bsdf, ("Emission Color", "Emission"), hex_lin(emissive_hex))
        _set_sock(bsdf, "Emission Strength", emissive_strength)
    return mat


def make_tex_mat(name: str, albedo_file: str = None, color_hex: int = None,
                 roughness_file: str = None, roughness: float = 0.4,
                 bump_file: str = None, bump_strength: float = 0.15, bump_dist: float = 0.005,
                 emissive_file: str = None, emissive_strength: float = 0.0,
                 metallic: float = 0.0, coat: float = 0.0, coat_roughness: float = 0.05,
                 use_alpha: bool = False, uv_scale=(1.0, 1.0), emission_only: bool = False):
    mat, nt, bsdf = _new_mat(name)
    _set_sock(bsdf, "Roughness", roughness)
    _set_sock(bsdf, "Metallic", metallic)
    _set_sock(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_sock(bsdf, ("Coat Roughness", "Clearcoat Roughness"), coat_roughness)
    if color_hex is not None:
        _set_sock(bsdf, "Base Color", hex_lin(color_hex))

    uv_node = None
    map_node = None
    if uv_scale != (1.0, 1.0):
        uv_node = nt.nodes.new("ShaderNodeTexCoord")
        map_node = nt.nodes.new("ShaderNodeMapping")
        map_node.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(uv_node.outputs["UV"], map_node.inputs["Vector"])

    def add_tex(filename: str, non_color: bool = False):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _load_image(filename, non_color=non_color)
        if map_node is not None:
            nt.links.new(map_node.outputs["Vector"], tex.inputs["Vector"])
        return tex

    if albedo_file:
        t_col = add_tex(albedo_file, non_color=False)
        if emission_only:
            _set_sock(bsdf, "Base Color", (0.0, 0.0, 0.0, 1.0))
            nt.links.new(t_col.outputs["Color"], bsdf.inputs.get("Emission Color") or bsdf.inputs["Emission"])
            _set_sock(bsdf, "Emission Strength", emissive_strength if emissive_strength > 0 else 1.5)
        else:
            nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
        if use_alpha:
            nt.links.new(t_col.outputs["Alpha"], bsdf.inputs["Alpha"])
            if hasattr(mat, "blend_method"):
                mat.blend_method = "BLEND"

    if roughness_file:
        t_r = add_tex(roughness_file, non_color=True)
        nt.links.new(t_r.outputs["Color"], bsdf.inputs["Roughness"])

    if bump_file:
        t_b = add_tex(bump_file, non_color=True)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = bump_dist
        nt.links.new(t_b.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emissive_file:
        t_em = add_tex(emissive_file, non_color=False)
        em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if em_sock is not None:
            nt.links.new(t_em.outputs["Color"], em_sock)
        _set_sock(bsdf, "Emission Strength", emissive_strength)

    return mat


def build_all_materials() -> dict:
    """Create and return the full named material palette for the scene."""
    m = {}

    # --- Blue Cat Ride-On ---
    m["blue_shell"] = make_pbr_mat("Cat_BlueShell", 0x025CC4, roughness=0.14, metallic=0.04, coat=1.0, coat_roughness=0.03)
    m["white_gloss"] = make_pbr_mat("Cat_WhiteGloss", 0xF1F3F6, roughness=0.18, metallic=0.02, coat=0.90, coat_roughness=0.07)
    m["cream_strip"] = make_pbr_mat("Cat_CreamStrip", 0xE6E2D8, roughness=0.32, coat=0.45)
    m["pearl_gray"] = make_pbr_mat("Cat_PearlGray", 0xCFD5DC, roughness=0.20, metallic=0.06, coat=0.85, coat_roughness=0.08)
    m["champagne_trim"] = make_pbr_mat("Cat_ChampagneTrim", 0xB8B2A6, roughness=0.32, metallic=0.20, coat=0.45)
    m["black_rubber"] = make_pbr_mat("Cat_BlackRubber", 0x1F2227, roughness=0.52, metallic=0.04)
    m["dark_housing"] = make_pbr_mat("Cat_DarkHousing", 0x22262D, roughness=0.38, metallic=0.28)
    m["silver_metal"] = make_pbr_mat("Cat_SilverMetal", 0xC6CDD6, roughness=0.22, metallic=0.88)
    m["chrome_screw"] = make_pbr_mat("Cat_ChromeScrew", 0xE2E8F0, roughness=0.14, metallic=0.95)
    m["saddle_leather"] = make_pbr_mat("Cat_SaddleLeather", 0x17191E, roughness=0.34, metallic=0.04, coat=0.35, coat_roughness=0.22)
    m["cat_head"] = make_tex_mat("Cat_HeadMask", albedo_file="cat_head_mask.png", roughness=0.15, metallic=0.03, coat=1.0, coat_roughness=0.04)
    m["cat_eye_L"] = make_tex_mat("Cat_EyeL", albedo_file="cat_eye_L.png", roughness=0.04, coat=1.0, coat_roughness=0.02)
    m["cat_eye_R"] = make_tex_mat("Cat_EyeR", albedo_file="cat_eye_R.png", roughness=0.04, coat=1.0, coat_roughness=0.02)
    m["speaker_led"] = make_tex_mat(
        "Cat_SpeakerLED",
        albedo_file="led_grill_albedo.png",
        emissive_file="led_grill_emit.png",
        emissive_strength=2.8,
        roughness=0.26,
        metallic=0.18,
    )
    m["start_btn_led"] = make_pbr_mat(
        "Cat_StartBtnLED", 0xBCE0FF, roughness=0.15, metallic=0.4,
        emissive_hex=0x32A8FF, emissive_strength=2.2,
    )
    m["footrest"] = make_tex_mat(
        "Cat_FootrestMetal", color_hex=0xD8E0E8,
        roughness_file="diamond_plate_rough.png",
        bump_file="diamond_plate_bump.png", bump_strength=0.35, bump_dist=0.004,
        metallic=0.90, uv_scale=(2.6, 1.4),
    )
    m["wheel_cap"] = make_tex_mat(
        "Cat_WheelCap", albedo_file="wheel_cap.png",
        bump_file="wheel_cap_bump.png", bump_strength=0.25, bump_dist=0.004,
        roughness=0.26, metallic=0.22, coat=0.55,
    )
    m["medallion"] = make_tex_mat("Cat_Medallion", albedo_file="chest_medallion.png", roughness=0.18, coat=0.85)
    m["nose_badge"] = make_tex_mat("Cat_NoseBadge", albedo_file="nose_badge.png", roughness=0.16, coat=0.90)

    # --- Boy Rider ---
    m["boy_skin"] = make_pbr_mat("Boy_Skin", 0xDFA782, roughness=0.56)
    m["boy_hair"] = make_pbr_mat("Boy_Hair", 0x1D1917, roughness=0.64, coat=0.04, coat_roughness=0.45)
    m["boy_face_smug"] = make_tex_mat("Boy_Face_Smug", albedo_file="boy_face_smug.png", roughness=0.54)
    m["boy_face_shocked"] = make_tex_mat("Boy_Face_Shocked", albedo_file="boy_face_shocked.png", roughness=0.54)
    m["boy_face_gleeful"] = make_tex_mat("Boy_Face_Gleeful", albedo_file="boy_face_gleeful.png", roughness=0.54)
    m["boy_tshirt"] = make_tex_mat("Boy_Tshirt", albedo_file="boy_tshirt.png", roughness=0.84)
    m["boy_white_cloth"] = make_pbr_mat("Boy_WhiteCloth", 0xF2F3F4, roughness=0.85)
    m["boy_sleeve"] = make_tex_mat("Boy_Sleeve", albedo_file="boy_sleeve.png", roughness=0.84)
    m["boy_joggers"] = make_pbr_mat("Boy_Joggers", 0x929CA8, roughness=0.88)
    m["boy_cuff"] = make_pbr_mat("Boy_JoggerCuff", 0x7C8692, roughness=0.90)
    m["boy_red_tag"] = make_pbr_mat("Boy_RedTag", 0xC43D45, roughness=0.78)
    m["boy_watch_band"] = make_pbr_mat("Boy_WatchBand", 0x7EC2EA, roughness=0.38, coat=0.25)
    m["boy_watch_face"] = make_pbr_mat("Boy_WatchFace", 0x141F2B, roughness=0.10, coat=0.95)
    m["sneaker_upper"] = make_tex_mat("Boy_SneakerUpper", albedo_file="sneaker_upper.png", roughness=0.68)
    m["sneaker_mint"] = make_pbr_mat("Boy_SneakerMint", 0x4CC2AC, roughness=0.52)
    m["sneaker_yellow"] = make_pbr_mat("Boy_SneakerYellow", 0xD9E245, roughness=0.48)
    m["sneaker_dark"] = make_pbr_mat("Boy_SneakerDark", 0x242B35, roughness=0.72)

    # --- Angry Mom ---
    m["mom_skin"] = make_pbr_mat("Mom_Skin", 0xE6B492, roughness=0.54)
    m["mom_face_angry"] = make_tex_mat("Mom_Face_Angry", albedo_file="mom_face_angry.png", roughness=0.52)
    m["mom_face_exhausted"] = make_tex_mat("Mom_Face_Exhausted", albedo_file="mom_face_exhausted.png", roughness=0.54)
    m["mom_hair"] = make_pbr_mat("Mom_Hair", 0x2B1E19, roughness=0.58, coat=0.08, coat_roughness=0.40)
    m["mom_cardigan"] = make_pbr_mat("Mom_Cardigan", 0xD63646, roughness=0.80)
    m["mom_blouse"] = make_pbr_mat("Mom_Blouse", 0xF5EFE6, roughness=0.82)
    m["mom_pants"] = make_pbr_mat("Mom_Pants", 0x242F42, roughness=0.82)
    m["mom_shoe_white"] = make_pbr_mat("Mom_ShoeWhite", 0xF2F4F7, roughness=0.55)
    m["mom_shoe_accent"] = make_pbr_mat("Mom_ShoeAccent", 0xD63646, roughness=0.48)
    m["mom_bag"] = make_pbr_mat("Mom_Handbag", 0xC67B38, roughness=0.32, coat=0.42, coat_roughness=0.18)
    m["gold"] = make_pbr_mat("Gold_Metal", 0xEFC04B, roughness=0.20, metallic=0.92)
    m["anger_vein"] = make_tex_mat("Mom_AngerVein", albedo_file="anger_vein.png", use_alpha=True, emission_only=True, emissive_strength=1.8)

    # --- Mall Promenade & Props ---
    m["mall_floor"] = make_tex_mat(
        "Mall_FloorTiles",
        albedo_file="mall_tiles_albedo.png",
        roughness_file="mall_tiles_roughness.png",
        bump_file="mall_tiles_bump.png", bump_strength=0.06, bump_dist=0.002,
        metallic=0.02, coat=0.92, coat_roughness=0.04,
    )
    m["wall_white"] = make_pbr_mat("Mall_WallWhite", 0xECE7E0, roughness=0.78)
    m["pillar"] = make_pbr_mat("Mall_Pillar", 0xE6E1D9, roughness=0.66)
    m["dark_frame"] = make_pbr_mat("Mall_DarkFrame", 0x242222, roughness=0.42, metallic=0.15)
    m["warm_wood"] = make_pbr_mat("Mall_WarmOak", 0xCFAF82, roughness=0.52, coat=0.18)
    m["sage_green"] = make_pbr_mat("Mall_SageGreen", 0x4A5E4E, roughness=0.80)
    m["boutique_wall"] = make_pbr_mat("Mall_BoutiqueWall", 0xEEDDC4, roughness=0.68)
    m["boutique_cove"] = make_pbr_mat("Mall_BoutiqueCove", 0xFFF5E2, roughness=0.3, emissive_hex=0xFFF0D2, emissive_strength=3.6)
    m["downlight_emit"] = make_pbr_mat("Mall_Downlight", 0xFFF9EE, roughness=0.2, emissive_hex=0xFFF6E6, emissive_strength=5.5)
    m["lightbox_emit"] = make_pbr_mat("Mall_Lightbox", 0xF5F8FC, roughness=0.25, emissive_hex=0xEFF5FF, emissive_strength=1.8)
    m["coach_sign"] = make_tex_mat("Mall_CoachSign", albedo_file="coach_sign.png", use_alpha=True, emission_only=True, emissive_strength=2.6)
    m["kiosk_front"] = make_tex_mat("Mall_KioskFront", albedo_file="kiosk_front.png", roughness=0.45, coat=0.25)
    m["promo_board"] = make_tex_mat("Mall_PromoBoard", albedo_file="promo_board.png", roughness=0.48, coat=0.2)
    m["dark_poster"] = make_pbr_mat("Mall_DarkPoster", 0x5C4B40, roughness=0.72)
    m["bag_brown"] = make_pbr_mat("Mall_DisplayBagBrown", 0x8C5530, roughness=0.38, coat=0.3)
    m["bag_black"] = make_pbr_mat("Mall_DisplayBagBlack", 0x232020, roughness=0.38, coat=0.35)
    m["glass_rail"] = make_pbr_mat("Mall_GlassRailing", 0xDDF0FF, roughness=0.06, alpha=0.28, transmission=0.6, coat=0.9)
    m["planter_pot"] = make_pbr_mat("Mall_PlanterPot", 0xD8D4CC, roughness=0.58)
    m["plant_leaf"] = make_pbr_mat("Mall_PlantLeaf", 0x3D6E46, roughness=0.48, coat=0.15)
    m["soil"] = make_pbr_mat("Mall_Soil", 0x3E2F26, roughness=0.92)

    # --- Wet Floor Obstacle & FX ---
    m["puddle"] = make_pbr_mat("FX_WaterPuddle", 0x5EC0F2, roughness=0.02, metallic=0.08, coat=1.0, coat_roughness=0.01, alpha=0.52)
    m["sign_yellow"] = make_pbr_mat("Obs_SignYellow", 0xF5C71A, roughness=0.36, coat=0.25)
    m["sign_face"] = make_tex_mat("Obs_SignFace", albedo_file="wet_floor_sign.png", roughness=0.34, coat=0.25)
    m["cone_orange"] = make_pbr_mat("Obs_ConeOrange", 0xFF5A16, roughness=0.36, coat=0.3)
    m["cone_white"] = make_pbr_mat("Obs_ConeWhite", 0xF5F8FA, roughness=0.28, coat=0.35, emissive_hex=0xFFFFFF, emissive_strength=0.18)
    m["smoke_puff"] = make_pbr_mat("FX_SmokePuff", 0xF5F8FF, roughness=0.92, alpha=1.0)
    m["steam_puff"] = make_pbr_mat("FX_SteamPuff", 0xFFFFFF, roughness=0.92, alpha=1.0)
    for k in ("smoke_puff", "steam_puff"):
        bsdf = next(n for n in m[k].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        _set_sock(bsdf, ("Subsurface Weight", "Subsurface"), 0.35)
        _set_sock(bsdf, "Emission Color", hex_lin(0xF8FBFF))
        _set_sock(bsdf, "Emission Strength", 0.14)

    return m
