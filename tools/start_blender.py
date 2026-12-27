"""Enable the installed MCP add-on when launching Blender for map authoring."""
import bpy
import addon_utils

addon_utils.enable("blender_mcp", default_set=True, persistent=True)
bpy.ops.wm.save_userpref()


def connect():
    bpy.context.scene.blendermcp_auto_start_server = True
    bpy.ops.blendermcp.start_server()
    print("Map authoring: Blender MCP is ready.")
    return None


bpy.app.timers.register(connect, first_interval=1.0)
