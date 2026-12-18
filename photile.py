from PIL import Image
from pathlib import Path

from typing import Literal
from pydantic import validate_call

from helper import Percentage, PaletteMethod

from Tiles import Tiles as TilesClass

class Photile:
    tiles: TilesClass

    _color_cache = {}
    _block_cache = {}

    def __init__(self, tiles: TilesClass) -> None:
        self.tiles = tiles

    @validate_call(config={"arbitrary_types_allowed": True})
    def render(
            self,
            source: Image.Image | Path,
            method: PaletteMethod = "median",
            *,
            tile_background: Literal["preserve", "average"] = "preserve",
            min_source_opacity: Percentage = 0.1
        ) -> Image.Image:
        """Render a source image using the tile palette.

        Args:
            source: The source image or its file path.
            method: The method used to match source colors to tiles.
            tile_background: Preserve tile transparency or fill transparent
                areas with the tile's average color.
            min_source_opacity: Minimum source pixel opacity required to place a tile.

        Returns:
            The rendered image.
        """
        ...