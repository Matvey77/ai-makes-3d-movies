"""720-frame (24.0s @ 30fps) deterministic comedy chase choreography for Blender 5.3.

Faithfully mirrors all 6 shots & 9 camera beats of cat-chase-video/src/chaseDirector.js
using exact right-handed coordinate mapping (x_B, y_B, z_B) = (x_T, -z_T, y_T),
real Blender Armature poses for Mom_Rig, Blender 5.3 slotted Action fcurves,
CONSTANT camera cuts for clean Motion Blur, animated DOF, tracking cinema lights,
and Blender 5.3 Compositor Bloom for the cyan LED headphones.
"""

import math
import bpy
from bpy_extras import anim_utils
from mathutils import Euler, Matrix, Vector
from b_utils import hex_lin, make_collection, link_obj

# Pure right-handed +90 deg X rotation mapping Three.js (X, Y_up, Z) -> Blender (X, -Z, Y_up)
T_MAT = Matrix(((1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)))
T_INV = T_MAT.transposed()


def clamp(v, lo, hi):
    return hi if v > hi else (lo if v < lo else v)


def lerp(a, b, t):
    return a + (b - a) * t


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def t_rot_to_b(rx: float, ry: float, rz: float) -> Euler:
    r_t = Euler((rx, ry, rz), "XYZ").to_matrix()
    return (T_MAT @ r_t @ T_INV).to_euler("XYZ")


def t_rot_to_bone(pb, rx: float, ry: float, rz: float) -> Euler:
    r_t = Euler((rx, ry, rz), "XYZ").to_matrix()
    r_w = T_MAT @ r_t @ T_INV
    b_rest = pb.bone.matrix_local.to_3x3()
    return (b_rest.transposed() @ r_w @ b_rest).to_euler("XYZ")


def t_delta_to_bone(pb, dx_t: float, dy_t: float, dz_t: float) -> Vector:
    v_w = Vector((dx_t, -dz_t, dy_t))
    b_rest = pb.bone.matrix_local.to_3x3()
    return b_rest.transposed() @ v_w


def get_fcurves(obj_or_id):
    ad = getattr(obj_or_id, "animation_data", None)
    if not ad or not ad.action:
        return []
    if hasattr(ad, "action_slot") and ad.action_slot:
        cb = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        return list(cb.fcurves) if cb else []
    return list(getattr(ad.action, "fcurves", []))


def eval_car_pose(t: float) -> dict:
    x = z = yaw = speed = steer = roll = pitch = bounce_y = wheel_angle = 0.0
    squash_y = stretch_x = 1.0
    led_intensity = 1.6
    start_btn_glow = 0.8

    if t < 3.2:
        boot = smoothstep(0.45, 0.75, t)
        start_btn_glow = 0.6 + boot * 2.8 * (0.7 + 0.3 * math.sin(t * 10.0))
        led_intensity = 0.7 + boot * (1.8 + 0.5 * math.sin(t * 7.0))
        bounce_y = math.sin(t * 5.0) * 0.004 * boot
    elif t < 3.85:
        u = (t - 3.2) / 0.65
        sq = math.sin(u * math.pi * 0.85)
        squash_y = 1.0 - 0.16 * sq
        stretch_x = 1.0 + 0.10 * sq
        pitch = 0.08 * sq
        wheel_angle = u * 18.0
        led_intensity = 3.2 + 1.2 * math.sin(t * 28.0)
        start_btn_glow = 3.6
    elif t < 12.6:
        dt = t - 3.85
        launch_pop = math.exp(-dt * 4.5)
        squash_y = 1.0 + 0.09 * launch_pop
        stretch_x = 1.0 - 0.06 * launch_pop
        pitch = 0.12 * launch_pop + math.sin(t * 14.0) * 0.012
        accel_dist = (0.5 * (1.08 / 0.7) * dt * dt) if dt < 0.7 else (0.378 + (dt - 0.7) * 1.05)
        x = accel_dist
        speed = ((1.08 / 0.7) * dt) if dt < 0.7 else 1.05
        sm = smoothstep(0.5, 1.8, dt)
        z = math.sin(dt * 1.65) * 0.14 * sm
        dzdt = math.cos(dt * 1.65) * 0.14 * 1.65 * sm
        yaw = -math.atan2(dzdt, max(0.2, speed)) * 0.8
        steer = yaw * 1.5
        roll = -dzdt * 0.25
        bounce_y = abs(math.sin(dt * 13.0)) * 0.014
        wheel_angle = 18.0 + accel_dist * 9.5
        led_intensity = 2.6 + 0.9 * math.sin(t * 16.0)
        start_btn_glow = 2.0
    elif t < 16.2:
        u = (t - 12.6) / 3.6
        x = lerp(8.8, 13.6, u)
        drift_arc = math.sin(u * math.pi)
        z = -1.38 * (max(0.0, drift_arc) ** 1.15)
        dx = 4.8 / 3.6
        dz = -1.38 * math.pi * math.cos(u * math.pi) / 3.6
        base_yaw = -math.atan2(dz, dx)
        slip = math.sin(clamp((u - 0.15) / 0.70, 0.0, 1.0) * math.pi)
        yaw = base_yaw + 0.44 * slip
        steer = -0.55 * slip
        roll = 0.19 * slip
        pitch = 0.03 * slip
        squash_y = 1.0 - 0.05 * slip
        bounce_y = abs(math.sin(t * 15.0)) * 0.015
        wheel_angle = 18.0 + x * 9.5 + slip * 8.0
        led_intensity = 3.4 + 1.1 * math.sin(t * 22.0)
        start_btn_glow = 2.8
    elif t < 21.3:
        u = (t - 16.2) / 5.1
        eased = (u / 0.75) * 0.88 if u < 0.75 else (0.88 + 0.12 * smoothstep(0.75, 1.0, u))
        x = lerp(13.6, 22.2, eased)
        z = lerp(0.0, -0.05, u)
        yaw = lerp(0.0, 0.24, smoothstep(0.8, 1.0, u)) if u > 0.8 else 0.0
        boost = smoothstep(17.5, 18.2, t) * (1.0 - smoothstep(20.2, 21.2, t))
        pitch = 0.07 * boost
        bounce_y = abs(math.sin(t * 15.0)) * 0.015 * (1.0 - smoothstep(20.5, 21.3, t))
        wheel_angle = 26.0 + x * 9.8
        led_intensity = 3.2 + 1.1 * math.sin(t * 20.0)
        start_btn_glow = 2.4
    else:
        x = 22.2
        z = -0.05
        yaw = 0.24
        bounce_y = math.sin(t * 5.0) * 0.005
        wheel_angle = 26.0 + 22.2 * 9.8
        led_intensity = 2.6 + 1.0 * math.sin(t * 10.0)
        start_btn_glow = 2.2

    return dict(
        x=x, z=z, yaw=yaw, steer=steer, roll=roll, pitch=pitch,
        squash_y=squash_y, stretch_x=stretch_x, bounce_y=bounce_y,
        wheel_angle=wheel_angle, led_intensity=led_intensity, start_btn_glow=start_btn_glow,
    )


