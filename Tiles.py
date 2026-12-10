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

class Tiles:
    MAX_TRANS_PCT: float
    recursive: bool
    default_method: PaletteMethod

    palettes: dict[PaletteMethod, PaletteDict]

    @validate_call
    def __init__(self, default_method: PaletteMethod = "median", *, recursive: bool = True, max_trans_pct: Annotated[float, Field(gt=0)] = 50.0) -> None:
        self.set_max_trans_pct(max_trans_pct)
        self.default_method = default_method
        self.recursive = recursive
        self.palettes = {}



    @validate_call
    def load_palette(self, source: PaletteInput, method: PaletteMethod = "median", *, overwrite: bool = True):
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
    def build_palette(self, image_dir: Path, method: tuple[PaletteMethod, ...] | Method = "median"):
        # if 'all', build palettes for all color "averaging" methods
        methods_to_run: tuple[PaletteMethod, ...]

        if method == "all":
            methods_to_run = get_args(PaletteMethod)
        elif isinstance(method, tuple):
            methods_to_run = method
        else:
            methods_to_run = (method,)

        for m in methods_to_run:
            pass
            # build the palette
            # steal code from old version

    @validate_call
    def export_palette(self, method: Method = "all"):
        """Exports tile palettes as a dictionary 

        { "method": { "R,G,B": "path/to/image" }}"""

        if method == "all": return self.palettes
        else: return {method: self.palettes[method]}

    # setters
    def set_max_trans_pct(self, tpct: float):
        self.MAX_TRANS_PCT = tpct