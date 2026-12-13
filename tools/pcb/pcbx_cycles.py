# SPDX-License-Identifier: GPL-2.0-or-later
"""Blender worker for pcbx_render.py. Input files and output directory are supplied by its caller."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector
import numpy as np


def material(name, color, roughness=.42, metallic=0.0):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    bsdf = result.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return result


def emission(name, mask=None):
    material_ = bpy.data.materials.new(name)
    material_.use_nodes = True
    nodes, links = material_.node_tree.nodes, material_.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emit = nodes.new("ShaderNodeEmission")
    if mask is not None:
        texture = image_node(nodes, mask)
        trans = nodes.new("ShaderNodeBsdfTransparent")
        mix = nodes.new("ShaderNodeMixShader")
        links.new(texture.outputs["Alpha"], mix.inputs[0])
        links.new(trans.outputs[0], mix.inputs[1])
        links.new(emit.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], output.inputs["Surface"])
    else:
        links.new(emit.outputs[0], output.inputs["Surface"])
    return material_


def image_node(nodes, image):
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    tex.extension = "CLIP"
    return tex


def mapped_image(path):
    image = bpy.data.images.load(str(path))
    image.colorspace_settings.name = "Non-Color"
    image.alpha_mode = "CHANNEL_PACKED"
    return image


def face_material(path, kind, finish):
    recipes = {
        # Values are linear reflectance; the AgX transform is applied after lighting.
        "neutral": ((.108, .109, .112), (.132, .133, .139), .44, 0),
        "black": ((.024, .025, .028), (.031, .033, .039), .44, 0),
        "white": ((.78, .77, .72), (.80, .79, .74), .36, 0),
        "flex": ((.21, .074, .014), (.35, .154, .025), .37, .08),
    }
    base, covered, rough, transmission = recipes[kind]
    metal = {
        "neutral": ((.47, .46, .429), .66, .28),
        "ENIG": ((.71, .48, .16), .80, .26),
        "hard gold": ((.82, .55, .18), .84, .23),
    }
    metal_color, metallic, metal_rough = metal[finish]
    ma = material("CAD copper, mask and legend", base, rough)
    nodes, links = ma.node_tree.nodes, ma.node_tree.links
    principled = nodes.get("Principled BSDF")
    tex = image_node(nodes, mapped_image(path))
    split = nodes.new("ShaderNodeSeparateColor")
    links.new(tex.outputs["Color"], split.inputs[0])

    def math_node(op, a, b):
        node = nodes.new("ShaderNodeMath")
        node.operation = op
        for i, value in enumerate((a, b)):
            if isinstance(value, (int, float)):
                node.inputs[i].default_value = value
            else:
                links.new(value, node.inputs[i])
        return node.outputs[0]

    def mix_color(factor, one, two):
        mix = nodes.new("ShaderNodeMixRGB")
        links.new(factor, mix.inputs[0])
        for socket, value in zip(mix.inputs[1:], (one, two)):
            if isinstance(value, tuple):
                socket.default_value = (*value, 1)
            else:
                links.new(value, socket)
        return mix.outputs[0]

    copper = split.outputs["Red"]
    openings = split.outputs["Green"]
    legend = split.outputs["Blue"]
    exposed = math_node("MULTIPLY", copper, openings)
    overlay = mix_color(copper, base, covered)
    bare = (.25, .17, .07) if kind != "flex" else (.25, .085, .018)
    overlay = mix_color(openings, overlay, bare)
    color = mix_color(exposed, overlay, metal_color)
    color = mix_color(legend, color, (.87, .86, .81) if kind != "white" else (.25, .23, .19))
    links.new(color, principled.inputs["Base Color"])
    links.new(math_node("MULTIPLY", metallic, exposed), principled.inputs["Metallic"])
    links.new(math_node("ADD", rough, math_node("MULTIPLY", metal_rough - rough, exposed)),
              principled.inputs["Roughness"])
    links.new(math_node("MULTIPLY", transmission, math_node("SUBTRACT", 1, exposed)),
              principled.inputs["Transmission Weight"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .19
    bump.inputs["Distance"].default_value = .020
    links.new(math_node("ADD", exposed, math_node("MULTIPLY", copper, .20)), bump.inputs["Height"])
    links.new(bump.outputs[0], principled.inputs["Normal"])
    trans = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    links.new(tex.outputs["Alpha"], mix.inputs[0])
    links.new(trans.outputs[0], mix.inputs[1])
    links.new(principled.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes.get("Material Output").inputs["Surface"])
    return ma


class Layout:
    def __init__(self, config, scratch):
        self.conf = config
        self.scratch = scratch
        self.box = config["box"]
        self.width, self.height = config["size"]
        self.cx = self.box[0] + self.box[2] / 2
        self.cy = self.box[1] + self.box[3] / 2
        self.ppmm = self.width / self.box[2]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = bpy.context.scene
        self.scene.render.engine = "CYCLES"
        self.scene.render.film_transparent = True
        self.scene.render.resolution_x = self.width
        self.scene.render.resolution_y = self.height
        self.scene.render.resolution_percentage = 100
        self.scene.render.image_settings.file_format = "PNG"
        self.scene.render.image_settings.color_mode = "RGBA"
        self.scene.render.image_settings.color_depth = "8"
        self.scene.cycles.max_bounces = 5
        self.scene.cycles.transparent_max_bounces = 8
        self.scene.cycles.adaptive_threshold = .028
        self.scene.cycles.seed = 9426
        self.denoiser = "OpenImageDenoise"
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "OPTIX"
            prefs.get_devices()
            for dev in prefs.devices:
                dev.use = dev.type == "OPTIX"
            if any(dev.use for dev in prefs.devices):
                self.scene.cycles.device = "GPU"
                self.denoiser = "OptiX"
        except (AttributeError, RuntimeError, TypeError):
            pass
        self.scene.cycles.denoiser = "OPTIX" if self.denoiser == "OptiX" else "OPENIMAGEDENOISE"
        self.cam = bpy.data.cameras.new("Survey orthographic camera")
        self.cam.type = "ORTHO"
        self.cam.sensor_fit = "HORIZONTAL"
        self.cam.ortho_scale = self.box[2]
        self.cam.clip_start = .05
        self.cam.clip_end = 3000
        self.camera = bpy.data.objects.new(self.cam.name, self.cam)
        self.scene.collection.objects.link(self.camera)
        self.scene.camera = self.camera
        world = bpy.data.worlds.new("Studio fill")
        world.use_nodes = True
        BG = world.node_tree.nodes.get("Background")
        BG.inputs[0].default_value = (.65, .69, .78, 1)
        BG.inputs[1].default_value = .69
        self.scene.world = world
        self.lights = []
        self.meshes = []
        self.official_meshes = {}
        self.part_materials = {
            "ceramic": material("Ceramic", (.30, .18, .079), .34),
            "polymer": material("Moulded polymer", (.036, .039, .042), .44),
            "shell": material("Connector shell", (.64, .62, .56), .36),
            "terminal": material("Terminal metal", (.55, .54, .50), .31, .73),
            "screen": material("Module shield", (.60, .61, .62), .36, .68),
            "resistor": material("Resistive body", (.015, .016, .020), .42),
            "emitter": material("Unlit phosphor", (.80, .64, .13), .32),
            "emitter case": material("Ceramic LED body", (.81, .79, .73), .35),
            "board wall": material("Cut laminate", (.24, .14, .058), .5),
            "plated wall": material("Plated drill wall", (.52, .36, .13), .31, .72),
            "stiffener": material("Polyimide stiffener", (.148, .045, .008), .43),
        }

    def world(self, x, y, z):
        return (x - self.cx, -(y - self.cy), z)

    def mesh(self, name, verts, faces, mat, uv=None, record=True):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.update()
        if uv:
            data = mesh.uv_layers.new(name="Board coordinates").data
            for i, point in enumerate(uv):
                data[i].uv = point
        mesh.materials.append(mat)
        obj = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(obj)
        if record:
            self.meshes.append(obj)
        return obj

    def surface(self, z, mat, sign):
        x, y, w, h = self.box
        coords = [(x, y + h, z), (x + w, y + h, z), (x + w, y, z), (x, y, z)]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if sign < 0:
            coords.reverse()
            uv.reverse()
        return self.mesh("Registered PCB layer surface",
                         [self.world(*p) for p in coords], [(0, 1, 2, 3)], mat, uv)

    def walls(self, contours, low, high, mat):
        points, faces = [], []
        for loop in contours:
            start, count = len(points), len(loop)
            if count < 3:
                continue
            points.extend(self.world(x, y, z) for x, y in loop for z in (low, high))
            for i in range(count):
                a, b = start + 2 * i, start + 2 * ((i + 1) % count)
                faces.append((a, b, b + 1, a + 1))
        if faces:
            self.mesh("Extruded board or drilled plating walls", points, faces, mat)

    def lights_for(self, sign):
        for lamp in self.lights:
            bpy.data.objects.remove(lamp, do_unlink=True)
        self.lights.clear()
        scale = max(55., min(300., self.box[2])) / 105
        lights = [
            ((-125,-140,168), (1,.95,.87), 300000, 148),
            ((99,138,90), (.82,.93,1), 280000, 100),
            ((130,-80,-98), (.86,.94,1), 155000, 105),
            ((-55,80,-85), (1,.93,.84), 108000, 96),
            ((-97,80,282), (1,.96,.9), 297000, 124),
        ]
        for (x, y, z), color, power, size in lights:
            data = bpy.data.lights.new("Studio disc", "AREA")
            data.energy = power * scale ** 2
            data.color = color
            data.shape = "DISK"
            data.size = size * scale
            lamp = bpy.data.objects.new(data.name, data)
            self.scene.collection.objects.link(lamp)
            lamp.location = Vector((x * scale, y * scale, z * scale * sign))
            lamp.rotation_euler = (-lamp.location).to_track_quat("-Z", "Y").to_euler()
            self.lights.append(lamp)

    def box_mesh(self, part, box, low, high, mat, bevel=True):
        xy, angle = part
        x, y, w, h = box
        if not w or not h:
            return
        points = []
        for z in (low, high):
            for px, py in ((x, y), (x + w, y), (x + w, y + h), (x, y + h)):
                dx, dy = self.rotate(px, py, angle)
                points.append(self.world(xy[0] + dx, xy[1] + dy, z))
        faces = [(0,1,2,3), (7,6,5,4), (1,0,4,5), (2,1,5,6), (3,2,6,7), (0,3,7,4)]
        obj = self.mesh("Footprint-sized solid", points, faces, mat)
        if bevel:
            fillet = obj.modifiers.new("Small moulded bevel", "BEVEL")
            fillet.width = min(w, h, high - low) * .14
            fillet.segments = 2

    @staticmethod
    def rotate(x, y, angle):
        angle = math.radians(angle)
        return x * math.cos(angle) + y * math.sin(angle), -x * math.sin(angle) + y * math.cos(angle)

    def proxies(self, shapes, z, sign):
        # Proxies use measured land/footprint envelopes and illustrative body
        # height categories. They cannot change the adjacent copper footprints.
        batches = {}
        for xy, angle, box, style, height in shapes:
            batches.setdefault((style, tuple(round(v, 3) for v in box), height), []).append((xy, angle))
        for (style, (x, y, w, h), height), placements in batches.items():
            part = placements[0]
            label = {
                "connector": "shell", "resistor": "resistor", "capacitor": "ceramic", "module": "screen",
                "emitter": "emitter case",
            }.get(style, "polymer")
            shrink = .80 if style == "connector" else .95
            wall = ((1 - shrink) * w / 2, (1 - shrink) * h / 2)
            initial = len(self.meshes)

            def add(rect, height_band, mat):
                low, high = sorted((z + sign * height_band[0], z + sign * height_band[1]))
                self.box_mesh(part, rect, low, high, self.part_materials[mat])

            add((x+wall[0], y+wall[1], w*shrink, h*shrink), (.02, height), label)
            if style == "connector":
                # Placement is exact. The inset is an illustrative keyed recess.
                add((x + .19*w, y + .24*h, .62*w, .52*h), (height, height + .025), "polymer")
            elif style in {"capacitor", "resistor"}:
                if w >= h:
                    ends = [(x, y, w*.20, h), (x+w*.80, y, w*.20, h)]
                else:
                    ends = [(x, y, w, h*.20), (x, y+h*.80, w, h*.20)]
                for rect in ends:
                    add(rect, (.025, height + .04), "terminal")
            elif style == "emitter":
                add((x + .24*w, y + .24*h, .52*w, .52*h), (height, height+.06), "emitter")
            # Linked instancing of equal shapes, using the world rotation delta.
            originals = self.meshes[initial:]
            for (px, py), orient in placements[1:]:
                delta = orient - part[1]
                dx, dy = self.rotate(*self.world(*part[0], 0)[:2], -delta)
                for source in originals:
                    instance = source.copy()
                    self.scene.collection.objects.link(instance)
                    instance.rotation_euler.z = math.radians(delta)
                    ix, iy, _ = self.world(px, py, 0)
                    instance.location = (ix - dx, iy - dy, 0)
                    self.meshes.append(instance)

    def official_models(self, placements, z, sign):
        official = {}
        for spec in placements:
            digest = spec["sha256"]
            if digest not in self.official_meshes:
                groups = json.loads(Path(spec["mesh"]).read_text(encoding="utf-8"))
                meshes = []
                for i, group in enumerate(groups):
                    color = tuple(min(1, max(0, v)) for v in group["color"])
                    ma = material("KiCad STEP face colour", color, .35)
                    if group.get("alpha", 1) < .9:
                        ma.node_tree.nodes.get("Principled BSDF").inputs["Transmission Weight"].default_value = .2
                    mesh = bpy.data.meshes.new(f"KiCad STEP material group {i}")
                    mesh.from_pydata(group["vertices"], [], group["faces"])
                    mesh.update()
                    mesh.materials.append(ma)
                    meshes.append(mesh)
                self.official_meshes[digest] = meshes
            if not self.official_meshes[digest]:
                continue
            rotate = Matrix.Rotation
            rx, ry, rz = [math.radians(-v) for v in spec["rotation"]]
            scale = Matrix.Diagonal((*spec["scale"], 1))
            side = rotate(math.pi, 4, "X") if sign < 0 else Matrix.Identity(4)
            pose = (Matrix.Translation(self.world(*spec["xy"], z))
                    @ rotate(math.radians(spec["footprintAngle"]), 4, "Z") @ side
                    @ Matrix.Translation(Vector(spec["offset"]))
                    @ rotate(rz, 4, "Z") @ rotate(ry, 4, "Y") @ rotate(rx, 4, "X") @ scale)
            for mesh in self.official_meshes[digest]:
                obj = bpy.data.objects.new("Official footprint STEP body", mesh)
                obj.matrix_world = pose
                self.scene.collection.objects.link(obj)
                self.meshes.append(obj)
            official.setdefault(spec["ref"], []).append(digest)
        return official

    def clear(self):
        for obj in self.meshes:
            bpy.data.objects.remove(obj, do_unlink=True)
        self.meshes.clear()
        self.official_meshes.clear()
        for datablocks in (bpy.data.meshes, bpy.data.images, bpy.data.materials):
            for data in list(datablocks):
                if data.users == 0 and data not in self.part_materials.values():
                    datablocks.remove(data)

    def render(self, name, *, flat=False):
        self.scene.cycles.samples = 24 if flat else self.conf["samples"]
        self.scene.cycles.use_denoising = not flat
        self.scene.cycles.use_adaptive_sampling = not flat
        self.scene.view_settings.view_transform = "Standard" if flat else "AgX"
        self.scene.view_settings.look = "None" if flat else "AgX - Medium High Contrast"
        self.scene.view_settings.exposure = 0 if flat else -.08
        self.scene.render.filter_size = .33 if flat else 1.05
        self.scene.render.filepath = str(self.scratch / name)
        bpy.ops.render.render(write_still=True)

    def read_alpha(self, name, sign):
        image = bpy.data.images.load(str(self.scratch / name), check_existing=False)
        values = np.empty(self.width * self.height * 4, dtype=np.float32)
        image.pixels.foreach_get(values)
        out = values.reshape((self.height, self.width, 4))[::-1, :, 3]
        bpy.data.images.remove(image)
        return out if sign == 1 else out[:, ::-1]

    def target_batches(self, targets):
        groups = []
        for target in targets:
            poly = target[3]
            x, y = zip(*poly)
            x0, y0 = min(x) - .05, min(y) - .05
            x1, y1 = max(x) + .05, max(y) + .05
            grid = [(i, j) for i in range(math.floor(x0), math.floor(x1) + 1)
                    for j in range(math.floor(y0), math.floor(y1) + 1)]
            for cells, items in groups:
                if all(x1 <= a or y1 <= b or x0 >= c or y0 >= d
                       for cell in grid for a, b, c, d in cells.get(cell, ())):
                    break
            else:
                cells, items = {}, []
                groups.append((cells, items))
            for cell in grid:
                cells.setdefault(cell, []).append((x0, y0, x1, y1))
            items.append((target, (x0, y0, x1, y1)))
        return [items for _, items in groups]

    @staticmethod
    def centroid(poly, xy):
        # A chamfered/trapezoidal copper shape's physical centroid can differ
        # from KiCad's pad origin. Carry that known offset through the fit.
        local = [(x - xy[0], y - xy[1]) for x, y in poly]
        area = cx = cy = 0.0
        for (x, y), (u, v) in zip(local, local[1:] + local[:1]):
            cross = x * v - u * y
            area += cross
            cx += (x + u) * cross
            cy += (y + v) * cross
        if abs(area) < 1e-10:
            raise ValueError("Zero-area registration polygon")
        return cx / (3 * area), cy / (3 * area)

    def id_gate(self, name, targets, holes, sign):
        def anchor(id_, xy, expected, kind):
            x, y = xy
            shape = [(x + .079 * math.cos(i * math.tau / 24), y + .079 * math.sin(i * math.tau / 24))
                     for i in range(24)]
            return [id_, xy, expected, shape, kind]

        hole_targets = [anchor(id_, [x, y], [x, y], "drill centre") for id_, x, y in holes]
        measured = []
        for index, batch in enumerate(self.target_batches(targets + hole_targets)):
            faces, verts = [], []
            for (_, _, _, poly, _), _ in batch:
                faces.append(tuple(range(len(verts), len(verts) + len(poly))))
                verts.extend(self.world(x, y, 0) for x, y in poly)
            self.mesh("Flat emission CAD land and drill IDs", verts, faces, emission("ID emission"))
            id_name = f"{name}-id-{index}.png"
            self.render(id_name, flat=True)
            alpha = self.read_alpha(id_name, sign)
            self.clear()
            for (id_, centre, expected, poly, kind), (x0, y0, x1, y1) in batch:
                x0, x1 = ((x - self.box[0]) * self.ppmm for x in (x0, x1))
                y0, y1 = ((y - self.box[1]) * self.ppmm for y in (y0, y1))
                left, top = max(0, math.floor(x0)), max(0, math.floor(y0))
                right, bottom = min(self.width, math.ceil(x1)), min(self.height, math.ceil(y1))
                area = alpha[top:bottom, left:right]
                total = np.sum(area, dtype=np.float64)
                if total <= 0:
                    raise ValueError(f"{name} ID {id_} outside its registered raster window")
                du = float(np.sum(np.sum(area, axis=0) * (np.arange(left, right) + .5)) / total)
                dv = float(np.sum(np.sum(area, axis=1) * (np.arange(top, bottom) + .5)) / total)
                dx, dy = self.centroid(poly, centre)
                point = [du / self.ppmm + self.box[0] - dx, dv / self.ppmm + self.box[1] - dy]
                err = math.dist(point, expected)
                measured.append({"id": id_, "xy": expected, "measured": [round(p, 6) for p in point],
                                 "kind": kind, "residualMm": round(err, 6), "residualPx": round(err * self.ppmm, 6)})
        drilled = [x for x in measured if x["kind"] == "drill centre"]
        return {"pads": len(targets), "holes": len(holes),
                "maxResidualPx": max((p["residualPx"] for p in measured), default=0),
                "maxResidualMm": max((p["residualMm"] for p in measured), default=0),
                "holeResidualPx": max((p["residualPx"] for p in drilled), default=0),
                "firstHole": drilled[0] if drilled else None,
                "padChecks": [x for x in measured if x["kind"] != "drill centre"]}

    def run_face(self, job):
        name = job["face"]
        sign = 1 if name == "front" else -1
        self.camera.location = (0, 0, 320 * sign)
        self.camera.rotation_euler = (0, 0 if sign == 1 else math.pi, 0)
        self.lights_for(sign)
        thickness = self.conf["thickness"]
        low, high = -thickness / 2, thickness / 2
        z = sign * thickness / 2
        ma = face_material(self.scratch / (name + "-mask.png"), job["material"], job["finish"])
        self.surface(z, ma, sign)
        self.walls(self.conf["edge"], low, high, self.part_materials["board wall"])
        for plated, material_name in ((True, "plated wall"), (False, "board wall")):
            contours = [poly for poly, has_plating in job["holeWalls"] if has_plating == plated]
            self.walls(contours, low, high, self.part_materials[material_name])
        official = self.official_models(job.get("officialModels", []), z, sign)
        proxies = {ref: data for ref, data in job["parts"].items() if ref not in official}
        job["modelAudit"] = {"official": official, "fallback": sorted(proxies)}
        self.proxies(proxies.values(), z, sign)
        for face, rect, t in self.conf["stiffeners"]:
            stiff_sign = 1 if face == "F" else -1
            a, b = sorted((stiff_sign * thickness / 2, stiff_sign * (thickness / 2 + t)))
            self.box_mesh(((0, 0), 0), rect, a, b, self.part_materials["stiffener"], bevel=False)
        self.render(name + ".png")
        self.clear()
        # Reload the unlit occupancy material; the pass has no components,
        # colour transform, denoising, direct lighting or texture bump.
        image = mapped_image(self.scratch / (name + "-mask.png"))
        self.surface(0, emission("Substrate emission", image), sign)
        self.render(name + "-silhouette.png", flat=True)
        self.clear()
        return self.id_gate(name, job["targets"], job["holes"], sign)


def main():
    scratch = Path(sys.argv[1])
    layout = Layout(json.loads((scratch / "scene.json").read_text(encoding="utf-8")), scratch)
    gate = {"blender": bpy.app.version_string, "denoiser": layout.denoiser, "faces": {}, "models": {}}
    for job in layout.conf["faces"]:
        gate["faces"][job["face"]] = layout.run_face(job)
        gate["models"][job["face"]] = job["modelAudit"]
    (scratch / "gate.json").write_text(json.dumps(gate), encoding="utf-8")


if __name__ == "__main__":
    main()
