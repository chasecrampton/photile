from pathlib import Path
from PIL import Image, ImageStat
import json

TEXTURES_PATH = "/Users/chasecrampton/Downloads/block"
MAX_TRANS_PCT = 50.0

def get_average_color(img):
    data = img.get_flattened_data()
    print(data)

    Rsum, Bsum, Gsum = 0, 0, 0
    num_pixels = len(data) # num of pixels in image
    num_pixels_no_trans = len(data) # num of pixels in image without fully transparent pixels

    for pixel in data:
        if pixel[3] == 0: # fully transparent
            num_pixels_no_trans -= 1
            continue

        Rsum += pixel[0]
        Bsum += pixel[1]
        Gsum += pixel[2]

    trans_pct = ((num_pixels - num_pixels_no_trans) / num_pixels) * 100

    if trans_pct > MAX_TRANS_PCT: 
        return (Rsum // num_pixels_no_trans, Bsum // num_pixels_no_trans, Gsum // num_pixels_no_trans)
    else: # otherwise base average color only on fully colored pixels (lower transparency bias)
        return (Rsum // num_pixels, Bsum // num_pixels, Gsum // num_pixels)


if __name__ == "__main__":
    fp = "average_colors_median.jsonl"

    read_paths = set()

    with open(fp, "a+", encoding="utf-8") as dataf:
        dataf.seek(0)
        
        for line in dataf:
            if not line.endswith("\n"):
                break
            if line.strip():
                read_paths.add(next(iter(json.loads(line).values())))

        directory = Path(TEXTURES_PATH)
        files = [f for f in directory.iterdir() if f.is_file() and f.suffix.lower() == ".png"]

        num_files = len(files)

        for i in range(len(files)):
            # skip if already read in previous run
            if str(files[i].resolve()) in read_paths:
                continue

            with Image.open(files[i]) as im:
                if im.size == (16, 16): # only 16x16 for simplicity sake
                    print(f"({i+1}/{num_files}) ", im.filename) # type: ignore

                    im = im.convert("RGBA")

                    stat = ImageStat.Stat(im, mask=im.getchannel("A"))

                    total_pixels = im.width * im.height
                    visible_pixels = stat.count[0]

                    trans_pct = ((total_pixels - visible_pixels) / total_pixels) * 100
                    if trans_pct > MAX_TRANS_PCT:
                        print(f"Skipping {files[i]}: {trans_pct:.1f}% transparent")
                        continue

                    # get median color and ignore transparent images
                    median_color = stat.median[:3]
                    k = ",".join(str(round(v)) for v in median_color)

                    record = {k: str(files[i].resolve())}
                    dataf.write(json.dumps(record) + "\n")
                    dataf.flush()

                    print(k)
                else:
                    num_files -= 1
