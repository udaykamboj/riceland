"""Place original limestone and vegetation along the surveyed riverbanks."""
from collections import OrderedDict

import bmesh
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


class Survey:
    def __init__(self, tiles):
        self.depsgraph = bpy.context.evaluated_depsgraph_get()
        self.tiles = list(tiles)
        self.trees = OrderedDict()
        bounds = np.array([tile.bound_box for tile in self.tiles])[:, :, :2]
        self.low = bounds.min(axis=1) - .001
        self.high = bounds.max(axis=1) + .001

    def contact(self, x, y):
        xy = np.array((x, y))
        candidates = np.flatnonzero(np.all((self.low <= xy) & (self.high >= xy), axis=1))
        height, up = -np.inf, 0.
        for index in candidates:
            if index not in self.trees:
                self.trees[index] = BVHTree.FromObject(self.tiles[index], self.depsgraph)
                if len(self.trees) > 18:
                    self.trees.popitem(last=False)
            self.trees.move_to_end(index)
            hit, normal, _, _ = self.trees[index].ray_cast((x, y, 1600), (0, 0, -1), 1900)
            if hit is not None and hit.z > height:
                height, up = hit.z, normal.z
        return height, up

    def height(self, x, y):
        return self.contact(x, y)[0]


def dress_ravine(scene, survey, sections, stages, lake):
    rng = np.random.default_rng(46717)
    collection = bpy.data.collections.new("Ravine banks and woodland")
    scene.collection.children.link(collection)

    def material(name, color):
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = (*color, 1)
        mat.use_nodes = True
        shader = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        shader.inputs["Base Color"].default_value = mat.diffuse_color
        shader.inputs["Roughness"].default_value = .82
        return mat

    stone = [
        material("Weathered limestone", (.27, .287, .258)),
        material("Limestone in shade", (.166, .191, .170)),
        material("Limestone lichen", (.31, .325, .247)),
        material("Rock moss", (.105, .184, .066)),
    ]
    trunk = material("Woodland bark", (.088, .051, .028))
    foliage = [
        [material("Woodland leaf", rgb) for rgb in ((.037, .137, .068), (.056, .232, .098), (.115, .302, .118))],
        [material("Spring leaf", rgb) for rgb in ((.067, .165, .046), (.127, .263, .068), (.198, .344, .097))],
        [material("Blossom", rgb) for rgb in ((.262, .079, .104), (.505, .201, .248), (.69, .34, .373))],
    ]

    def mesh_asset(name, geometry, materials):
        mesh = bpy.data.meshes.new(name)
        for mat in materials:
            mesh.materials.append(mat)
        geometry.normal_update()
        geometry.to_mesh(mesh)
        geometry.free()
        color = mesh.color_attributes.new(name="Study", type="BYTE_COLOR", domain="CORNER")
        for face in mesh.polygons:
            for loop in face.loop_indices:
                color.data[loop].color = materials[face.material_index].diffuse_color
        return mesh

    rocks = []
    for _ in range(6):
        rock = bmesh.new()
        bmesh.ops.create_icosphere(rock, subdivisions=2, radius=1)
        for v in rock.verts:
            v.co *= rng.uniform(.82, 1.15)
            v.co.z *= .70
        for face in rock.faces:
            up = face.normal.z
            face.material_index = int(rng.choice((0, 2, 3) if up > .45 else (0, 0, 1)))
        rocks.append(mesh_asset("Limestone bank boulder", rock, stone))

    trees = []
    for palette in foliage:
        for _ in range(4):
            tree = bmesh.new()
            trunk_vertices = bmesh.ops.create_cone(
                tree, cap_ends=True, segments=7, radius1=.107, radius2=.046, depth=.78)["verts"]
            for v in trunk_vertices:
                v.co.z += .31
            for _ in range(15):
                angle = rng.uniform(0, 2 * np.pi)
                radius = rng.uniform(.03, .57)
                spread = rng.uniform(.23, .40)
                x, y = radius * np.cos(angle), radius * np.sin(angle)
                level = rng.uniform(.63, 1.13) - .31 * radius
                crown = bmesh.ops.create_icosphere(tree, subdivisions=2, radius=spread)["verts"]
                for v in crown:
                    v.co *= rng.uniform(.78, 1.16)
                    v.co.x += x
                    v.co.y += y
                    v.co.z = v.co.z * .69 + level
                for f in {face for v in crown for face in v.link_faces}:
                    f.material_index = int(rng.choice((1, 2, 2, 3) if f.normal.z > -.1 else (1, 1, 2)))
                    f.smooth = True
            trees.append(mesh_asset("Deciduous woodland crown", tree, [trunk, *palette]))

    def place(name, mesh, x, y, z, size, aspect):
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        obj.location = (x, y, z)
        obj.rotation_euler.z = rng.uniform(0, 2 * np.pi)
        obj.scale = tuple(size * axis for axis in aspect)
        return obj

    track_y, track_x, track_width = sections.T
    # Clusters leave exposed gravel on inner bends and keep the active channel open.
    rock_count = 650
    sites = np.sort(rng.uniform(-2360, 1038, 2350))
    rock_sites = set(rng.choice(len(sites), rock_count, replace=False))
    for i, y in enumerate(sites):
        width = np.interp(y, track_y, track_width)
        center = np.interp(y, track_y, track_x)
        stage = np.interp(y, track_y, stages)
        bank = rng.choice((-1, 1))
        if i in rock_sites:
            x = center + bank * width * rng.uniform(.83, 2.3)
            z, up = survey.contact(x, y)
            if z > stage - .52 and z < stage + 13 and up > .32:
                size = rng.uniform(.62, 2.9)
                place("Bank limestone", rocks[rng.integers(len(rocks))], x, y, z - .26 * size,
                      size, (1, rng.uniform(.65, 1.45), rng.uniform(.65, 1.28)))
            continue
        x = center + bank * (width + rng.uniform(12, 218))
        z, up = survey.contact(x, y)
        grove = np.sin(y / 47 + np.cos(x / 58)) + np.cos(x / 45)
        # The two cultivated banks and their approach paths stay open.
        cultivated = -90 < y < 110 and abs(x) < 107
        if cultivated or up < .64 or not stage + 1.35 < z < 250 or grove < -.73:
            continue
        palette = 8 if (-102 < y < 300 and rng.random() < .20) else 4 * rng.integers(2)
        size = rng.uniform(2.4, 6.9)
        place("Ravine woodland", trees[palette + rng.integers(4)], x, y, z - .18, size,
              (rng.uniform(.7, 1.2), rng.uniform(.77, 1.14), rng.uniform(.92, 1.18)))


    lake_x, lake_y, lake_stage = lake
    for _ in range(260):
        angle = rng.uniform(0, 2 * np.pi)
        radius = rng.uniform(.9, 1.22)
        y = lake_y + 116 * radius * np.sin(angle)
        x = lake_x + 126 * radius * np.cos(angle) + .28 * (y - lake_y)
        elevation, up = survey.contact(x, y)
        if lake_stage + .08 < elevation < lake_stage + 3.5 and up > .58:
            size = rng.uniform(.45, 1.5)
            place("Shoreline gravel and cobbles", rocks[rng.integers(len(rocks))], x, y, elevation - .25 * size,
                  size, (1.0, .76, .6))
