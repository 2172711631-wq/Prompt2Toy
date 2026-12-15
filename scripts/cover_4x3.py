"""Center an RGB/RGBA render on a transparent 4:3 PNG, at its original scale."""

import argparse
from pathlib import Path

from PIL import Image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--size",
        type=int,
        nargs=2,
        metavar=("WIDTH", "HEIGHT"),
        help="Set an exact 4:3 canvas size. Default: smallest that fits.",
    )
    args = parser.parse_args()
    if args.output.suffix.lower() != ".png":
        parser.error("The output filename must end in .png")
    if not args.input.is_file():
        parser.error("Input file does not exist")
    if args.output.exists() and args.output.samefile(args.input):
        parser.error("Choose an output file different from the input")

    with Image.open(args.input) as source:
        if source.mode not in ("1", "L", "LA", "P", "RGB", "RGBA"):
            parser.error(f"Unsupported render mode: {source.mode}")
        unit = max((source.width + 3) // 4, (source.height + 2) // 3)
        width, height = args.size or (4 * unit, 3 * unit)
        if 3 * width != 4 * height or width < source.width or height < source.height:
            parser.error("Canvas must be exactly 4:3 and contain the whole image")
        position = ((width - source.width) // 2, (height - source.height) // 2)
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        canvas.paste(source.convert("RGBA"), position)
        metadata = {
            key: source.info[key]
            for key in ("icc_profile", "dpi")
            if key in source.info
        }
        canvas.save(args.output, **metadata)
    print(f"{width} x {height} PNG, source offset {position}: {args.output}")


if __name__ == "__main__":
    main()
