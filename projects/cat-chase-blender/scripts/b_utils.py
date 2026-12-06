"""Version-proof Blender 5.3 geometry, curve, UV, and color helpers.

Coordinate convention matching cat-chase-video (Three.js -> Blender 5.3):
  Pure right-handed +90 deg X rotation:
    (x_B, y_B, z_B) = (x_T, -z_T, y_T)
  - +X_B = forward down mall corridor (right-to-left on screen)
  - +Z_B = up (height from floor z = 0)
  - +Y_B = toward camera / character's left side; back wall sits at y_B = -5.2
"""

import math
import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def t2b(x: float, y: float, z: float) -> Vector:
    """Convert Three.js (x, y_up, z) to Blender (x, -z, y_up)."""
    return Vector((x, -z, y))


def srgb_ch_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(hex_val: int, alpha: float = 1.0) -> tuple:
    r = ((hex_val >> 16) & 0xFF) / 255.0
    g = ((hex_val >> 8) & 0xFF) / 255.0
    b = (hex_val & 0xFF) / 255.0
    return (srgb_ch_to_linear(r), srgb_ch_to_linear(g), srgb_ch_to_linear(b), alpha)


def make_collection(name: str, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    if col is None:
        bpy.context.scene.collection.objects.link(obj)
    else:
        col.objects.link(obj)
    return obj


def set_smooth(obj):
    if obj.type == "MESH" and obj.data and len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def assign_mat(obj, mat):
    if mat is None:
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def add_subsurf(obj, levels: int = 1, render_levels: int = 2):
    m = obj.modifiers.new("Subsurf", "SUBSURF")
    m.levels = levels
    m.render_levels = render_levels
    return m


def add_bevel(obj, width: float = 0.008, segments: int = 3):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(30)
    return m


def make_empty(name: str, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, col=None):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_size = 0.15
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def make_box(name: str, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0),
             mat=None, parent=None, col=None, bevel: float = 0.0, bevel_segs: int = 3):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for loop in f.loops:
            co = loop.vert.co
            if abs(n.z) > 0.5:
                u = (co.x / max(sx, 1e-5)) + 0.5
                v = (co.y / max(sy, 1e-5)) + 0.5
            elif abs(n.y) > 0.5:
                # For +Y facing wall/front, +X is viewer left => u = 0.5 - x/sx
                u = (0.5 - co.x / max(sx, 1e-5)) if n.y > 0 else (co.x / max(sx, 1e-5) + 0.5)
                v = (co.z / max(sz, 1e-5)) + 0.5
            else:
                u = (co.y / max(sy, 1e-5)) + 0.5
                v = (co.z / max(sz, 1e-5)) + 0.5
            loop[uv_layer].uv = (u, v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    if bevel > 0:
        add_bevel(obj, width=bevel, segments=bevel_segs)
        set_smooth(obj)
    return obj


def make_sphere(name: str, r: float = 1.0, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0),
                segs: int = 36, rings: int = 24, theta_max: float = math.pi,
                deform_fn=None, uv_front_x: bool = False, mat=None, parent=None, col=None):
    """Smooth UV sphere with optional cap (theta_max), vertex deformation, and explicit +X centered spherical UVs."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    grid = []
    for ir in range(rings + 1):
        theta = (ir / rings) * theta_max  # 0 at +Z pole, pi at -Z pole
        st = math.sin(theta)
        ct = math.cos(theta)
        row = []
        for iseg in range(segs + 1):
            # phi goes from -pi to +pi so seam sits at -X (back of head) and phi=0 is +X (nose)!
            phi = -math.pi + (iseg / segs) * math.tau
            ux = st * math.cos(phi)
            uy = st * math.sin(phi)
            uz = ct
            if deform_fn is not None:
                x, y, z = deform_fn(ux, uy, uz)
            else:
                x, y, z = ux * r * scale[0], uy * r * scale[1], uz * r * scale[2]
            v = bm.verts.new((x, y, z))
            row.append((v, iseg / segs, 1.0 - theta / math.pi))
        grid.append(row)

    bm.verts.ensure_lookup_table()
    for ir in range(rings):
        for iseg in range(segs):
            v00, u00, w00 = grid[ir][iseg]
            v10, u10, w10 = grid[ir + 1][iseg]
            v11, u11, w11 = grid[ir + 1][iseg + 1]
            v01, u01, w01 = grid[ir][iseg + 1]
            try:
                f = bm.faces.new((v00, v10, v11, v01))
                uvs = [(u00, w00), (u10, w10), (u11, w11), (u01, w01)]
                for loop, uv in zip(f.loops, uvs):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    set_smooth(obj)
    return obj


def make_cylinder(name: str, r_bottom: float, r_top: float, h: float, segs: int = 28,
                  loc=(0, 0, 0), rot=(0, 0, 0), cap: bool = True,
                  deform_fn=None, uv_front_x: bool = False, mat=None, parent=None, col=None,
                  rings: int = 1):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    grid = []
    for ir in range(rings + 1):
        t = ir / rings  # 0 bottom .. 1 top
        z_raw = -0.5 * h + t * h
        rad = r_bottom * (1 - t) + r_top * t
        row = []
        for iseg in range(segs + 1):
            phi = -math.pi + (iseg / segs) * math.tau
            x, y, z = math.cos(phi) * rad, math.sin(phi) * rad, z_raw
            if deform_fn is not None:
                x, y, z = deform_fn(x, y, z, t)
            v = bm.verts.new((x, y, z))
            row.append((v, iseg / segs, t))
        grid.append(row)

    for ir in range(rings):
        for iseg in range(segs):
            v00, u00, w00 = grid[ir][iseg]
            v01, u01, w01 = grid[ir][iseg + 1]
            v11, u11, w11 = grid[ir + 1][iseg + 1]
            v10, u10, w10 = grid[ir + 1][iseg]
            try:
                f = bm.faces.new((v00, v01, v11, v10))
                for loop, uv in zip(f.loops, [(u00, w00), (u01, w01), (u11, w11), (u10, w10)]):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass

    if cap and r_bottom > 1e-5:
        b_verts = [grid[0][i][0] for i in range(segs)]
        try:
            bm.faces.new(list(reversed(b_verts)))
        except ValueError:
            pass
    if cap and r_top > 1e-5:
        t_verts = [grid[rings][i][0] for i in range(segs)]
        try:
            bm.faces.new(t_verts)
        except ValueError:
            pass

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    set_smooth(obj)
    return obj


def make_capsule(name: str, r: float, straight_len: float, segs: int = 24, hemi_rings: int = 8,
                 loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, col=None):
    """Smooth Z-aligned capsule centered at origin (total height = straight_len + 2*r)."""
    half = straight_len * 0.5
    profile = []
    # Bottom hemisphere: -pi/2 .. 0
    for i in range(hemi_rings + 1):
        a = -math.pi * 0.5 + (i / hemi_rings) * (math.pi * 0.5)
        profile.append((max(1e-4, math.cos(a) * r), -half + math.sin(a) * r))
    # Top hemisphere: 0 .. +pi/2
    for i in range(hemi_rings + 1):
        a = (i / hemi_rings) * (math.pi * 0.5)
        profile.append((max(1e-4, math.cos(a) * r), half + math.sin(a) * r))
    return make_lathe(name, profile, segs=segs, axis="Z", loc=loc, rot=rot, mat=mat, parent=parent, col=col)


def make_torus(name: str, major_r: float, minor_r: float, major_segs: int = 36, minor_segs: int = 14,
               arc: float = math.tau, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1),
               mat=None, parent=None, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    closed = abs(arc - math.tau) < 1e-4
    ring_count = major_segs if closed else major_segs + 1
    rings = []
    for i in range(ring_count):
        u = (i / major_segs) * arc
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(minor_segs):
            v = (j / minor_segs) * math.tau
            cv, sv = math.cos(v), math.sin(v)
            r = major_r + minor_r * cv
            x = r * cu * scale[0]
            y = r * su * scale[1]
            z = minor_r * sv * scale[2]
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)

    n_steps = major_segs if closed else major_segs
    for i in range(n_steps):
        r0 = rings[i]
        r1 = rings[(i + 1) % ring_count]
        for j in range(minor_segs):
            jn = (j + 1) % minor_segs
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    set_smooth(obj)
    return obj


def eval_catmull_rom(ctrl_pts, samples: int, closed: bool = False):
    pts = [Vector(p) for p in ctrl_pts]
    n = len(pts)
    if n < 2:
        return pts
    out = []
    segs = n if closed else n - 1
    for i in range(samples + (0 if closed else 1)):
        u = (i / samples) * segs
        idx = int(u) % segs
        t = u - math.floor(u)
        if not closed and i == samples:
            idx = segs - 1
            t = 1.0
        if closed:
            p0 = pts[(idx - 1) % n]
            p1 = pts[idx % n]
            p2 = pts[(idx + 1) % n]
            p3 = pts[(idx + 2) % n]
        else:
            p0 = pts[max(0, idx - 1)]
            p1 = pts[idx]
            p2 = pts[min(n - 1, idx + 1)]
            p3 = pts[min(n - 1, idx + 2)]
        t2 = t * t
        t3 = t2 * t
        val = 0.5 * (
            (2.0 * p1)
            + (-p0 + p2) * t
            + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
            + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
        )
        out.append(val)
    return out


def make_tube(name: str, ctrl_pts, radius_fn, samples: int = 44, radial_segs: int = 16,
              closed: bool = False, crease_amp: float = 0.0, loc=(0, 0, 0), rot=(0, 0, 0),
              mat=None, parent=None, col=None, cap_ends: bool = True):
    """Smooth tapered tube along Catmull-Rom curve using parallel-transport frames (zero twist)."""
    pts = eval_catmull_rom(ctrl_pts, samples, closed=closed)
    m = len(pts)
    tangents = []
    for i in range(m):
        if closed:
            t_vec = pts[(i + 1) % m] - pts[(i - 1) % m]
        elif i == 0:
            t_vec = pts[1] - pts[0]
        elif i == m - 1:
            t_vec = pts[-1] - pts[-2]
        else:
            t_vec = pts[i + 1] - pts[i - 1]
        if t_vec.length < 1e-7:
            t_vec = Vector((1, 0, 0))
        tangents.append(t_vec.normalized())

    # Initial normal perpendicular to tangent[0]
    ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    normal = tangents[0].cross(ref).normalized()

    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    rings = []
    for i in range(m):
        t_param = i / max(1, m - 1)
        if i > 0:
            rot_axis = tangents[i - 1].cross(tangents[i])
            if rot_axis.length > 1e-6:
                ang = tangents[i - 1].angle(tangents[i])
                normal = (Matrix.Rotation(ang, 3, rot_axis.normalized()) @ normal).normalized()
        binormal = tangents[i].cross(normal).normalized()
        base_r = radius_fn(t_param) if callable(radius_fn) else float(radius_fn)
        ring = []
        for j in range(radial_segs):
            v = (j / radial_segs) * math.tau
            fold = 1.0 + crease_amp * (math.sin(t_param * 22 + v * 2) * 0.55 + math.cos(t_param * 13 - v * 3) * 0.45) if crease_amp > 0 else 1.0
            r = base_r * fold
            offset = (math.cos(v) * normal + math.sin(v) * binormal) * r
            ring.append(bm.verts.new(pts[i] + offset))
        rings.append(ring)

    seg_count = m if closed else m - 1
    for i in range(seg_count):
        r0 = rings[i]
        r1 = rings[(i + 1) % m]
        u0 = i / max(1, seg_count)
        u1 = (i + 1) / max(1, seg_count)
        for j in range(radial_segs):
            jn = (j + 1) % radial_segs
            v0 = j / radial_segs
            v1 = (j + 1) / radial_segs
            try:
                f = bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
                for loop, uv in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
                    loop[uv_layer].uv = uv
            except ValueError:
                pass

    if not closed and cap_ends:
        try:
            bm.faces.new(list(reversed(rings[0])))
        except ValueError:
            pass
        try:
            bm.faces.new(rings[-1])
        except ValueError:
            pass

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    set_smooth(obj)
    return obj


def make_lathe(name: str, profile_rz, segs: int = 36, axis: str = "Z",
               loc=(0, 0, 0), rot=(0, 0, 0), mat=None, parent=None, col=None):
    """Revolve (radius, axial_coord) profile around X, Y, or Z."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    rings = []
    for r, ax in profile_rz:
        ring = []
        for i in range(segs):
            a = (i / segs) * math.tau
            ca, sa = math.cos(a) * r, math.sin(a) * r
            if axis == "Z":
                co = (ca, sa, ax)
            elif axis == "Y":
                co = (ca, ax, sa)
            else:
                co = (ax, ca, sa)
            ring.append(bm.verts.new(co))
        rings.append(ring)

    for k in range(len(rings) - 1):
        r0, r1 = rings[k], rings[k + 1]
        for i in range(segs):
            inext = (i + 1) % segs
            try:
                bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
            except ValueError:
                pass

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    set_smooth(obj)
    return obj


