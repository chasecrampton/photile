from pathlib import Path
from PIL import Image, ImageStat, UnidentifiedImageError
import json

#? TYPE CHECKING
from typing import Literal, Annotated, TypeIs, get_args
from pydantic import TypeAdapter, validate_call, Field, ValidationError

PaletteMethod = Literal["median", "mean", "rms"]
PaletteDict = dict[str, Path | str]
PaletteInput = Path | str | dict[PaletteMethod, PaletteDict] | PaletteDict
Method = PaletteMethod | Literal["all"]

palette_validator = TypeAdapter(type=dict[PaletteMethod, PaletteDict] | PaletteDict)

def _is_nested_palette(data: dict[PaletteMethod, PaletteDict] | PaletteDict,) -> TypeIs[dict[PaletteMethod, PaletteDict]]:
    first_val = next(iter(data.values()), None)
    return isinstance(first_val, dict)

VALID_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"}

#! TESTING
rel_pathlib = Path("/Users/chasecrampton/Downloads/photile/assets/block/acacia_door_bottom.png").relative_to(
    Path.cwd(), walk_up=True
)
print(Path.cwd())
print(rel_pathlib)

def _get_methods_from_param(method: tuple[PaletteMethod, ...] | Method) -> tuple[PaletteMethod, ...]:
        methods_to_run: tuple[PaletteMethod, ...]

        if method == "all":
            methods_to_run = get_args(PaletteMethod)
        elif isinstance(method, tuple):
            methods_to_run = method
        else:
            methods_to_run = (method,)

        return methods_to_run

class Tiles:
    MIN_TRANS_PCT: float
    recursive: bool
    default_method: PaletteMethod

    palettes: dict[PaletteMethod, PaletteDict]

    @validate_call
    def __init__(self, default_method: PaletteMethod = "median", *, image_dir: Path, recursive: bool = True, min_trans_pct: Annotated[float, Field(gt=0, lt=1)] = 0.3) -> None:
        self.set_min_trans_pct(min_trans_pct)
        self.default_method = default_method
        self.recursive = recursive
        self.palettes = {}

        if image_dir:
            self.build_palette(image_dir, default_method, recursive=recursive)

    @validate_call
    def load_palette(self, source: PaletteInput, method: PaletteMethod = "median", *, overwrite: bool):
        """
        Loads a palette from a dict or json file

        `overwrite = True` will overwrite the current palette in the Tiles instance
        
        `overwrite = False` will update it with the laoded palette isntead 
        """
        
        data: dict[PaletteMethod, PaletteDict] | PaletteDict

        # if its a Path/str to json and not a dict
        if isinstance(source, (Path, str)):
            path = Path(source)

            # ensure path leads to a json file
            if not path.is_file():
                raise FileNotFoundError(f"Palette file not found: {path}")
            if path.suffix.lower() != ".json":
                raise ValueError(f"Unsupported extension '{path.suffix}'. Expected '.json'.")

            try:
                # Parses JSON and validates the schema in one Rust-backed step
                data = palette_validator.validate_json(path.read_bytes())

            except ValidationError as e:
                raise ValueError(f"Invalid palette data in {path}: {e}") from e

        else:
            data = source
            
        if not data:
            # empty dict {}
            print(f"Source palette is empty | {source}")
            return self.palettes

        # assign self.palettes based on data structure
        if _is_nested_palette(data):
            # dict[PaletteMethod, PaletteDict]
            if overwrite: self.palettes = data
            else: self.palettes.update(data)
        else:
            # PaletteDict {str: Path | str}
            if overwrite: self.palettes[method] = data
            else: self.palettes[method].update(data)

        return self.palettes

    @validate_call
    def build_palette(self, image_dir: Path, method: tuple[PaletteMethod, ...] | Method = "median", recursive: bool | None = None, skip_trans = True, quiet: bool = True):
        """
        Reads a directory of images and builds a palette of the average colors based off of it
        """
        
        # if something passed, use it
        # if nothing passed, use self.recursive
        # if no self.recursive, use True
        recv: bool
        if recursive is not None: recv = recursive # value passed
        elif self.recursive is not None: recv = self.recursive # no value passed but self.recursive exists
        else: recv = True
        
        # get all image paths to build palette from    
        files = [
            p for p in (
                image_dir.rglob("*") if recv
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
                    threshold = int(max(0.0, min(1.0, self.MIN_TRANS_PCT)) * 255)
                    split = min(256, threshold)
                    mask = alpha.point([0] * split + [255] * (256 - split))

                    stat = ImageStat.Stat(im, mask=mask)

                    for m in methods_to_run:
                        # get average color by [method]
                        avg_color = getattr(stat, m)[:3] # [R,G,B,A]
                        k = ",".join(str(round(n) for n in avg_color))

                        # save as "R,G,B": "Path"
                        self.palettes[m][k] = files[i].resolve()

                    if not quiet: print(f"({i+1}/{num_files}) ", fn)
                else:
                    num_files -= 1
            

    @validate_call
    def export_palette(self, method: tuple[PaletteMethod, ...] | Method = "all"):
        """Exports tile palettes as a dictionary 

        { "method": { "R,G,B": "relative/path/to/image" }}"""

        converted_palettes: dict[PaletteMethod, dict[str, str]] = {}

        methods_to_run = _get_methods_from_param(method)

        for m in methods_to_run:
            converted_palettes[m] = {}

            for k, v in self.palettes[m].items():
                converted_palettes[m][k] = str(Path(v).relative_to(Path.cwd(), walk_up=True))

        return converted_palettes

    # setters
    @validate_call
    def set_min_trans_pct(self, tpct: float):
        self.MIN_TRANS_PCT = tpct