def eval_boy_state(t: float, car: dict) -> dict:
    mood = "smug"
    head_yaw = 0.22
    head_pitch = -0.05
    head_roll = 0.0
    torso_pitch = 0.0
    torso_roll = 0.0

    if t < 1.35:
        mood = "smug"
        tap = math.sin(clamp((t - 0.30) / 0.55, 0.0, 1.0) * math.pi)
        head_pitch = -0.04 - 0.14 * tap
        torso_pitch = -0.08 * tap
        head_yaw = 0.26
    elif t < 3.25:
        look_back = smoothstep(1.35, 1.72, t) * (1.0 - smoothstep(3.05, 3.25, t))
        mood = "shocked" if t > 1.55 else "smug"
        head_yaw = lerp(0.26, 1.22, look_back)
        head_pitch = -0.02 + 0.08 * look_back
        torso_pitch = 0.06 * look_back
    elif t < 17.0:
        mood = "gleeful"
        head_yaw = 0.14 - car["steer"] * 0.45
        head_pitch = -0.06 + math.sin(t * 10.0) * 0.03
        torso_pitch = -0.06 - car["pitch"] * 0.4
        torso_roll = -car["roll"] * 0.5
    elif t < 18.6:
        glance = smoothstep(17.1, 17.5, t) * (1.0 - smoothstep(18.2, 18.6, t))
        mood = "gleeful"
        head_yaw = lerp(0.14, 1.08, glance)
        head_pitch = -0.04
    elif t < 21.3:
        mood = "gleeful"
        head_yaw = 0.20
        head_pitch = -0.08
        torso_pitch = -0.08
    else:
        mood = "gleeful"
        head_yaw = 0.46
        head_pitch = -0.03 + math.sin(t * 4.0) * 0.03

    return dict(
        mood=mood, head_yaw=head_yaw, head_pitch=head_pitch, head_roll=head_roll,
        torso_pitch=torso_pitch, torso_roll=torso_roll, bounce_y=car["bounce_y"] * 0.5,
    )


