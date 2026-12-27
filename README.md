# Blender map workspace

Ready for map authoring with Blender 5.3 and the installed Blender MCP add-on.

See [ENVIRONMENT_BLUEPRINT.md](ENVIRONMENT_BLUEPRINT.md) for the entirely free layered terrain, biome, water, architecture, and game export workflow. A.N.T. Landscape 0.2.0 is installed; base terrain generation and erosion were tested in Blender 5.3.

- `assets/blender/map_setup.blend`: starter project, meter units, MCP auto-start, Poly Haven integration enabled.
- `exports/`: exported game assets (GLB recommended for a future browser game).
- `references/`: map sketches and visual references.
- `tools/start_blender.py`: re-enables the installed MCP add-on and starts its connection.

Open the starter project in Blender to continue. To launch with explicit MCP initialization:

```sh
open -a Blender --args --python "$PWD/tools/start_blender.py"
```

No map geometry has been authored yet. The starter retains Blender's default cube, camera, and light.
Three.js, Rapier, multiplayer, and browser testing dependencies can be added when game implementation begins.
