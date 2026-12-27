"""First-person Blender walk test on the exact baked Riceland terrain triangles."""
import math
import time

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

EYE_HEIGHT = 1.70
STEP_HEIGHT = .34
MAX_GRADE = math.tan(math.radians(44))
SPAWNS = [
    ("Outer pass", 1668.0, 194.0, .02),
    ("Southern shelf", -340.0, -339.0, -.64),
    ("West lake", -804.0, -810.0, -2.20),
    ("Ravine trail", -32.0, -4.0, .74),
    ("Outer tile join", 1482.0, -200.0, 0.0),
    ("South glacial valley", 1600.0, -5680.0, -1.20),
    ("Eastern massif foothills", 3185.0, 3238.0, -.60),
    ("Northwest valley", -3750.0, 2840.0, 2.30),
    ("Regional tile join", 2394.0, 1440.0, 0.0),

]


RAVINE_SPAWNS = [
    ("Ravine trail", -32.0, -4.0, .74),
    ("North Lake outlet", 55.0, 995.0, 2.65),
    ("Upper southern ravine", -163.0, -890.0, -1.53),
    ("Lower gorge", -253.0, -1640.0, 1.48),
    ("Southern mouth", -173.0, -2310.0, 1.51),
]

class Terrain:
    def __init__(self, context):
        self.graph = context.evaluated_depsgraph_get()
        self.tiles = []
        for obj in bpy.data.collections["Baked terrain and collision"].objects:
            corners = list(obj.bound_box)
            low = tuple(min(v[i] for v in corners) for i in (0, 1))
            high = tuple(max(v[i] for v in corners) for i in (0, 1))
            self.tiles.append((low, high, obj))
        self.cache = {}

    def contact(self, x, y):
        highest = None
        for low, high, obj in self.tiles:
            if not (low[0] - .001 <= x <= high[0] + .001 and low[1] - .001 <= y <= high[1] + .001):
                continue
            bvh = self.cache.get(obj.name)
            if bvh is None:
                bvh = self.cache[obj.name] = BVHTree.FromObject(obj, self.graph)
            point, normal, _, _ = bvh.ray_cast((x, y, 2400), (0, 0, -1), 4800)
            if point is not None and (highest is None or point.z > highest[0]):
                highest = (point.z, normal, obj.name)
        return highest

    def move(self, position, x, y, grounded):
        hit = self.contact(x, y)
        if hit is None:
            return None
        current = self.contact(position.x, position.y)
        if current is None:
            return None
        distance = math.hypot(x - position.x, y - position.y)
        rise = hit[0] - current[0]
        grade = rise / max(distance, .001)
        if hit[0] > position.z + STEP_HEIGHT or (grounded and grade > MAX_GRADE and
                hit[1].z < math.cos(math.radians(44))):
            return None
        if distance > .001:
            nx, ny = (x - position.x) / distance, (y - position.y) / distance
            front = self.contact(x + .26 * nx, y + .26 * ny)
            if front is None or front[0] > position.z + STEP_HEIGHT + .26 * MAX_GRADE:
                return None
        return hit


