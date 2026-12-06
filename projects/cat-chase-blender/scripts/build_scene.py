"""Master Blender 5.3 scene builder for «Турбо-побег по ТЦ» (cat-chase-blender).

Builds all assets, rigs, 720-frame animation, EEVEE 5.3 Raytracing + AgX + Bloom
compositor, packs textures, saves blender/cat_chase_blender.blend, and renders
the 9-frame look-dev QA contact sheet (frames 54,108,129,285,414,468,564,615,684).
"""

import os
import sys
import time
import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from build_materials import build_all_materials
from build_cat_car import build_cat_car
from build_rider import build_rider
from build_mom import build_mom
from build_mall import build_mall
from animate_chase import animate_chase

BLEND_DIR = os.path.join(ROOT_DIR, "blender")
RENDER_DIR = os.path.join(ROOT_DIR, "renders")
FRAMES_DIR = os.path.join(RENDER_DIR, "frames")
PREVIEW_DIR = os.path.join(RENDER_DIR, "preview_frames")
os.makedirs(BLEND_DIR, exist_ok=True)
os.makedirs(FRAMES_DIR, exist_ok=True)
os.makedirs(PREVIEW_DIR, exist_ok=True)


def configure_eevee_and_compositor(scene):
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.0

    # Blender 5.3 EEVEE Raytracing + Soft Shadows + Motion Blur
    ee = scene.eevee
    ee.taa_render_samples = 48
    ee.use_raytracing = True
    ee.use_shadows = True
    if hasattr(ee, "shadow_ray_count"):
        ee.shadow_ray_count = 2
    if hasattr(ee, "shadow_step_count"):
        ee.shadow_step_count = 8
    if hasattr(ee, "ray_tracing_options"):
        rto = ee.ray_tracing_options
        rto.resolution_scale = "1"
        rto.use_denoise = True
        rto.denoise_spatial = True
        rto.denoise_temporal = False  # Avoid ghosting across hard editorial camera cuts!
        rto.denoise_bilateral = True
        rto.trace_max_roughness = 0.65

    # Clean motion blur with START position (zero smear on CONSTANT cut frames!)
    scene.render.use_motion_blur = True
    scene.render.motion_blur_position = "START"
    scene.render.motion_blur_shutter = 0.28

    # AgX Color Management for vibrant Pixar look without blown highlights
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.05

    # Output defaults for `blender -b cat_chase_blender.blend -a`
    scene.render.image_settings.media_type = "IMAGE"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    scene.render.filepath = os.path.join(FRAMES_DIR, "frame_")

    # Blender 5.3 Compositor Graph: subtle cinematic Bloom for cyan LED headphones & mall cove lights
    ng = bpy.data.node_groups.new("Chase_Compositor", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    out = ng.nodes.new("NodeGroupOutput")

    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 1.65
    gl.inputs["Smoothness"].default_value = 0.55
    gl.inputs["Strength"].default_value = 0.34
    gl.inputs["Size"].default_value = 0.62

    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs["Image"], out.inputs["Image"])
    scene.compositing_node_group = ng
    scene.render.use_compositing = True


def render_preview_frames(scene):
    # Exact 9 frames matching orig_contact_sheet.png (frames are 1-based -> +1 vs 0-based ffmpeg index)
    preview_frames = [55, 109, 130, 286, 415, 469, 565, 616, 685]
    old_res_pct = scene.render.resolution_percentage
    old_samples = scene.eevee.taa_render_samples
    old_path = scene.render.filepath

    # Render clean 960x540 look-dev frames (fast, crisp 3x3 contact sheet = 2880x1620 -> scaled cleanly)
    scene.render.resolution_percentage = 50
    scene.eevee.taa_render_samples = 32
    t0 = time.perf_counter()
    for idx, f in enumerate(preview_frames):
        scene.frame_set(f)
        out_p = os.path.join(PREVIEW_DIR, f"prev_{idx:02d}_f{f:03d}.png")
        scene.render.filepath = out_p
        bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t0
    print(f"Rendered 9 look-dev preview frames in {dt:.1f}s!")

    # Restore full 1080p settings before final save
    scene.render.resolution_percentage = old_res_pct
    scene.eevee.taa_render_samples = old_samples
    scene.render.filepath = old_path


def main():
    t_start = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "TurboMallEscape"

    mats = build_all_materials()
    mall = build_mall(mats)
    car = build_cat_car(mats)
    rider = build_rider(car["anchors"], car["suspension"], mats)
    mom = build_mom(mats)

    animate_chase(scene, car, rider, mom, mall, mats)
    configure_eevee_and_compositor(scene)

    # Pack all generated textures into the .blend so it is 100% self-contained!
    bpy.ops.file.pack_all()
    scene.frame_set(55)
    blend_path = os.path.join(BLEND_DIR, "cat_chase_blender.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved self-contained project: {blend_path} ({os.path.getsize(blend_path)} bytes)")

    if "--skip-preview" not in sys.argv:
        render_preview_frames(scene)
    print(f"Total build time: {time.perf_counter() - t_start:.1f}s")


if __name__ == "__main__":
    main()
