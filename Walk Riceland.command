#!/bin/zsh
cd -- "${0:A:h}"
exec "/Applications/Blender.app/Contents/MacOS/Blender" \
  "$PWD/assets/terrain/Baked Terrain/Rice Land - Southern Ravine.blend" \
  --python "$PWD/tools/riceland_walk.py"