class VIEW3D_OT_riceland_walk(bpy.types.Operator):
    bl_idname = "view3d.riceland_walk"
    bl_label = "Riceland terrain walk"
    bl_description = "Walk at 1.7 m and test the baked shelves, dips and terrain tile joins"

    def reset(self, station):
        name, x, y, self.yaw = self.spawns[station]
        hit = self.terrain.contact(x, y)
        if hit is None:
            raise RuntimeError(f"Spawn {name} has no baked surface")
        self.position = Vector((x, y, hit[0]))
        self.pitch = -.16
        self.vertical = 0.0
        self.grounded = True
        self.station = station
        self.tile = hit[2]
        self.crossings = 0
        print(f"Walk test: {name}, {self.tile}, eye height {EYE_HEIGHT:.2f} m", flush=True)

    def invoke(self, context, event):
        if not context.area or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Run Riceland terrain walk from the 3D View")
            return {"CANCELLED"}
        self.physics_enabled = context.scene.rigidbody_world.enabled
        context.scene.rigidbody_world.enabled = False
        self.area = context.area
        self.window = context.window
        self.manager = context.window_manager
        self.space = context.space_data
        self.region = next(r for r in context.area.regions if r.type == "WINDOW")
        self.view = self.space.region_3d
        self.view.view_perspective = "PERSP"
        self.space.clip_start, self.space.clip_end, self.space.lens = .055, 32000, 27
        self.space.overlay.show_overlays = False
        self.space.shading.type = "SOLID"
        self.space.shading.color_type = "VERTEX"
        self.space.shading.light = "STUDIO"
        self.space.shading.show_cavity = True
        self.space.shading.cavity_type = "BOTH"
        self.terrain = Terrain(context)
        self.keys = set()
        expanded = len(self.terrain.tiles) > 224
        if context.scene.objects.get("North Lake to the southern ravine mouth"):
            self.spawns = RAVINE_SPAWNS
        else:
            self.spawns = SPAWNS if expanded else SPAWNS[:5]
        self.reset(5 if expanded else 0)
        self.previous = time.monotonic()
        self.timer = self.manager.event_timer_add(1 / 60, window=context.window)
        self.manager.modal_handler_add(self)
        self.warp()
        self.update_view()
        return {"RUNNING_MODAL"}

    def warp(self):
        self.center = (self.region.x + self.region.width // 2, self.region.y + self.region.height // 2)
        self.window.cursor_warp(*self.center)
        self.window.cursor_modal_set("NONE")

    def update_view(self):
        xy = math.cos(self.pitch)
        direction = Vector((xy * math.cos(self.yaw), xy * math.sin(self.yaw), math.sin(self.pitch)))
        self.view.view_rotation = direction.to_track_quat("-Z", "Y")
        self.view.view_distance = .1
        self.view.view_location = self.position + Vector((0, 0, EYE_HEIGHT)) + direction * .1
        self.area.header_text_set(
            f"WASD walk  |  Shift fast  |  1–{len(self.spawns)} test sites  |  R reset  |  Esc release    "
            f"{SPAWNS[self.station][0]} · {self.tile} · {self.crossings} tile crossings"
        )
        self.area.tag_redraw()

    def modal(self, context, event):
        if event.type == "ESC":
            self.manager.event_timer_remove(self.timer)
            self.window.cursor_modal_restore()
            self.area.header_text_set(None)
            context.scene.rigidbody_world.enabled = self.physics_enabled
            return {"FINISHED"}
        if event.type == "MOUSEMOVE":
            dx, dy = event.mouse_x - self.center[0], event.mouse_y - self.center[1]
            if dx or dy:
                self.yaw -= dx * .0022
                self.pitch = min(1.42, max(-1.42, self.pitch + dy * .0022))
                self.window.cursor_warp(*self.center)
        elif event.value == "PRESS" and event.type in {
            "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE", "R"
        }:
            names = ("ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE")
            number = names.index(event.type) if event.type != "R" else self.station
            if number < len(self.spawns):
                self.reset(number)
        elif event.type in {"W", "A", "S", "D", "LEFT_SHIFT", "RIGHT_SHIFT"}:
            if event.value == "PRESS":
                self.keys.add(event.type)
            elif event.value == "RELEASE":
                self.keys.discard(event.type)
        elif event.type == "TIMER":
            now = time.monotonic()
            dt = min(.033, now - self.previous)
            self.previous = now
            forward = int("W" in self.keys) - int("S" in self.keys)
            left = int("A" in self.keys) - int("D" in self.keys)
            if forward or left:
                cos, sin = math.cos(self.yaw), math.sin(self.yaw)
                speed = (6.0 if {"LEFT_SHIFT", "RIGHT_SHIFT"} & self.keys else 2.7) * dt
                scale = speed / math.hypot(forward, left)
                dx = (forward * cos - left * sin) * scale
                dy = (forward * sin + left * cos) * scale
                px, py = self.position.x, self.position.y
                for x, y in ((px + dx, py + dy), (px + dx, py), (px, py + dy)):
                    if self.terrain.move(self.position, x, y, self.grounded):
                        self.position.x, self.position.y = x, y
                        break
            hit = self.terrain.contact(self.position.x, self.position.y)
            if hit is not None:
                height, _, tile = hit
                if tile != self.tile:
                    self.crossings += 1
                    print(f"Walk test crossed from {self.tile} to {tile}", flush=True)
                    self.tile = tile
                self.vertical -= 9.81 * dt
                next_z = self.position.z + self.vertical * dt
                if next_z <= height or (self.grounded and self.position.z <= height + .13):
                    self.position.z, self.vertical, self.grounded = height, 0.0, True
                else:
                    self.position.z, self.grounded = next_z, False
            self.update_view()
        return {"RUNNING_MODAL"}


def launch():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D":
                region = next(r for r in area.regions if r.type == "WINDOW")
                with bpy.context.temp_override(window=window, area=area, region=region):
                    bpy.ops.view3d.riceland_walk("INVOKE_DEFAULT")
                return None
    return .5


if __name__ == "__main__" and not bpy.app.background:
    bpy.utils.register_class(VIEW3D_OT_riceland_walk)
    keys = bpy.context.window_manager.keyconfigs.addon.keymaps.new(name="3D View", space_type="VIEW_3D")
    keys.keymap_items.new(VIEW3D_OT_riceland_walk.bl_idname, "F6", "PRESS")
    bpy.app.timers.register(launch, first_interval=.75)
