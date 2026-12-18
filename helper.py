from pathlib import Path

from typing import Literal, Annotated, TypeIs, get_args, Any
from pydantic import TypeAdapter, Field
from collections.abc import Mapping

#? TYPE CHECKING
Percentage = Annotated[float, Field(ge=0, le=1)]
ColorComponent = Annotated[int, Field(ge=0, le=255)]
RGB = tuple[ColorComponent, ColorComponent, ColorComponent]

PaletteMethod = Literal["median", "mean", "rms"]
Method = PaletteMethod | Literal["all"]
PaletteDict = dict[RGB, Path]
PaletteInput = Path | str | dict[PaletteMethod, PaletteDict] | PaletteDict
JsonPaletteDict = dict[str, str]

#? HELPER FUNCTIONS
palette_validator = TypeAdapter(dict[PaletteMethod, JsonPaletteDict] | JsonPaletteDict)
rgb_validator = TypeAdapter(RGB)

def _is_nested_dict(
    d: Mapping[Any, object],
) -> TypeIs[Mapping[Any, Mapping[Any, object]]]:
    return all(isinstance(v, Mapping) for v in d.values())

def _get_methods_from_param(method: tuple[PaletteMethod, ...] | Method) -> tuple[PaletteMethod, ...]:
        methods_to_run: tuple[PaletteMethod, ...]

        if method == "all":
            methods_to_run = get_args(PaletteMethod)
        elif isinstance(method, tuple):
            methods_to_run = method
        else:
            methods_to_run = (method,)

        return methods_to_run