def eval_mom_pose(t: float) -> dict:
    x, z, yaw = -2.8, 0.48, -0.18
    mode, phase, mood = "sprint", t * 8.0, "angry"
    anger = 0.6
    bag_toss = 0.0
    slip_p = 0.0

    if t < 1.35:
        u = smoothstep(0.25, 1.35, t)
        x = lerp(-3.0, -1.58, u)
        z = 0.48
        yaw = -0.22
        mode = "sprint"
        phase = t * 7.5
        anger = smoothstep(0.5, 1.3, t)
    elif t < 3.92:
        x, z, yaw, mode, anger = -1.58, 0.48, -0.26, "handsOnHips", 1.0
    elif t < 4.65:
        x, z, yaw, mode = -1.58, 0.48, -0.18, "shockJump"
        phase = (t - 3.92) / 0.73
        anger = 1.0
    elif t < 14.85:
        u = (t - 4.65) / 10.2
        x = lerp(-1.55, 9.65, u)
        z = lerp(0.48, -0.05, smoothstep(0.0, 0.45, u))
        yaw = 0.0
        mode = "sprint"
        phase = (t - 4.65) * 11.5
        anger = 1.0
    elif t < 16.45:
        u = (t - 14.85) / 1.60
        x = lerp(9.65, 11.05, smoothstep(0.0, 1.0, u))
        z = lerp(-0.05, -0.28, math.sin(u * math.pi))
        yaw = math.sin(u * math.pi) * 0.25
        mode = "slip"
        slip_p = u
        bag_toss = clamp((u - 0.10) / 0.78, 0.0, 1.0)
        anger = 1.0
    elif t < 19.35:
        u = (t - 16.45) / 2.90
        decel = 1.0 - ((1.0 - u) ** 1.45)
        x = lerp(11.05, 16.5, decel)
        z = lerp(-0.10, 0.22, u)
        yaw = -0.05
        mode = "sprint"
        phase = 120.0 + (t - 16.45) * lerp(10.5, 6.2, u)
        anger = lerp(1.0, 0.65, u)
    else:
        x, z, yaw, mode, mood, anger = 16.5, 0.22, -0.08, "exhausted", "exhausted", 0.35

    return dict(x=x, z=z, yaw=yaw, mode=mode, phase=phase, mood=mood, anger=anger, bag_toss=bag_toss, slip_p=slip_p)


def eval_camera(t: float, car: dict, mom: dict):
    """Return (pos_blender, target_blender, vfov_deg, fstop, shot_idx)."""
    if t < 3.2:
        u = smoothstep(0.0, 3.0, t)
        pt = Vector((lerp(1.22, 1.32, u), lerp(1.18, 1.38, u), lerp(-1.75, -2.75, u)))
        tt = Vector((lerp(-0.10, -0.52, u), lerp(0.56, 0.86, u), lerp(0.06, 0.24, u)))
        fov, fstop, shot = 44.0, 5.0, 0
    elif t < 5.25:
        u = clamp((t - 3.2) / 2.05, 0.0, 1.0)
        shake = (math.sin(t * 78.0) * 0.032 * (1.0 - (t - 3.82) / 0.53)) if (3.82 < t < 4.35) else 0.0
        pt = Vector((car["x"] + lerp(1.38, 1.85, u), lerp(0.76, 0.96, u) + shake, lerp(-2.15, -2.55, u)))
        tt = Vector((car["x"] - lerp(0.32, 0.42, u), lerp(0.74, 0.86, u) + shake * 0.5, lerp(0.12, 0.20, u)))
        fov, fstop, shot = 44.0, 5.6, 1
    elif t < 6.9:
        mid_x = lerp(car["x"], mom["x"], 0.58)
        pt = Vector((mid_x + 0.65, 1.15, -3.55))
        tt = Vector((mid_x, 0.88, 0.15))
        fov, fstop, shot = 44.0, 6.3, 2
    elif t < 12.5:
        mid_x = (car["x"] + mom["x"]) * 0.5
        bob = math.sin(t * 9.5) * 0.012
        pt = Vector((mid_x + 0.35, 1.14 + bob, -4.05))
        tt = Vector((mid_x, 0.88, 0.12))
        fov, fstop, shot = 44.0, 6.3, 3
    elif t < 15.05:
        u = clamp((t - 12.5) / 2.55, 0.0, 1.0)
        pt = Vector((lerp(13.1, 13.7, u), lerp(0.76, 0.84, u), lerp(-2.65, -2.95, u)))
        tt = Vector((lerp(10.0, 10.7, u), 0.54, lerp(-0.25, -0.45, u)))
        fov, fstop, shot = 42.0, 5.0, 4
    elif t < 17.5:
        u = clamp((t - 15.05) / 2.45, 0.0, 1.0)
        pt = Vector((mom["x"] + 1.85, lerp(1.18, 1.28, u), -2.95))
        tt = Vector((mom["x"] + 0.08, 1.18, mom["z"]))
        fov, fstop, shot = 45.0, 5.6, 5
    elif t < 19.35:
        fly_shake = math.exp(-(((t - 18.88) / 0.22) ** 2)) * 0.045 * math.sin(t * 85.0)
        pt = Vector((19.9, 0.48 + fly_shake, -1.48))
        tt = Vector((lerp(car["x"], min(car["x"], 20.6), 0.7), 0.56, car["z"]))
        fov, fstop, shot = 44.0, 4.5, 6
    elif t < 21.5:
        u = smoothstep(19.35, 21.5, t)
        pt = Vector((mom["x"] + lerp(1.45, 1.25, u), lerp(1.06, 1.00, u), lerp(-1.85, -1.68, u)))
        tt = Vector((mom["x"] - 0.52, 0.90, mom["z"]))
        fov, fstop, shot = 40.0, 4.0, 7
    else:
        u = smoothstep(21.5, 24.0, t)
        pt = Vector((car["x"] + lerp(1.75, 1.62, u), lerp(0.96, 0.90, u), lerp(-2.05, -1.92, u)))
        tt = Vector((car["x"] + 0.58, 0.56, car["z"] + 0.12))
        fov, fstop, shot = 42.0, 3.8, 8

    pb = Vector((pt.x, -pt.z, pt.y))
    tb = Vector((tt.x, -tt.z, tt.y))
    return pb, tb, fov, fstop, shot


