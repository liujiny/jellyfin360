"""Build the shared alpha-only UI atlas from an installed CJK font.

Requires Pillow and fonttools. Pass a font file with a Unicode cmap.
"""
import argparse
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    font = ImageFont.truetype(str(args.font), 14, index=0)
    with TTFont(args.font, fontNumber=0) as source:
        cmap = source.getBestCmap()
    ranges = ((0x3000, 0x30FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF),
              (0xF900, 0xFAFF), (0xFF00, 0xFFEF))
    chars = [ord("?")] + [cp for lo, hi in ranges for cp in range(lo, hi + 1)
                         if cp in cmap]
    cell, width = 16, 2048
    columns = width // cell
    rows = (len(chars) + columns - 1) // columns
    height = 1 << (rows * cell - 1).bit_length()
    if height > 4096:
        raise ValueError("Atlas exceeds 4096 rows")
    atlas = Image.new("L", (width, height))
    translator = [0] * (chars[-1] + 1)
    glyphs = bytearray()
    for index, cp in enumerate(chars):
        glyph = Image.new("L", (cell, cell))
        c = chr(cp)
        left, top, right, bottom = font.getbbox(c)
        ImageDraw.Draw(glyph).text(((cell - (right - left)) // 2 - left,
                                    max(-top, min(-1, cell - bottom))),
                                   c, font=font, fill=255)
        x, y = (index % columns) * cell, (index // columns) * cell
        atlas.paste(glyph, (x, y))
        translator[cp] = index
        glyphs.extend(struct.pack(">5H", x, y, cell, 0, cell))
    args.output.write_bytes(struct.pack(">4sI6H", b"M3FN", 2, cell, cell,
                                        width, height, len(translator) - 1, len(chars))
                            + struct.pack(f">{len(translator)}H", *translator)
                            + glyphs + atlas.tobytes())
    print(f"{len(chars)} glyphs, {width}x{height} alpha atlas")


if __name__ == "__main__":
    main()
