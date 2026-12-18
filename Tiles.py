import math
from pathlib import Path
from PIL import Image, ImageStat

from pydantic import validate_call, ValidationError
from helper import PaletteMethod, PaletteDict, JsonPaletteDict, PaletteInput, Method, Percentage, palette_validator, _get_methods_from_param, _is_nested_dict, RGB, rgb_validator

VALID_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}

class Tiles:
    palettes: dict[PaletteMethod, PaletteDict]

    def __init__(self):
        self.palettes = {}

    @validate_call
    def load_palette(self, source: PaletteInput, method: PaletteMethod = "median", *, overwrite: bool = False):
        """
        Loads a palette from a dict or json file

        `overwrite = True` will overwrite the current palette in the Tiles instance
        
        `overwrite = False` will update it with the laoded palette isntead 
        """
        
        data: dict[PaletteMethod, PaletteDict] | PaletteDict = {}

        # if its a Path/str to json and not a dict
        if isinstance(source, (Path, str)):
            path = Path(source)

            # ensure path leads to a json file
            if not path.is_file():
                raise FileNotFoundError(f"Palette file not found: {path}")
            if path.suffix.lower() != ".json":
                raise ValueError(f"Unsupported extension '{path.suffix}'. Expected '.json'.")

            try:
                # Parses JSON and validates the schema in one step
                json_data = palette_validator.validate_json(path.read_bytes())
                converted_data: dict[PaletteMethod, JsonPaletteDict] = {}

                if _is_nested_dict(json_data):
                    converted_data = json_data
                else:
                    converted_data[method] = json_data

                for m in converted_data:
                    data[m] = {}
                    
                    for k, v in converted_data[m].items():
                        # convert key to RGB tuple and validate it
                        newk: RGB = rgb_validator.validate_python(tuple(map(int, k.split(","))))

                        data[m][newk] = Path(v).resolve()

            except ValidationError as e:
                raise ValueError(f"Invalid palette data in {path}: {e}") from e

        else:
            data = source
            
        if not data:
            # empty dict {}
            print(f"Source palette is empty | {source}")
            return self.palettes

        # assign self.palettes based on data structure
        if _is_nested_dict(data):
            # dict[PaletteMethod, PaletteDict]
            for m in data.keys():
                if overwrite: self.palettes[m] = data[m]

                # inits palettes[m] if it doesn't exist and then updates it
                else: self.palettes.setdefault(m, {}).update(data[m])
        else:
            # PaletteDict {str: Path | str}
            if overwrite: self.palettes[method] = data
            else: self.palettes.setdefault(method, {}).update(data)

        return self.palettes

    @validate_call
    def build_palette(
            self,
            image_dir: Path,
            method: tuple[PaletteMethod, ...] | Method = "median",
            *,
            recursive: bool = True,
            min_pixel_opacity: Percentage = 0.30,
            min_tile_opacity: Percentage = 0,
            quiet: bool = True
        ):
        """
        Build color palettes from a directory of tile images.

        Args:
            image_dir: Directory containing the tile images.
            method: Color calculation method or tuple of methods.
                Use "all" to build palettes for every supported method.
            recursive: Whether to include subdirectories. Defaults to the
                Tiles instance's recursive setting if None.
            min_pixel_opacity: Minimum pixel opacity required for a pixel
                to contribute to the tile's representative color.
            min_tile_opacity: Minimum overall tile opacity required for
                inclusion in the palette. May be left at 0 when using
                tile_background="average" in Photile.render, which fills
                transparent areas with the tile's representative color.
            quiet: Whether to suppress progress output.
        """

        if not image_dir.exists(): raise FileNotFoundError(image_dir)
        if not image_dir.is_dir(): raise NotADirectoryError(image_dir) 
            
        
        # get all image paths to build palette from    
        files = [
            p for p in (
                    image_dir.rglob("*") if recursive
                    else image_dir.glob("*")
                )
            if p.is_file() and p.suffix.lower() in VALID_EXTENSIONS
        ]
        
        # if 'all', build palettes for all color "averaging" methods
        methods_to_run = _get_methods_from_param(method)

        num_files = len(files)
        for i in range(len(files)):
            with Image.open(files[i]) as im:
                if im.size == (16, 16): #! change this later
                    fn = im.filename
                
                    im = im.convert("RGBA")

                    # handle transparency
                    alpha = im.getchannel("A")

                    # calculate average alpha of tile and skip if it is below min_tile_opacity
                    # using mean[0] because image only has 1 channel
                    if (ImageStat.Stat(alpha).mean[0] / 255) < min_tile_opacity: continue

                    # get max between 1 and min_pixel_opacity on the alpha scale
                    # ignore transparent pixels (alpha=0)
                    threshold = max(1, math.ceil(min_pixel_opacity * 255))
                    split = min(256, threshold)
                    mask = alpha.point(([0] * split) + ([255] * (256 - split)))

                    # skip tiles that have no pixels meeting min_pixel_opacity
                    if mask.getbbox() is None: continue

                    stat = ImageStat.Stat(im, mask=mask)

                    for m in methods_to_run:

                        # get average color by [method] and round it then turn it into a tuple
                        # same as avg_color = stat[m][:3]
                        avg_color = tuple(map(round, getattr(stat, m)[:3])) # [R,G,B,A]
                
                        # init method palette if it doesn't exist and save as {(R,G,B): Path}
                        self.palettes.setdefault(m, {})[avg_color] = files[i].resolve()

                    if not quiet: print(f"({i+1}/{num_files}) ", fn)

    @validate_call
    def export_palette(self, method: tuple[PaletteMethod, ...] | Method = "all"):
        """Exports tile palettes as a dictionary 

        { "method": { "R,G,B": "relative/path/to/image" }}"""

        converted_palettes: dict[PaletteMethod, dict[str, str]] = {}

        methods_to_run = _get_methods_from_param(method)

        for m in methods_to_run:
            if m in self.palettes:
                converted_palettes[m] = {}

                for k, v in self.palettes[m].items():
                    newk = ",".join(map(str, k))
                    converted_palettes[m][newk] = str(Path(v).resolve().relative_to(Path.cwd(), walk_up=True))

        return converted_palettes