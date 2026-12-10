# Blockify

Blockify turns photos into mosaics made of 16×16 Minecraft block textures. It
resizes the input, matches each pixel to the closest texture by RGB color, and
saves the result as a PNG. Nearly transparent pixels are left transparent.

This is a Python port of [chasecrampton/blockify](https://github.com/chasecrampton/blockify).

## Setup

From the project directory, create a Python virtual environment and install
Pillow:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install Pillow
```

The bundled color palettes contain absolute paths from the original machine.
Run this once to point both palettes at the bundled textures in `assets/block/`:

```sh
python - <<'PY'
import json
from pathlib import Path

for palette in Path(".").glob("average_colors_*.jsonl"):
    records = []
    for line in palette.read_text().splitlines():
        if line.strip():
            record = json.loads(line)
            records.append(json.dumps({
                rgb: (Path("assets/block") / Path(texture).name).as_posix()
                for rgb, texture in record.items()
            }))
    palette.write_text("\n".join(records) + "\n")
PY
```

## Usage

Run from the project directory:

```sh
python -c 'from blockify import blockify; blockify("assets/sunset.jpeg", size=64, mode="mean")'
```

This writes `sunset_blockified_mean.png` to the project directory and asks Pillow
to open a preview. A repeat run with the same input filename and mode overwrites
that PNG.

- `size` sets the shorter side of the resized input in pixels and defaults to
  `256`. Use `0` to keep the original input dimensions. Each input pixel
  becomes one tile, so the PNG is 16 times wider and taller than the resized input.
- `mode` selects the palette. Use `"mean"` (the default) or `"median"`.

Sample inputs are in `assets/`, and finished examples are in `exports/`.