def make_extruded_poly(name: str, pts_2d, depth: float, axis: str = "Z", center_axis: bool = False,
                       bevel: float = 0.0, bevel_segs: int = 4, loc=(0, 0, 0), rot=(0, 0, 0),
                       mat=None, parent=None, col=None):
    """Extrude a clean 2D closed polygon along Z (pts in XY) or Y (pts in XZ) with optional bevel."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    d0 = -0.5 * depth if center_axis else 0.0
    d1 = 0.5 * depth if center_axis else depth

    if axis == "Z":
        v_bot = [bm.verts.new((x, y, d0)) for x, y in pts_2d]
        v_top = [bm.verts.new((x, y, d1)) for x, y in pts_2d]
    elif axis == "Y":
        v_bot = [bm.verts.new((x, d0, z)) for x, z in pts_2d]
        v_top = [bm.verts.new((x, d1, z)) for x, z in pts_2d]
    else:
        v_bot = [bm.verts.new((d0, y, z)) for y, z in pts_2d]
        v_top = [bm.verts.new((d1, y, z)) for y, z in pts_2d]

    n = len(pts_2d)
    for i in range(n):
        inext = (i + 1) % n
        bm.faces.new((v_bot[i], v_bot[inext], v_top[inext], v_top[i]))
    bm.faces.new(list(reversed(v_bot)))
    bm.faces.new(v_top)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel > 0:
        # Bevel only the top & bottom cap rim edges cleanly
        cap_edges = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.dot(e.link_faces[1].normal)) < 0.7]
        if cap_edges:
            bmesh.ops.bevel(
                bm,
                geom=cap_edges,
                offset=bevel,
                offset_type="OFFSET",
                segments=bevel_segs,
                profile=0.5,
                affect="EDGES",
                clamp_overlap=True,
            )

    # Box-project planar UVs for clean bump/roughness maps
    uv_layer = bm.loops.layers.uv.verify()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    dx = max(max_x - min_x, 1e-4)
    dy = max(max_y - min_y, 1e-4)
    for f in bm.faces:
        for loop in f.loops:
            loop[uv_layer].uv = ((loop.vert.co.x - min_x) / dx, (loop.vert.co.y - min_y) / dy)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    set_smooth(obj)
    return obj


def make_uv_plane(name: str, w: float, h: float, loc=(0, 0, 0), rot=(0, 0, 0),
                  uv_repeat=(1.0, 1.0), mat=None, parent=None, col=None):
    """XY plane with explicit UVs (0,0)..(uv_repeat[0], uv_repeat[1]).
    Rotate (pi/2, 0, pi) to face +Y (camera) with left-to-right text reading cleanly!
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    hw, hh = w * 0.5, h * 0.5
    v0 = bm.verts.new((-hw, -hh, 0))
    v1 = bm.verts.new((hw, -hh, 0))
    v2 = bm.verts.new((hw, hh, 0))
    v3 = bm.verts.new((-hw, hh, 0))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.verify()
    ru, rv = uv_repeat
    for loop, uv in zip(f.loops, [(0, 0), (ru, 0), (ru, rv), (0, rv)]):
        loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    return obj


