from PIL import Image
import math
from pathlib import Path
import json

from typing import Literal

def load_averages_json(fp: str) -> dict[str, str]:
    combined = {}

    with open(fp, "r") as d:
        for line in d:
            if not line.endswith("\n"):
                break
            if line.strip():
                combined.update(json.loads(line))

    return combined

def color_diff(a, b):
    dr = a[0] - b[0]
    dg = a[1] - b[1]
    db = a[2] - b[2]
    return (dr ** 2) + (dg ** 2) + (db ** 2)

def blockify(image_filepath: str, size: int = 256, mode: Literal["mean", "median"] ="mean"):
    texture_avgs = load_averages_json(f"average_colors_{mode}.jsonl")
    palette = [
        (tuple(map(int, color.split(","))), path) for color, path in texture_avgs.items()
    ]
    color_cache = {}

    block_cache = {}

    filename = ".".join(Path(image_filepath).name.split(".")[:-1])

    with Image.open(image_filepath) as ref_im:
        scale = size / min(ref_im.width, ref_im.height)
        w = round(ref_im.width * scale)
        h = round(ref_im.height * scale)

        if size == 0:
            w = ref_im.width
            h = ref_im.height

        ref_im = ref_im.resize((math.ceil(w),math.ceil(h))).convert("RGBA")

        new_im = Image.new("RGBA", (w*16, h*16))

        for x in range(w):
            for y in range(h):
                print((x, y))

                pixel = ref_im.getpixel((x,y))

                # pixel is less than 10% opaque (basically transparent)
                if pixel[-1] <= (255 * 0.1): # type: ignore
                    continue # skip transparent pixels
                else:
                    # find closest block
                    rgb = pixel[:3] # type: ignore

                    if rgb not in color_cache:
                        _, path = min(palette, key=lambda keyval: color_diff(rgb, keyval[0]))
                        color_cache[rgb] = path

                    block_path = color_cache[rgb]

                    # add block Image to cache if not in it already
                    if block_path not in block_cache:
                        with Image.open(block_path) as tile:
                            block_cache[block_path] = tile.convert("RGBA")
                    
                    block_im = block_cache[block_path]

                    # multiply by 16 because new image is 16 times bigger than reference
                    new_im.paste(block_im, (x * 16, y * 16))

        new_im.save(filename + f"_blockified_{mode}.png")
        new_im.show()

def main():
    image_filename = "sunset.jpeg"

    blockify(image_filename, size=1024, mode="mean")
    blockify(image_filename, size=1024, mode="median")

if __name__ == "__main__":
    # main()
    pass