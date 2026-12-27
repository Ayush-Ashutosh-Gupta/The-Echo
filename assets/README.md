# The Echo — 3D Asset Pipeline

Studio: Oganesson Studios  
Author: Ayush Ashutosh Gupta

## Folders

- `models/shared/` — models used in several parts.
- `models/part-1/` to `models/part-6/` — models owned by one part.
- `textures/` — generated PBR texture sets (base colour, normal, and so on).
- `previews/` — rendered preview images for inspection.
- `source/` — build scripts and preview tools. Source files can be regenerated.

## Build

1. Create a Python virtual environment and install dependencies:

   ```bash
   python3 -m venv .venv
   .venv/bin/pip install -r assets/source/requirements.txt
   ```

2. Build an asset:

   ```bash
   .venv/bin/python assets/source/build_p1_01_serum_chair.py
   ```

3. Compress the shipped GLB (example with meshopt and WebP textures):

   ```bash
   npx --yes @gltf-transform/cli optimize assets/models/part-1/p1-01-serum-chair.glb \
     assets/models/part-1/p1-01-serum-chair.glb \
     --compress meshopt --meshopt-level high --simplify false --join false \
     --flatten false --palette false --instance false --texture-compress webp
   ```

## Preview

Open `assets/source/preview_viewer.html` in a browser with `?model=/assets/models/.../file.glb`.  
The viewer uses Three.js and the Meshopt decoder.

## Rules

- Story text, locked dialogue, and credits are never edited.
- Models are exported as GLB and compressed before shipping.
- Preview images are saved under `assets/previews/`.
