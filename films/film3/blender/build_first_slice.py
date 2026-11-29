"""Blender-native Film III first-slice scene.

Blender 5.2 LTS / Cycles CPU with OpenImageDenoise. The terrain is a real quad mesh; Geometry Nodes
animate the opening radial wave and the later left-to-right pressure front.
PBR basalt, atmospheric volume, layered area lighting, rough outcrops and a
moving suspended-dust cloud complete this look-development scene.

Example:
  blender -b --factory-startup --python blender/build_first_slice.py -- \
    --out-dir output/blender_frames --width 1280 --height 720 --samples 32
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector

FPS = 24
DURATION = 15.0
FRAME_COUNT = int(FPS * DURATION)
SEED = 73191


def parse_args():
    raw = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="output/blender_frames")
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--fps", type=int, default=FPS)
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--start-frame", type=int, default=1)
    parser.add_argument("--end-frame", type=int, default=FRAME_COUNT)
    parser.add_argument("--save-blend", default=None)
    return parser.parse_args(raw)


def terrain_height(x, y):
    """Art-directed basin profile, with one distant escarpment and worn ribs."""
    warped = x + 7.0 * math.sin(y * 0.018) + 3.4 * math.sin(y * 0.047 + 0.8)
    basin = -1.65 * math.exp(-((warped + 2.0) / 43.0) ** 2)
    spine_a = 3.4 * math.exp(-((warped - 29.0) / 8.8) ** 2)
    spine_b = 2.2 * math.exp(-((warped + 43.0) / 12.5) ** 2)
    escarpment = 0.85 * math.exp(-((warped - (52.0 + 9.0 * math.sin(y * 0.016))) / 6.0) ** 2)
    ridge_curve = 121.0 + 8.0 * math.sin(x * 0.027) + 4.5 * math.sin(x * 0.061 + 0.7)
    far_ridge = 5.2 * math.exp(-((y - ridge_curve) / 8.5) ** 2)
    far_ridge += 2.0 * math.exp(-((y - (ridge_curve + 16.0)) / 7.0) ** 2)
    broad = 0.78 * math.sin(warped * 0.052 + y * 0.019) * math.cos(y * 0.027 - warped * 0.014)
    folds = 0.34 * math.sin(warped * 0.17 + y * 0.091) * math.cos(y * 0.12 - warped * 0.08)
    fine = 0.095 * math.sin(warped * 0.72 + y * 0.44) * math.cos(y * 0.61 + warped * 0.33)
    radius = math.sqrt(x * x + (y - 47.0) ** 2)
    inherited = 0.48 * math.sin(radius * 0.245) * math.exp(-radius / 102.0)
    return basin + spine_a + spine_b + escarpment + far_ridge + broad + folds + fine + inherited + 0.006 * y


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


def add_area(name, location, target, energy, color, size):
    data = bpy.data.lights.new(name=name, type="AREA")
    data.energy = energy
    data.color = color
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    aim(obj, target)
    return obj


def create_rock_material():
    mat = bpy.data.materials.new("Basalt | layered mineral PBR")
    mat.diffuse_color = (0.075, 0.083, 0.091, 1.0)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    output.location = (900, 100)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (640, 100)
    bsdf.inputs["Metallic"].default_value = 0.08
    bsdf.inputs["Roughness"].default_value = 0.82
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = 1.48

    tex = nodes.new("ShaderNodeTexCoord")
    tex.location = (-900, 150)

    macro = nodes.new("ShaderNodeTexNoise")
    macro.location = (-650, 300)
    macro.inputs["Scale"].default_value = 3.8
    macro.inputs["Detail"].default_value = 7.5
    macro.inputs["Roughness"].default_value = 0.72
    macro.inputs["Distortion"].default_value = 0.28
    links.new(tex.outputs["Generated"], macro.inputs["Vector"])

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-360, 330)
    ramp.color_ramp.elements[0].position = 0.22
    ramp.color_ramp.elements[0].color = (0.022, 0.029, 0.036, 1.0)
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = (0.19, 0.185, 0.168, 1.0)
    middle = ramp.color_ramp.elements.new(0.52)
    middle.color = (0.073, 0.082, 0.088, 1.0)
    links.new(macro.outputs["Fac"], ramp.inputs["Fac"])

    fine = nodes.new("ShaderNodeTexNoise")
    fine.location = (-650, -30)
    fine.inputs["Scale"].default_value = 74.0
    fine.inputs["Detail"].default_value = 3.2
    fine.inputs["Roughness"].default_value = 0.78
    links.new(tex.outputs["Generated"], fine.inputs["Vector"])

    micro = nodes.new("ShaderNodeTexNoise")
    micro.location = (-650, -300)
    micro.inputs["Scale"].default_value = 265.0
    micro.inputs["Detail"].default_value = 2.0
    micro.inputs["Roughness"].default_value = 0.82
    links.new(tex.outputs["Generated"], micro.inputs["Vector"])

    bump_a = nodes.new("ShaderNodeBump")
    bump_a.location = (-100, -20)
    bump_a.inputs["Strength"].default_value = 0.28
    bump_a.inputs["Distance"].default_value = 0.11
    links.new(fine.outputs["Fac"], bump_a.inputs["Height"])

    bump_b = nodes.new("ShaderNodeBump")
    bump_b.location = (180, -80)
    bump_b.inputs["Strength"].default_value = 0.17
    bump_b.inputs["Distance"].default_value = 0.028
    links.new(micro.outputs["Fac"], bump_b.inputs["Height"])
    links.new(bump_a.outputs["Normal"], bump_b.inputs["Normal"])

    rough = nodes.new("ShaderNodeMapRange")
    rough.location = (160, 280)
    rough.inputs["From Min"].default_value = 0.0
    rough.inputs["From Max"].default_value = 1.0
    rough.inputs["To Min"].default_value = 0.72
    rough.inputs["To Max"].default_value = 0.96
    links.new(fine.outputs["Fac"], rough.inputs["Value"])

    links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump_b.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    return mat


def create_dust_material():
    mat = bpy.data.materials.new("Suspended mineral dust | warm particulate")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    p = nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (0.24, 0.17, 0.095, 1.0)
    p.inputs["Roughness"].default_value = 0.93
    if "Emission Color" in p.inputs:
        p.inputs["Emission Color"].default_value = (0.13, 0.075, 0.03, 1.0)
        p.inputs["Emission Strength"].default_value = 0.08
    links.new(p.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_terrain(material):
    nx, ny = 281, 281
    xmin, xmax = -105.0, 105.0
    ymin, ymax = -34.0, 176.0
    vertices, faces = [], []
    for j in range(ny):
        y = ymin + (ymax - ymin) * j / (ny - 1)
        for i in range(nx):
            x = xmin + (xmax - xmin) * i / (nx - 1)
            vertices.append((x, y, terrain_height(x, y)))
    for j in range(ny - 1):
        row, next_row = j * nx, (j + 1) * nx
        for i in range(nx - 1):
            a, b = row + i, row + i + 1
            d, c = next_row + i, next_row + i + 1
            faces.append((a, b, c, d))

    mesh = bpy.data.meshes.new("Basin terrain | 281 x 281 quad field")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(material)
    mesh.update()
    terrain = bpy.data.objects.new("01 | One continuous mineral basin", mesh)
    bpy.context.collection.objects.link(terrain)
    for poly in mesh.polygons:
        poly.use_smooth = True
    return terrain


def add_math(nodes, links, operation, a, b=None, location=(0, 0)):
    node = nodes.new("ShaderNodeMath")
    node.operation = operation
    node.location = location
    if hasattr(a, "node"):
        links.new(a, node.inputs[0])
    else:
        node.inputs[0].default_value = float(a)
    if b is not None:
        if hasattr(b, "node"):
            links.new(b, node.inputs[1])
        else:
            node.inputs[1].default_value = float(b)
    return node.outputs[0]


def add_map_range(nodes, links, value, from_min, from_max, to_min, to_max, location):
    node = nodes.new("ShaderNodeMapRange")
    node.location = location
    node.interpolation_type = "SMOOTHSTEP"
    node.clamp = True
    node.inputs["From Min"].default_value = from_min
    node.inputs["From Max"].default_value = from_max
    node.inputs["To Min"].default_value = to_min
    node.inputs["To Max"].default_value = to_max
    links.new(value, node.inputs["Value"])
    return node.outputs["Result"]


def add_wave_geometry(terrain):
    group = bpy.data.node_groups.new("Film III | time-driven terrain propagation", "GeometryNodeTree")
    group.interface.new_socket(name="Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    group.interface.new_socket(name="Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    nodes, links = group.nodes, group.links

    gin, gout = nodes.new("NodeGroupInput"), nodes.new("NodeGroupOutput")
    gin.location, gout.location = (-1100, 0), (2180, 0)
    pos = nodes.new("GeometryNodeInputPosition")
    pos.location = (-1100, 500)
    sep = nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-900, 500)
    links.new(pos.outputs["Position"], sep.inputs["Vector"])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    time_node = nodes.new("GeometryNodeInputSceneTime")
    time_node.location = (-1100, -300)
    t = time_node.outputs["Seconds"]

    # Expanding event: a radial surface wave whose amplitude decays as it
    # expands. The relief is computed directly into the same terrain mesh.
    dx = add_math(nodes, links, "SUBTRACT", x, 0.0, (-700, 800))
    dy = add_math(nodes, links, "SUBTRACT", y, 46.0, (-700, 650))
    dx2 = add_math(nodes, links, "MULTIPLY", dx, dx, (-500, 800))
    dy2 = add_math(nodes, links, "MULTIPLY", dy, dy, (-500, 650))
    rr = add_math(nodes, links, "ADD", dx2, dy2, (-300, 730))
    radius = add_math(nodes, links, "SQRT", rr, None, (-100, 730))
    expanding_radius = add_math(nodes, links, "MULTIPLY", t, 8.2, (-700, -300))
    radial_delta = add_math(nodes, links, "SUBTRACT", radius, expanding_radius, (100, 730))
    radial_phase = add_math(nodes, links, "MULTIPLY", radial_delta, 1.55, (300, 730))
    radial_sine = add_math(nodes, links, "SINE", radial_phase, None, (500, 730))
    radial_abs = add_math(nodes, links, "ABSOLUTE", radial_delta, None, (100, 520))
    radial_decay_exp = add_math(nodes, links, "MULTIPLY", radial_abs, -0.17, (300, 520))
    radial_decay = add_math(nodes, links, "EXPONENT", radial_decay_exp, None, (500, 520))
    radial_profile = add_math(nodes, links, "MULTIPLY", radial_sine, radial_decay, (700, 670))
    radial_amplitude = add_math(nodes, links, "MULTIPLY", radial_profile, 1.1, (880, 670))
    radial_in = add_map_range(nodes, links, t, 0.0, 0.55, 0.0, 1.0, (-700, -520))
    radial_out = add_map_range(nodes, links, t, 5.7, 7.0, 1.0, 0.0, (-700, -700))
    radial_gate = add_math(nodes, links, "MULTIPLY", radial_in, radial_out, (-400, -570))
    radial_final = add_math(nodes, links, "MULTIPLY", radial_amplitude, radial_gate, (1080, 670))

    # A second front moves left-to-right from x=-82 to x=+82. The sinusoidal
    # crest, lee-side trough, dust cloud and lighting event share this path.
    t_after = add_math(nodes, links, "SUBTRACT", t, 7.0, (-700, -900))
    t_positive = add_math(nodes, links, "MAXIMUM", t_after, 0.0, (-500, -900))
    travel = add_math(nodes, links, "MULTIPLY", t_positive, 25.2, (-300, -900))
    front_x = add_math(nodes, links, "SUBTRACT", travel, 82.0, (-100, -900))
    front_delta = add_math(nodes, links, "SUBTRACT", x, front_x, (100, -900))
    front_phase = add_math(nodes, links, "MULTIPLY", front_delta, 1.42, (300, -900))
    front_sine = add_math(nodes, links, "SINE", front_phase, None, (500, -900))
    front_abs = add_math(nodes, links, "ABSOLUTE", front_delta, None, (100, -1080))
    front_exp = add_math(nodes, links, "MULTIPLY", front_abs, -0.145, (300, -1080))
    front_decay = add_math(nodes, links, "EXPONENT", front_exp, None, (500, -1080))
    front_wave = add_math(nodes, links, "MULTIPLY", front_sine, front_decay, (700, -920))
    front_crest_exp = add_math(nodes, links, "MULTIPLY", front_abs, -0.36, (300, -1250))
    front_crest = add_math(nodes, links, "EXPONENT", front_crest_exp, None, (500, -1250))
    front_crest_scaled = add_math(nodes, links, "MULTIPLY", front_crest, 0.48, (700, -1220))
    front_profile = add_math(nodes, links, "ADD", front_wave, front_crest_scaled, (900, -930))
    front_amp = add_math(nodes, links, "MULTIPLY", front_profile, 0.9, (1080, -930))
    front_in = add_map_range(nodes, links, t, 6.7, 7.45, 0.0, 1.0, (-700, -1100))
    front_out = add_map_range(nodes, links, t, 13.2, 13.85, 1.0, 0.0, (-700, -1280))
    front_gate = add_math(nodes, links, "MULTIPLY", front_in, front_out, (-400, -1170))
    front_final = add_math(nodes, links, "MULTIPLY", front_amp, front_gate, (1260, -920))

    total = add_math(nodes, links, "ADD", radial_final, front_final, (1460, 300))
    combine = nodes.new("ShaderNodeCombineXYZ")
    combine.location = (1640, 300)
    links.new(total, combine.inputs["Z"])
    setpos = nodes.new("GeometryNodeSetPosition")
    setpos.location = (1850, 0)
    links.new(gin.outputs["Geometry"], setpos.inputs["Geometry"])
    links.new(combine.outputs["Vector"], setpos.inputs["Offset"])
    links.new(setpos.outputs["Geometry"], gout.inputs["Geometry"])

    modifier = terrain.modifiers.new("Animated pressure field | geometry nodes", "NODES")
    modifier.node_group = group
    return group


def create_rock_outcrops(material):
    rng = random.Random(SEED)
    for index, side in enumerate((-1, 1)):
        for j in range(17):
            x = side * rng.uniform(34.0, 82.0)
            y = rng.uniform(-24.0, 48.0)
            radius = rng.uniform(0.65, 2.5)
            bpy.ops.mesh.primitive_ico_sphere_add(
                subdivisions=2, radius=1.0,
                location=(x, y, terrain_height(x, y) + radius * 0.32)
            )
            obj = bpy.context.object
            obj.name = f"Basalt outcrop {index*17+j+1:02d}"
            local = random.Random(SEED + index * 97 + j)
            for vertex in obj.data.vertices:
                vertex.co.x *= local.uniform(0.78, 1.22)
                vertex.co.y *= local.uniform(0.78, 1.28)
                vertex.co.z *= local.uniform(0.62, 1.35)
            obj.scale = (radius * 1.1, radius * 1.25, radius * 0.8)
            obj.data.materials.append(material)
            for poly in obj.data.polygons:
                poly.use_smooth = True


def create_dust_front(material):
    rng = random.Random(SEED + 11)
    verts, faces = [], []
    octa = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
    octa_faces = [(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)]
    for _ in range(1250):
        local_x = rng.gauss(0.0, 1.25)
        y = rng.uniform(-18.0, 88.0)
        z = terrain_height(-82.0 + local_x, y) + rng.uniform(0.35, 2.9)
        radius = rng.uniform(0.025, 0.105)
        base = len(verts)
        verts.extend((local_x + vx*radius, y + vy*radius, z + vz*radius) for vx,vy,vz in octa)
        faces.extend(tuple(base + q for q in face) for face in octa_faces)

    mesh = bpy.data.meshes.new("Suspended dust grains | octahedral motes")
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(material)
    mesh.update()
    obj = bpy.data.objects.new("03 | Pressure-front mineral dust", mesh)
    bpy.context.collection.objects.link(obj)

    obj.location.x = -82.0
    obj.keyframe_insert(data_path="location", frame=1)
    obj.keyframe_insert(data_path="location", frame=int(7.0 * FPS))
    obj.location.x = 82.0
    obj.keyframe_insert(data_path="location", frame=int(13.5 * FPS))
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert(data_path="scale", frame=1)
    obj.scale = (1.0, 1.0, 1.0)
    obj.keyframe_insert(data_path="scale", frame=int(7.0 * FPS))
    obj.keyframe_insert(data_path="scale", frame=int(13.4 * FPS))
    obj.scale = (0.001, 0.001, 0.001)
    obj.keyframe_insert(data_path="scale", frame=int(14.0 * FPS))
    return obj


def add_origin_point():
    mat = bpy.data.materials.new("Origin | warm mineral emission")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (1.0, 0.63, 0.27, 1.0)
    emission.inputs["Strength"].default_value = 2.2
    links.new(emission.outputs["Emission"], out.inputs["Surface"])

    point = Vector((0.0, 46.0, terrain_height(0.0, 46.0) + 0.35))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.16, location=point)
    obj = bpy.context.object
    obj.name = "02 | The originating point"
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True

    light_data = bpy.data.lights.new("Origin glow", "POINT")
    light_data.energy = 8.0
    light_data.color = (1.0, 0.48, 0.20)
    light_data.shadow_soft_size = 2.0
    light_obj = bpy.data.objects.new("Origin glow", light_data)
    bpy.context.collection.objects.link(light_obj)
    light_obj.location = point + Vector((0, 0, 0.5))
    for frame, energy in ((1,8.0),(160,2.0),(330,1.0),(360,10.0)):
        light_data.energy = energy
        light_data.keyframe_insert(data_path="energy", frame=frame)


def create_camera(scene):
    data = bpy.data.cameras.new("Camera | low wide basin observer")
    camera = bpy.data.objects.new("Camera | low wide basin observer", data)
    bpy.context.collection.objects.link(camera)
    camera.location = (0.0, -28.0, 7.8)
    aim(camera, (0.0, 55.0, 2.0))
    data.lens = 34.0
    data.clip_start = 0.1
    data.clip_end = 500.0
    data.dof.use_dof = True
    data.dof.focus_distance = 95.0
    data.dof.aperture_fstop = 8.0
    camera.keyframe_insert(data_path="location", frame=1)
    camera.location = (1.4, -23.5, 8.6)
    camera.keyframe_insert(data_path="location", frame=330)
    camera.location = (0.0, -23.5, 8.2)
    camera.keyframe_insert(data_path="location", frame=360)
    for frame, lens in ((1,34.0),(330,34.0),(360,72.0)):
        data.lens = lens
        data.keyframe_insert(data_path="lens", frame=frame)
    scene.camera = camera
    return camera


def setup_world_and_lights(scene):
    world = bpy.data.worlds.new("The World That Listens | dusk atmosphere")
    world.use_nodes = True
    scene.world = world
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputWorld")
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Color"].default_value = (0.003, 0.006, 0.012, 1.0)
    background.inputs["Strength"].default_value = 0.24
    links.new(background.outputs["Background"], output.inputs["Surface"])

    key = add_area("Key | warm grazing source", (-28,-2,29), (0,45,0), 4800, (1.0,0.77,0.53), 22)
    fill = add_area("Fill | cool sky return", (31,25,24), (0,58,0), 2300, (0.47,0.61,0.78), 32)
    rim = add_area("Rim | distant mineral haze", (-10,112,31), (0,42,0), 7300, (1.0,0.69,0.39), 38)

    sun_data = bpy.data.lights.new("Sun | low horizon graze", "SUN")
    sun_data.energy = 0.75
    sun_data.angle = math.radians(7.0)
    sun_data.color = (1.0, 0.81, 0.62)
    sun = bpy.data.objects.new("Sun | low horizon graze", sun_data)
    bpy.context.collection.objects.link(sun)
    sun.location = (-20,-20,30)
    aim(sun, (0,45,0))

    for frame, energy in ((1,220),(45,1200),(156,4800),(300,5100),(330,3000),(360,180)):
        key.data.energy = energy
        key.data.keyframe_insert(data_path="energy", frame=frame)
        fill.data.energy = energy * 0.48
        fill.data.keyframe_insert(data_path="energy", frame=frame)
        rim.data.energy = energy * 1.35
        rim.data.keyframe_insert(data_path="energy", frame=frame)
    for frame, strength in ((1,0.015),(80,0.08),(160,0.24),(330,0.24),(360,0.008)):
        background.inputs["Strength"].default_value = strength
        background.inputs["Strength"].keyframe_insert(data_path="default_value", frame=frame)




def create_atmosphere_volume():
    """Bound the haze to the basin so Cycles does not integrate it to the far clip."""
    volume_material = bpy.data.materials.new("Basin atmosphere | bounded mineral haze")
    volume_material.use_nodes = True
    nodes = volume_material.node_tree.nodes
    links = volume_material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    volume = nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = (0.44, 0.52, 0.60, 1.0)
    volume.inputs["Density"].default_value = 0.0012
    volume.inputs["Anisotropy"].default_value = 0.42
    links.new(volume.outputs["Volume"], output.inputs["Volume"])

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 68.0, 19.0))
    fog = bpy.context.object
    fog.name = "04 | Bounded atmospheric volume"
    fog.dimensions = (212.0, 210.0, 46.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    fog.data.materials.append(volume_material)
    fog.display_type = "WIRE"
    fog.hide_render = False
    return fog


def configure_scene(scene, args):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.seed = SEED
    scene.cycles.volume_bounces = 1
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    # Biased ray marching is a deliberate preview compromise: it reduces the
    # cost of dense volume integration while keeping visible atmospheric depth.
    if hasattr(scene.cycles, "volume_biased"):
        scene.cycles.volume_biased = True
    if hasattr(scene.cycles, "volume_step_rate"):
        scene.cycles.volume_step_rate = 2.5
    if hasattr(scene.cycles, "volume_max_steps"):
        scene.cycles.volume_max_steps = 256
    if hasattr(scene.cycles, "denoiser"):
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.use_persistent_data = True
    scene.render.resolution_x = args.width
    scene.render.resolution_y = args.height
    scene.render.resolution_percentage = 100
    scene.render.fps = args.fps
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = FRAME_COUNT
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 16
    scene.render.film_transparent = False
    scene.render.use_file_extension = True
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.35
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.render.threads_mode = "AUTO"


def build_scene(args):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure_scene(scene, args)
    rock = create_rock_material()
    dust = create_dust_material()
    terrain = create_terrain(rock)
    add_wave_geometry(terrain)
    create_rock_outcrops(rock)
    create_dust_front(dust)
    add_origin_point()
    setup_world_and_lights(scene)
    create_atmosphere_volume()
    camera = create_camera(scene)
    scene.frame_set(1)
    scene.camera = camera
    scene["film"] = "Film III — The World That Listens"
    scene["render_status"] = "Blender look-development proof, not final master"
    scene["terrain"] = "361 x 381 quad height field with procedural basalt material"
    scene["wave_system"] = "Geometry Nodes radial expansion plus travelling pressure front"
    scene["room_profile_status"] = "reference only; live playback map not approved"
    return scene


def main():
    args = parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    scene = build_scene(args)
    blend_path = Path(args.save_blend).resolve() if args.save_blend else out_dir / "film3_first_slice.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    start, end = max(1,args.start_frame), min(FRAME_COUNT,args.end_frame)
    if end < start:
        raise ValueError("end-frame must be greater than or equal to start-frame")
    for frame in range(start, end+1):
        scene.frame_set(frame)
        scene.render.filepath = str(out_dir / f"frame_{frame:04d}")
        bpy.ops.render.render(write_still=True)
        if frame == start or frame % 24 == 0 or frame == end:
            print(f"Film III Blender render: {frame}/{end}", flush=True)

    manifest = {
        "title": "The World That Listens — Film III",
        "status": "Blender look-development scene; not final master",
        "blender_version": bpy.app.version_string,
        "render_engine": scene.render.engine,
        "resolution": [args.width,args.height],
        "frame_rate": args.fps,
        "programme_duration_seconds": DURATION,
        "rendered_frame_range": [start,end],
        "rendered_frame_count": end-start+1,
        "samples": args.samples,
        "scene_file": blend_path.name,
        "terrain": "281 x 281 quad mesh; basin folds and distant escarpment",
        "materials": "Principled BSDF, multiscale noise, roughness variation, dual bump",
        "atmosphere": "Bounded Principled Volume around the basin; Cycles biased volume ray marching for preview speed",
        "motion": "Geometry Nodes radial wave and travelling pressure front; animated dust cloud",
        "limitations": [
            "15-second look-development section, not the complete 150-second edit",
            "SDR preview, not a scene-linear or HDR master",
            "volume ray marching uses a faster biased preview mode; final mastering should compare against an unbiased/high-detail volume pass",
            "reference room profile remains unapproved for live playback"
        ]
    }
    (out_dir / "render_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")
    print("Film III Blender scene and render complete.",flush=True)


if __name__ == "__main__":
    main()
