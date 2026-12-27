"""Fetch the Poly Haven source scans used by the terrain detail pass."""
import concurrent.futures
import json
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1] / "assets"
headers = {"User-Agent": "RiceLand/1.0 (Blender desktop asset import)"}

def fetch(url):
    with urlopen(Request(url, headers=headers), timeout=35) as response:
        return response.read()

def save(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(fetch(url))

def download(job):
    asset, kind = job
    resolution = "2k"
    if kind == "model":
        resolution = "1k"
    catalog = json.loads(fetch("https://api.polyhaven.com/files/"+asset))
    folder = root/("models" if kind == "model" else "materials")/"polyhaven"/asset
    if kind == "model":
        entry = catalog["gltf"][resolution]["gltf"]
        save(folder/(asset+".gltf"), entry["url"])
        for key, file in entry["include"].items():
            save(folder/key,file["url"])
    else:
        for key in ("Diffuse","Displacement","Rough"):
            save(folder/(key+".jpg"),catalog[key][resolution]["jpg"]["url"])
    print(asset, "ready", flush=True)

jobs = [(a,"texture") for a in ("rock_face","rock_ground_02","forest_ground_04","aerial_grass_rock")]
jobs += [("rock_face_01","model"),("boulder_01","model")]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    list(pool.map(download,jobs))