def _setup_lighting_and_camera(scene, mats: dict):
    col_l = make_collection("Lighting")
    col_c = make_collection("Cameras")

    # Warm bright shopping mall ambient World
    world = bpy.data.worlds.get("Mall_World") or bpy.data.worlds.new("Mall_World")
    scene.world = world
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    wnt = world.node_tree
    bg = next((n for n in wnt.nodes if n.type == "BACKGROUND"), None)
    if bg:
        bg.inputs["Color"].default_value = hex_lin(0xEAE2D5)
        bg.inputs["Strength"].default_value = 0.58

    # 6 overhead mall ceiling softbox area lights (raised higher & softer so no harsh white box hotspot sits on tiles!)
    for idx, lx in enumerate((-2.0, 4.0, 10.0, 16.0, 22.0, 26.5)):
        ld = bpy.data.lights.new(f"Mall_CeilingSoftbox_{idx}", type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = 4.6
        ld.size_y = 2.6
        ld.energy = 145.0
        ld.color = hex_lin(0xFFF9EE)[:3]
        ld.use_shadow = False
        if hasattr(ld, "specular_factor"):
            ld.specular_factor = 0.12
        lo = bpy.data.objects.new(f"Mall_CeilingSoftbox_{idx}", ld)
        lo.location = (lx, -1.8, 4.55)
        lo.rotation_euler = (0.0, 0.0, 0.0)
        lo.visible_glossy = False
        link_obj(lo, col_l)

    # 2 warm golden boutique interior area lights (COACH bays at x=7.6, 19.2)
    for idx, bx in enumerate((7.6, 19.2)):
        ld = bpy.data.lights.new(f"Mall_BoutiqueGlow_{idx}", type="AREA")
        ld.shape = "RECTANGLE"
        ld.size = 3.6
        ld.size_y = 0.6
        ld.energy = 110.0
        ld.color = hex_lin(0xFFE6BE)[:3]
        ld.use_shadow = False
        lo = bpy.data.objects.new(f"Mall_BoutiqueGlow_{idx}", ld)
        lo.location = (bx, -4.75, 2.75)
        lo.rotation_euler = (math.radians(28), 0.0, 0.0)
        link_obj(lo, col_l)

    # Tracking Hero Key Area Light (casts clean soft grounded shadows!)
    key_data = bpy.data.lights.new("Hero_KeyLight", type="AREA")
    key_data.shape = "RECTANGLE"
    key_data.size = 2.2
    key_data.size_y = 2.2
    key_data.energy = 680.0
    key_data.color = hex_lin(0xFFF6E6)[:3]
    key_data.use_shadow = True
    if hasattr(key_data, "specular_factor"):
        key_data.specular_factor = 0.32
    key_obj = bpy.data.objects.new("Hero_KeyLight", key_data)
    key_obj.location = (2.4, 3.6, 5.4)
    key_obj.visible_glossy = False
    link_obj(key_obj, col_l)

    # Tracking Cool Rim Area Light (carves glossy specular highlights on cat shell, hair & cardigan!)
    rim_data = bpy.data.lights.new("Hero_RimLight", type="AREA")
    rim_data.shape = "RECTANGLE"
    rim_data.size = 3.2
    rim_data.size_y = 1.4
    rim_data.energy = 260.0
    rim_data.color = hex_lin(0xD4E8FF)[:3]
    rim_data.use_shadow = False
    rim_obj = bpy.data.objects.new("Hero_RimLight", rim_data)
    rim_obj.location = (-2.0, -3.4, 3.4)
    rim_obj.visible_glossy = False
    link_obj(rim_obj, col_l)

    # Cinema Camera with vertical FOV matching Three.js PerspectiveCamera!
    cam_data = bpy.data.cameras.new("Chase_Camera")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 80.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = 5.0
    cam_obj = bpy.data.objects.new("Chase_Camera", cam_data)
    link_obj(cam_obj, col_c)
    scene.camera = cam_obj

    return cam_obj, key_obj, rim_obj


def _aim_object(obj, pos: Vector, target: Vector):
    obj.location = pos
    direction = (target - pos).normalized()
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler("XYZ")


def _apply_mom_rig(mom: dict, mp: dict, t: float, frame: int):
    rig = mom["rig"]
    pbs = rig.pose.bones
    mode = mp["mode"]
    phase = mp["phase"]
    anger = mp["anger"]
    slip_p = mp["slip_p"]
    bag_toss = mp["bag_toss"]

    # Mood skull swap
    for mood_k, obj in mom["face_objs"].items():
        hide = (mood_k != mp["mood"])
        obj.hide_render = hide
        obj.hide_viewport = hide
        obj.keyframe_insert("hide_render", frame=frame)
        obj.keyframe_insert("hide_viewport", frame=frame)

    # Default pose values in Three.js angles (rx, ry, rz) & delta heights
    pelvis_dy = 0.0
    pelvis_rot = (0.0, 0.0, 0.0)
    torso_rot = (0.0, 0.0, 0.0)
    head_rot = (0.0, 0.0, 0.0)
    bun_dy = 0.0
    bun_rot = (0.0, 0.0, 0.0)

    l_hip = (0.0, 0.0, 0.0)
    l_knee = (0.0, 0.0, 0.0)
    l_foot = (0.0, 0.0, 0.0)
    r_hip = (0.0, 0.0, 0.0)
    r_knee = (0.0, 0.0, 0.0)
    r_foot = (0.0, 0.0, 0.0)

    l_sh = (0.0, 0.0, 0.0)
    l_el = (0.0, 0.0, 0.0)
    r_sh = (0.0, 0.0, 0.0)
    r_el = (0.0, 0.0, 0.0)
    r_hand = (0.0, 0.0, 0.0)

    if mode == "handsOnHips":
        # Expressive cartoon "hands planted firmly akimbo on hips" with outward elbows & angry foot tap!
        tap = max(0.0, math.sin(t * 11.0)) * 0.30
        pelvis_dy = -0.005
        torso_rot = (0.0, 0.0, -0.14 - 0.03 * math.sin(t * 6.0))
        head_rot = (0.0, 0.0, -0.06 + 0.04 * math.sin(t * 9.0))
        l_hip, l_knee = (0.0, 0.0, 0.05), (0.0, 0.0, -0.05)
        r_hip, r_knee, r_foot = (0.0, 0.0, 0.14), (0.0, 0.0, -0.14), (0.0, 0.0, tap)
        # Positive X rotates downward (-Y_T) arm toward -Z_T (+Y_B = outward left); elbow bends back inward!
        l_sh, l_el = (0.68, 0.0, -0.12), (-1.42, 0.0, 0.25)
        r_sh, r_el = (-0.68, 0.0, -0.12), (1.42, 0.0, 0.25)
        r_hand = (-0.55, 0.0, 0.25)
        bun_dy = abs(math.sin(t * 9.0)) * 0.012
    elif mode == "shockJump":
        jmp = math.sin(clamp(phase, 0.0, 1.0) * math.pi)
        pelvis_dy = jmp * 0.24
        pelvis_rot = (0.0, 0.0, -0.12 * jmp)
        torso_rot = (0.0, 0.0, -0.05 + 0.18 * jmp)
        head_rot = (0.0, 0.0, 0.12 * jmp)
        l_hip, l_knee = (0.0, 0.0, 0.35 * jmp), (0.0, 0.0, -0.75 * jmp)
        r_hip, r_knee = (0.0, 0.0, -0.25 * jmp), (0.0, 0.0, -0.65 * jmp)
        l_sh, l_el = (-1.1 * jmp, 0.0, 1.3 * jmp), (0.0, 0.0, 0.45 * jmp)
        r_sh, r_el = (1.1 * jmp, 0.0, 1.3 * jmp), (0.0, 0.0, 0.45 * jmp)
        r_hand = (0.0, 0.0, -1.1 * jmp)
        bun_dy = jmp * 0.025
    elif mode == "sprint":
        s = math.sin(phase)
        c = math.cos(phase)
        pelvis_dy = -0.025 + abs(s) * 0.075
        pelvis_rot = (0.05 * s, 0.14 * s, 0.0)
        torso_rot = (-0.04 * s, -0.16 * s, -0.34)
        head_rot = (0.0, 0.06 * s, 0.24 + 0.04 * math.sin(phase * 2.0))
        l_hip, l_knee = (0.0, 0.0, s * 0.78), (0.0, 0.0, -max(0.12, -c * 1.05 + 0.42))
        r_hip, r_knee = (0.0, 0.0, -s * 0.78), (0.0, 0.0, -max(0.12, c * 1.05 + 0.42))
        l_sh, l_el = (-0.18, 0.0, 1.05 - s * 0.35), (0.0, 0.0, 0.42 + c * 0.18)
        r_sh, r_el = (0.22, 0.0, -s * 0.92 + 0.15), (0.0, 0.0, 1.08 + c * 0.25)
        r_hand = (0.0, 0.0, s * 0.72 - 0.35)
        bun_dy = abs(c) * 0.022
        bun_rot = (0.0, 0.0, -0.25 * abs(s))
    elif mode == "slip":
        u = math.sin(slip_p * math.pi)
        wob = math.sin(slip_p * math.pi * 5.0)
        pelvis_dy = -0.04 - u * 0.14
        pelvis_rot = (wob * 0.18, 0.0, u * 0.42)
        torso_rot = (-wob * 0.15, 0.0, u * 0.32)
        head_rot = (0.0, 0.0, -0.22 * u)
        l_hip, l_knee = (0.0, 0.0, 1.05 * u), (0.0, 0.0, -0.18 * u)
        r_hip, r_knee = (0.0, 0.0, -0.58 * u), (0.0, 0.0, -0.95 * u)
        l_sh, l_el = (-0.8 * u, 0.0, 1.65 * u + wob * 0.45), (0.0, 0.0, 0.35)
        r_sh, r_el = (0.8 * u, 0.0, 1.55 * u - wob * 0.45), (0.0, 0.0, 0.35)
        bun_dy = u * 0.030
    elif mode == "exhausted":
        pant = math.sin(t * 7.5)
        pelvis_dy = -0.08 + pant * 0.012
        torso_rot = (0.0, 0.0, -0.82 + pant * 0.05)
        head_rot = (0.0, 0.0, 0.62 - pant * 0.04)
        l_hip, l_knee = (0.0, 0.0, 0.38), (0.0, 0.0, -0.52)
        r_hip, r_knee = (0.0, 0.0, 0.22), (0.0, 0.0, -0.34)
        l_sh, l_el = (-0.10, 0.0, 0.65), (0.0, 0.0, 0.25)
        r_sh, r_el = (0.10, 0.0, 0.62), (0.0, 0.0, 0.28)
        r_hand = (0.0, 0.0, 0.65)
        bun_dy = pant * 0.008

    # Apply to pose bones & insert keyframes
    bone_rots = {
        "pelvis": pelvis_rot,
        "torso": torso_rot,
        "head": head_rot,
        "bun": bun_rot,
        "hip.L": l_hip, "knee.L": l_knee, "foot.L": l_foot,
        "hip.R": r_hip, "knee.R": r_knee, "foot.R": r_foot,
        "shoulder.L": l_sh, "elbow.L": l_el,
        "shoulder.R": r_sh, "elbow.R": r_el, "hand.R": r_hand,
    }
    for bname, rot_t in bone_rots.items():
        pb = pbs[bname]
        pb.rotation_euler = t_rot_to_bone(pb, *rot_t)
        pb.keyframe_insert("rotation_euler", frame=frame)

    pbs["pelvis"].location = t_delta_to_bone(pbs["pelvis"], 0.0, pelvis_dy, 0.0)
    pbs["pelvis"].keyframe_insert("location", frame=frame)
    pbs["bun"].location = t_delta_to_bone(pbs["bun"], 0.0, bun_dy, 0.0)
    pbs["bun"].keyframe_insert("location", frame=frame)

    # Handbag detach into high parabolic flying arc during wet-floor slip!
    in_flight = (mode == "slip" and 0.02 < bag_toss < 0.98)
    for child in [mom["handbag"]] + list(mom["handbag"].children):
        child.hide_render = in_flight
        child.hide_viewport = in_flight
        child.keyframe_insert("hide_render", frame=frame)
        child.keyframe_insert("hide_viewport", frame=frame)

    fb = mom["flying_bag"]
    for child in [fb] + list(fb.children):
        child.hide_render = not in_flight
        child.hide_viewport = not in_flight
        child.keyframe_insert("hide_render", frame=frame)
        child.keyframe_insert("hide_viewport", frame=frame)
    if in_flight:
        arc = math.sin(bag_toss * math.pi)
        # Keep the spinning caramel handbag cleanly inside 16:9 headroom in Shot 4B!
        fb.location = (0.20 + 0.32 * arc, 0.22 + 0.10 * arc, 1.12 + 0.66 * arc)
        fb.rotation_euler = t_rot_to_b(bag_toss * math.pi * 1.5, bag_toss * math.pi * 1.2, bag_toss * math.pi * 3.2)
    else:
        fb.location = (0.0, 0.0, -5.0)
        fb.rotation_euler = (0.0, 0.0, 0.0)
    fb.keyframe_insert("location", frame=frame)
    fb.keyframe_insert("rotation_euler", frame=frame)

    # Pulsing anger vein (💢)
    av = mom["anger_vein"]
    show_av = anger > 0.05
    av.hide_render = not show_av
    av.hide_viewport = not show_av
    av.keyframe_insert("hide_render", frame=frame)
    av.keyframe_insert("hide_viewport", frame=frame)
    if show_av:
        pulse = (0.88 + 0.28 * abs(math.sin(t * 11.0))) * anger
        av.scale = (pulse, pulse, pulse)
        av.keyframe_insert("scale", frame=frame)

    # 6 deterministic cartoon steam puffs above Mom's head
    puffs = mom["steam_puffs"]
    for i, sp in enumerate(puffs):
        if anger <= 0.05:
            sp.hide_render = True
            sp.hide_viewport = True
            sp.keyframe_insert("hide_render", frame=frame)
            sp.keyframe_insert("hide_viewport", frame=frame)
            continue
        life = ((t * 1.45 + i / len(puffs)) % 1.0 + 1.0) % 1.0
        side_y = 1.0 if (i % 2 == 0) else -1.0
        sc = max(0.001, (0.35 + life * 0.95) * math.sin(life * math.pi) * anger)
        sp.hide_render = False
        sp.hide_viewport = False
        sp.location = (
            -0.02 - life * 0.16 + math.sin(i * 2.1 + life * 4.0) * 0.03,
            side_y * (0.04 + life * 0.14),
            life * 0.34,
        )
        sp.scale = (sc, sc, sc)
        sp.keyframe_insert("hide_render", frame=frame)
        sp.keyframe_insert("hide_viewport", frame=frame)
        sp.keyframe_insert("location", frame=frame)
        sp.keyframe_insert("scale", frame=frame)


def animate_chase(scene, car: dict, rider: dict, mom: dict, mall: dict, mats: dict):
    scene.frame_start = 1
    scene.frame_end = 720
    scene.render.fps = 30
    scene.render.fps_base = 1.0

    cam_obj, key_obj, rim_obj = _setup_lighting_and_camera(scene, mats)

    # Material emission sockets for live LED turbo pulsing
    sp_bsdf = next(n for n in mats["speaker_led"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    btn_bsdf = next(n for n in mats["start_btn_led"].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    sp_em_sock = sp_bsdf.inputs["Emission Strength"]
    btn_em_sock = btn_bsdf.inputs["Emission Strength"]

    smoke_bursts = [
        (3.45, 4.55, 7, 0.85, 1.18),
        (13.05, 14.85, 8, 0.78, 1.28),
        (17.85, 19.05, 5, 0.65, 1.08),
    ]

    cut_frames = set()
    prev_shot = None

    print("Keyframing 720 frames (24.0s @ 30fps)...")
    for frame in range(1, 721):
        t = (frame - 1) / 30.0

        # 1. Blue Cat Car
        cp = eval_car_pose(t)
        car["root"].location = (cp["x"], -cp["z"], 0.0)
        car["root"].rotation_euler = (0.0, 0.0, cp["yaw"])
        car["root"].keyframe_insert("location", frame=frame)
        car["root"].keyframe_insert("rotation_euler", frame=frame)

        susp = car["suspension"]
        susp.location = (0.0, 0.0, cp["bounce_y"])
        sz = cp["squash_y"]
        sx = cp["stretch_x"]
        sy = 1.0 / math.sqrt(max(0.5, sz * sx))
        susp.scale = (sx, sy, sz)
        susp.rotation_euler = t_rot_to_b(cp["roll"], 0.0, cp["pitch"])
        susp.keyframe_insert("location", frame=frame)
        susp.keyframe_insert("scale", frame=frame)
        susp.keyframe_insert("rotation_euler", frame=frame)

        car["steering_pivot"].rotation_euler = (0.0, -0.48, cp["steer"])
        car["steering_pivot"].keyframe_insert("rotation_euler", frame=frame)

        for cap_pivot, side_y in car["wheel_caps"]:
            cap_pivot.rotation_euler = (0.0, cp["wheel_angle"], 0.0)
            cap_pivot.keyframe_insert("rotation_euler", frame=frame)

        sp_em_sock.default_value = cp["led_intensity"]
        sp_em_sock.keyframe_insert("default_value", frame=frame)
        btn_em_sock.default_value = cp["start_btn_glow"]
        btn_em_sock.keyframe_insert("default_value", frame=frame)
        for ld in car["led_lights"]:
            ld.energy = 5.0 + cp["led_intensity"] * 4.5
            ld.keyframe_insert("energy", frame=frame)

        # 2. Boy Rider
        bs = eval_boy_state(t, cp)
        for mood_k, obj in rider["face_objs"].items():
            hide = (mood_k != bs["mood"])
            obj.hide_render = hide
            obj.hide_viewport = hide
            obj.keyframe_insert("hide_render", frame=frame)
            obj.keyframe_insert("hide_viewport", frame=frame)

        rider["upper_body"].location.z = rider["pelvis_base_z"] + bs["bounce_y"]
        rider["upper_body"].rotation_euler = t_rot_to_b(bs["torso_roll"], 0.0, bs["torso_pitch"])
        rider["upper_body"].keyframe_insert("location", index=2, frame=frame)
        rider["upper_body"].keyframe_insert("rotation_euler", frame=frame)

        rider["head_pivot"].rotation_euler = t_rot_to_b(bs["head_roll"], bs["head_yaw"], bs["head_pitch"])
        rider["head_pivot"].keyframe_insert("rotation_euler", frame=frame)

        # 3. Angry Mom (Root + Armature Rig)
        mp = eval_mom_pose(t)
        mom["root"].location = (mp["x"], -mp["z"], 0.0)
        mom["root"].rotation_euler = (0.0, 0.0, mp["yaw"])
        mom["root"].keyframe_insert("location", frame=frame)
        mom["root"].keyframe_insert("rotation_euler", frame=frame)
        _apply_mom_rig(mom, mp, t, frame)

        # 4. Obstacle cone & sign wobble on boy's close drift at t = 14.0s
        w_age = t - 14.0
        wob = (math.sin(w_age * 18.0) * 0.28 * math.exp(-w_age * 2.0)) if (0.0 < w_age < 2.2) else 0.0
        mall["cone_pivot"].rotation_euler = t_rot_to_b(wob * 0.65, 0.0, wob)
        mall["cone_pivot"].keyframe_insert("rotation_euler", frame=frame)
        mall["sign_pivot"].rotation_euler = (0.0, -wob * 0.35, -0.42)
        mall["sign_pivot"].keyframe_insert("rotation_euler", frame=frame)

        # 5. Deterministic 3D smoke puffs
        p_idx = 0
        pool = mall["smoke_pool"]
        for start_t, end_t, count, life, scale_mul in smoke_bursts:
            for k in range(count):
                if p_idx >= len(pool):
                    break
                spawn_t = start_t + (k / count) * (end_t - start_t)
                age = t - spawn_t
                mesh_obj = pool[p_idx]
                p_idx += 1
                if age < 0.0 or age > life:
                    mesh_obj.hide_render = True
                    mesh_obj.hide_viewport = True
                    mesh_obj.keyframe_insert("hide_render", frame=frame)
                    mesh_obj.keyframe_insert("hide_viewport", frame=frame)
                    continue
                u = age / life
                op = eval_car_pose(spawn_t)
                dir_x = math.cos(op["yaw"])
                dir_y = math.sin(op["yaw"])  # In Blender, yaw around +Z gives heading (cos yaw, sin yaw)
                s1 = math.sin(k * 12.9898 + 4.1414)
                s2 = math.cos(k * 78.233 + 1.732)
                px_b = op["x"] - dir_x * (0.48 + u * 0.85) + s1 * 0.22 * u
                py_b = (-op["z"]) - dir_y * (0.48 + u * 0.85) - s2 * 0.26 * u
                pz_b = 0.11 + u * 0.38 + abs(s2) * 0.08
                sc = max(0.01, (0.45 + u * 1.35) * math.sin(u * math.pi) * scale_mul)
                mesh_obj.hide_render = False
                mesh_obj.hide_viewport = False
                mesh_obj.location = (px_b, py_b, pz_b)
                mesh_obj.scale = (sc, sc, sc)
                mesh_obj.keyframe_insert("hide_render", frame=frame)
                mesh_obj.keyframe_insert("hide_viewport", frame=frame)
                mesh_obj.keyframe_insert("location", frame=frame)
                mesh_obj.keyframe_insert("scale", frame=frame)
        while p_idx < len(pool):
            pool[p_idx].hide_render = True
            pool[p_idx].hide_viewport = True
            pool[p_idx].keyframe_insert("hide_render", frame=frame)
            pool[p_idx].keyframe_insert("hide_viewport", frame=frame)
            p_idx += 1

        # 6. Tracking Hero Key & Rim Lights
        focus_x = (cp["x"] + mp["x"]) * 0.5
        _aim_object(key_obj, Vector((focus_x + 2.4, 3.6, 5.4)), Vector((focus_x, 0.0, 0.5)))
        key_obj.keyframe_insert("location", frame=frame)
        key_obj.keyframe_insert("rotation_euler", frame=frame)

        _aim_object(rim_obj, Vector((focus_x - 2.2, -3.3, 3.4)), Vector((focus_x, 0.0, 0.7)))
        rim_obj.keyframe_insert("location", frame=frame)
        rim_obj.keyframe_insert("rotation_euler", frame=frame)

        # 7. Cinema Camera + Focus Distance + Exact Cut Detection
        c_pos, c_tgt, vfov, fstop, shot = eval_camera(t, cp, mp)
        if prev_shot is not None and shot != prev_shot:
            cut_frames.add(frame - 1)  # Previous frame holds CONSTANT so motion_blur_position='START' never smears cuts!
        prev_shot = shot

        _aim_object(cam_obj, c_pos, c_tgt)
        cam_obj.keyframe_insert("location", frame=frame)
        cam_obj.keyframe_insert("rotation_euler", frame=frame)

        # Exact vertical FOV -> focal length for sensor_height = 24mm
        lens = 24.0 / (2.0 * math.tan(math.radians(vfov) * 0.5))
        cam_obj.data.lens = lens
        cam_obj.data.keyframe_insert("lens", frame=frame)

        # Dynamic DOF focus distance on primary subject per shot
        if shot in (5, 7):
            subj = Vector((mp["x"], -mp["z"], 0.95))
        elif shot in (2, 3):
            subj = Vector(((cp["x"] + mp["x"]) * 0.5, 0.0, 0.80))
        else:
            subj = Vector((cp["x"], -cp["z"], 0.65))
        cam_obj.data.dof.focus_distance = max(0.4, (subj - c_pos).length)
        cam_obj.data.dof.aperture_fstop = fstop
        cam_obj.data.dof.keyframe_insert("focus_distance", frame=frame)
        cam_obj.data.dof.keyframe_insert("aperture_fstop", frame=frame)

    # Set CONSTANT interpolation at editorial camera cut boundaries (zero smear with motion_blur_position='START'!)
    for fc in get_fcurves(cam_obj) + get_fcurves(cam_obj.data):
        for kp in fc.keyframe_points:
            f_int = int(round(kp.co.x))
            kp.interpolation = "CONSTANT" if f_int in cut_frames else "LINEAR"

    # Set CONSTANT interpolation on all visibility swaps
    vis_objs = (
        list(rider["face_objs"].values())
        + list(mom["face_objs"].values())
        + [mom["handbag"], mom["flying_bag"], mom["anger_vein"]]
        + list(mom["handbag"].children)
        + list(mom["flying_bag"].children)
        + mom["steam_puffs"]
        + mall["smoke_pool"]
    )
    for obj in vis_objs:
        for fc in get_fcurves(obj):
            if "hide_" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"

    print(f"Animation keyframed! Editorial cut hold frames: {sorted(cut_frames)}")
    return cam_obj
