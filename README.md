# Photile

Photile turns a photo into a mosaic of other photos.

### About Photile (_formerly [Blockify](https://github.com/chasecrampton/blockify)_)

Photile started as a challenge for myself trying to port my old project, [Blockify](https://github.com/chasecrampton/blockify), to Python in under an hour.
That hour turned into two, and then four, but I did it, and more efficiently than its old JavaScript counterpart.
While it has many benefits, I believe vibecoding takes the fun out of programming and so this project gave me a chance to find enjoyment in programming again.
The original Python port can still be seen on the [`/blockify`](https://github.com/chasecrampton/photile/tree/blockify) branch of this repository.
Now, Photile doesn't just replace pixels with Minecraft blocks, but rather any images of your choosing.

### AI's Fingerprint

The goal of this project was to program the entire project without AI's help.
I did that, with an asterick.
I didn't have AI write any of my code for me, but I did have it help me make design and functionality chioces.
I personally believe that's what AI is here for: create *with* us, not *for* us.

## TODO

- restructure `Tiles`
    - `get_palette()`
        - write it
    - `build_palette()`
        - bugs:
            - add an `overwrite` option to `build_palette()`
                - replace selected palettes when rebuilding to remove outdated colors and tiles that no longer meet filtering criteria
                - allow existing palettes to be extended when adding new tile collections
            - build palettes in temporary dictionaries before updating instance state
        - general methodology to be efficient and clean
            1. Determine which methods to run.
            2. Initialize their palette dictionaries.
            3. Calculate the alpha threshold and mask lookup table once.
            4. Iterate through the images.
            5. Check overall opacity if min_tile_opacity > 0.
            6. Create the pixel mask and skip images with no qualifying pixels.
            7. Calculate the requested color statistics using a shared ImageStat instance.
            8. Populate the palettes.
    - `load_palette()`
        - reolve image paths when loading dictionaries
- handle differently sized images (`Tiles`)
    - resize all images to be a certain size?
    - tile images based on image size/ratio
- write `Photile.render()`
  - option to fill background with "average" color
