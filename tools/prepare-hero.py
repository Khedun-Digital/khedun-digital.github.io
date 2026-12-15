"""Crop the facial sheet and export reviewed, transparent portrait edits for the site."""
import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ASSETS = Path(__file__).resolve().parents[1] / "src/assets"
CROPS = {
    "left-profile": (617, 3, 920, 273),
    "right-three-quarter": (925, 4, 1226, 273),
}


def crop_sheet(path, output):
    sheet = Image.open(path).convert("RGB")
    if sheet.size != (1536, 614):
        raise ValueError("Expected the supplied 1536 × 614 portrait sheet.")
    output.mkdir(parents=True, exist_ok=True)
    for name, box in CROPS.items():
        sheet.crop(box).save(output / f"{name}.png")


def framed_cutout(path, bounds, size):
    source = Image.open(path).convert("RGBA")
    x0, y0, x1, y1 = bounds
    if x1 > source.width or y1 > source.height:
        raise ValueError(f"Cutout dimensions do not match the reviewed edit: {path}")
    subject = source.crop((x0, y0, x1, y1))
    low_alpha_trim = [0 if opacity < 10 else opacity for opacity in range(256)]
    subject.putalpha(subject.getchannel("A").point(low_alpha_trim))
    if subject.getchannel("A").getextrema() != (0, 255):
        raise ValueError(f"Expected a fully transparent background: {path}")
    subject.thumbnail((size[0] - 12, size[1] - 12), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", size)
    canvas.paste(subject, ((canvas.width - subject.width) // 2, canvas.height - subject.height))
    return canvas


def monochrome(image):
    grey = ImageOps.grayscale(image)
    tint = ImageOps.colorize(grey, "#101719", "#eeece4", mid="#8a8c83")
    tint.putalpha(image.getchannel("A"))
    return tint


def export_assets(left, three_quarter):
    profile = framed_cutout(left, (190, 16, 1173, 1182), (864, 1008))
    mono = monochrome(profile)
    for tone, portrait in (("mono", mono), ("colour", profile)):
        portrait.save(ASSETS / f"portrait-left-{tone}.webp", quality=92, method=6)
        mobile = portrait.resize((432, 504), Image.Resampling.LANCZOS)
        mobile.save(ASSETS / f"portrait-left-{tone}-432.webp", quality=89, method=6)

    secondary = framed_cutout(three_quarter, (84, 3, 1106, 1186), (544, 632))
    monochrome(secondary).save(ASSETS / "portrait-three-quarter.webp", quality=91, method=6)

    card = Image.new("RGB", (1200, 630), "#111518")
    draw = ImageDraw.Draw(card)
    draw.ellipse((638, 70, 1149, 581), outline="#3d544e", width=2)
    social_profile = mono.resize((400, 467), Image.Resampling.LANCZOS)
    card.paste(social_profile, (730, 118), social_profile)
    sans = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    fixed = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
    draw.text((56, 74), "KBK  /  SOUTH AFRICA", font=ImageFont.truetype(fixed, 20), fill="#b0dbd0")
    draw.text((48, 158), "Kyle Bryce", font=ImageFont.truetype(sans, 110), fill="#f1f0e9")
    draw.text((48, 266), "Khedun", font=ImageFont.truetype(sans, 110), fill="#b0dbd0")
    draw.text((56, 452), "Doctor. Builder. Explorer.", font=ImageFont.truetype(sans, 30), fill="#f1f0e9")
    card.save(ASSETS / "social-card-portraits.jpg", quality=92, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="step", required=True)
    crop = command.add_parser("crop")
    crop.add_argument("sheet", type=Path)
    crop.add_argument("output", type=Path)
    export = command.add_parser("export")
    export.add_argument("left", type=Path)
    export.add_argument("three_quarter", type=Path)
    args = parser.parse_args()
    if args.step == "crop":
        crop_sheet(args.sheet, args.output)
    else:
        export_assets(args.left, args.three_quarter)


if __name__ == "__main__":
    main()