def make_uv_disc(name: str, r: float, segs: int = 36, loc=(0, 0, 0), rot=(0, 0, 0),
                 scale=(1, 1, 1), mat=None, parent=None, col=None):
    """XY disc with centered circular UVs (0..1) for wheel caps, LED grills, badges, and puddles."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    center = bm.verts.new((0, 0, 0))
    ring = []
    for i in range(segs):
        a = (i / segs) * math.tau
        ring.append(bm.verts.new((math.cos(a) * r * scale[0], math.sin(a) * r * scale[1], 0)))
    uv_layer = bm.loops.layers.uv.verify()
    for i in range(segs):
        inext = (i + 1) % segs
        a0 = (i / segs) * math.tau
        a1 = (inext / segs) * math.tau
        f = bm.faces.new((center, ring[i], ring[inext]))
        uvs = [
            (0.5, 0.5),
            (0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)),
            (0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1)),
        ]
        for loop, uv in zip(f.loops, uvs):
            loop[uv_layer].uv = uv
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    assign_mat(obj, mat)
    return obj


def stadium_points_2d(half_straight: float, radius: float, curve_segs: int = 24):
    pts = []
    for i in range(curve_segs + 1):
        a = -math.pi * 0.5 + (i / curve_segs) * math.pi
        pts.append((half_straight + math.cos(a) * radius, math.sin(a) * radius))
    for i in range(curve_segs + 1):
        a = math.pi * 0.5 + (i / curve_segs) * math.pi
        pts.append((-half_straight + math.cos(a) * radius, math.sin(a) * radius))
    return pts


def quad_bezier_2d(p0, p1, p2, steps: int = 12):
    out = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        out.append((
            mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0],
            mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1],
        ))
    return out


def cubic_bezier_2d(p0, p1, p2, p3, steps: int = 16):
    out = []
    for i in range(1, steps + 1):
        t = i / steps
        mt = 1 - t
        out.append((
            mt**3 * p0[0] + 3 * mt**2 * t * p1[0] + 3 * mt * t**2 * p2[0] + t**3 * p3[0],
            mt**3 * p0[1] + 3 * mt**2 * t * p1[1] + 3 * mt * t**2 * p2[1] + t**3 * p3[1],
        ))
    return out
