"""Generate conceptual README artwork, independently of the modelling pipeline.

Requires Pillow for the GIF. Fonts are resolved on macOS, Linux, or Windows;
Pillow's bundled font is the final fallback. No network resources are used.
"""

from html import escape
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs" / "assets"
WIDTH = 1200
BACKGROUND = "#0b1c24"
INK = "#edf4ed"
MUTED = "#a4b9b8"
MINT = "#a9dfbf"
COPPER = "#e5b585"
STAGES = (
    ("CURATE", "Occurrence records"),
    ("ALIGN", "Climate + DEM + NDVI"),
    ("MODEL", "MaxEnt"),
    ("EVALUATE", "Validation + diagnostics"),
    ("INTERPRET", "Maps + ecology"),
)


def text_svg(x, y, value, size=16, fill=INK, extra=""):
    return (
        f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" '
        f'font-size="{size}" fill="{fill}" {extra}>{escape(value)}</text>'
    )


def svg_document(height, title, description, body, definitions=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{height}" viewBox="0 0 {WIDTH} {height}" '
        'role="img" aria-labelledby="title desc">\n'
        f'<title id="title">{escape(title)}</title>\n'
        f'<desc id="desc">{escape(description)}</desc>\n'
        f'<defs>{definitions}</defs>\n'
        f'<rect width="{WIDTH}" height="{height}" rx="20" fill="{BACKGROUND}"/>\n'
        + "\n".join(body)
        + "\n</svg>\n"
    )


def make_banner():
    definitions = '<clipPath id="art"><rect x="755" y="32" width="410" height="345" rx="18"/></clipPath>'
    body = [
        '<rect x="755" y="32" width="410" height="345" rx="18" fill="#102c2b"/>',
        '<g clip-path="url(#art)">',
    ]
    for x in range(775, 1180, 32):
        for y in range(48, 375, 32):
            body.append(f'<circle cx="{x}" cy="{y}" r="1" fill="#6d9c8d" opacity=".23"/>')
    for ring in range(13):
        points = []
        for step in range(121):
            angle = step * 2 * pi / 120
            radius = 28 + ring * 15 + 8 * sin(3 * angle + ring * .17) + 5 * cos(5 * angle)
            x = 966 + radius * cos(angle) * 1.08
            y = 207 + radius * sin(angle) * .81
            points.append(f"{x:.2f},{y:.2f}")
        body.append(
            f'<polyline points="{" ".join(points)}" fill="none" '
            f'stroke="#7bb99f" stroke-width="1" opacity="{.30 if ring % 3 == 0 else .14}"/>'
        )
    body.append('</g>')
    body += [
        '<path d="M952 307 C960 263 949 214 983 142 M961 257 L923 226 M961 230 L1008 202 M966 194 L936 171" '
        'fill="none" stroke="#a9dfbf" stroke-width="3" stroke-linecap="round"/>',
        '<path d="M959 256 Q895 257 900 214 Q944 216 959 256Z" fill="#78b99a"/>',
        '<path d="M962 231 Q1005 182 1041 191 Q1025 230 962 231Z" fill="#a9dfbf"/>',
        '<path d="M967 196 Q921 203 916 157 Q952 158 967 196Z" fill="#9ad0b0"/>',
        '<path d="M977 165 Q1008 139 1019 151 Q1008 175 977 165Z" fill="#78b99a"/>',
        '<path d="M908 221 L953 251 M971 224 L1032 197 M923 164 L963 191" '
        'fill="none" stroke="#183f37" opacity=".6" stroke-width="1.2"/>',
    ]
    for cx, cy, radius in [(980, 133, 15), (956, 141, 12), (1001, 144, 13)]:
        for petal in range(9):
            angle = petal * 2 * pi / 9
            px, py = cx + radius * cos(angle) * .65, cy + radius * sin(angle) * .65
            body.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="#efe9df" opacity=".86"/>')
        body.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="{COPPER}"/>')
    for x, y in [(812, 244), (1077, 112), (1111, 285), (857, 128)]:
        body += [
            f'<circle cx="{x}" cy="{y}" r="9" fill="none" stroke="{COPPER}" opacity=".45"/>',
            f'<circle cx="{x}" cy="{y}" r="3" fill="{COPPER}"/>',
        ]
    body += [
        text_svg(57, 59, "CHROMOLAENA / INDIA", 13, MINT, 'letter-spacing="3"'),
        text_svg(57, 136, "Mapping the", 62, INK, 'font-weight="700"'),
        text_svg(57, 206, "invasion frontier.", 62, INK, 'font-weight="700"'),
        text_svg(60, 254, "Chromolaena odorata", 25, MINT, 'font-style="italic"'),
        text_svg(60, 286, "From occurrence records to environmental suitability.", 18, MUTED),
    ]
    for x, label, pill_width in [(58, "MAXENT", 103), (172, "GIS", 65), (248, "REMOTE SENSING", 187)]:
        body.append(f'<rect x="{x}" y="310" width="{pill_width}" height="30" rx="15" fill="#18332e" stroke="#35594d"/>')
        body.append(text_svg(x + 15, 330, label, 12, MINT, 'letter-spacing="1"'))
    body += [
        text_svg(779, 354, "BOTANICAL + TOPOGRAPHIC STUDY / SCHEMATIC", 10, MUTED, 'letter-spacing="1"'),
        '<path d="M58 375 H1142" stroke="#30454c"/>',
        text_svg(59, 413, "01 / CLIMATE", 13, MINT, 'letter-spacing="1.7"'),
        text_svg(340, 413, "02 / TERRAIN", 13, MINT, 'letter-spacing="1.7"'),
        text_svg(625, 413, "03 / VEGETATION", 13, MINT, 'letter-spacing="1.7"'),
        text_svg(938, 413, "RESEARCH IN PROGRESS", 11, COPPER, 'letter-spacing="1.2"'),
    ]
    return svg_document(
        450, "Mapping the invasion frontier",
        "Chromolaena odorata in India. Climate, terrain and vegetation inform a planned MaxEnt workflow. "
        "Decorative botanical illustration and contour lines; no geographic or model results are shown.",
        body, definitions,
    )


def make_workflow_svg():
    body = [
        text_svg(40, 34, "FROM RECORDS TO RESEARCH", 12, MUTED, 'letter-spacing="2"'),
        text_svg(1160, 34, "PLANNED WORKFLOW", 11, COPPER, 'text-anchor="end" letter-spacing="1.4"'),
        '<path d="M112 87 H1088" fill="none" stroke="#35544e" stroke-width="2"/>',
    ]
    for index, (label, detail) in enumerate(STAGES):
        x = 112 + index * 244
        body += [
            f'<circle cx="{x}" cy="87" r="22" fill="#18332e" stroke="{MINT}" stroke-width="1.5"/>',
            text_svg(x, 92, f"{index + 1:02}", 14, MINT, 'text-anchor="middle"'),
            text_svg(x, 136, label, 16, INK, 'text-anchor="middle" font-weight="700" letter-spacing="1"'),
            text_svg(x, 163, detail, 13, MUTED, 'text-anchor="middle"'),
        ]
    return svg_document(198, "Planned modelling workflow", "Curate occurrences, align layers, model with MaxEnt, evaluate, and interpret.", body)


def font(size, bold=False):
    candidates = (
        Path("/System/Library/Fonts/Supplemental") / ("Arial Bold.ttf" if bold else "Arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu") / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation2") / ("LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"),
        Path("C:/Windows/Fonts") / ("arialbd.ttf" if bold else "arial.ttf"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default(size=size)


def make_workflow_gif():
    scale = 2
    def box(values):
        return tuple(round(value * scale) for value in values)

    fonts = {size: font(size * scale) for size in (11, 12, 13, 14)}
    label_font = font(16 * scale, bold=True)
    frames = []
    for frame in range(60):
        picture = Image.new("RGB", (WIDTH * scale, 198 * scale), BACKGROUND)
        draw = ImageDraw.Draw(picture)
        draw.text(box((40, 20)), "FROM RECORDS TO RESEARCH", font=fonts[12], fill=MUTED)
        draw.text(box((1160, 20)), "PLANNED WORKFLOW", font=fonts[11], fill=COPPER, anchor="ra")
        draw.line(box((112, 87, 1088, 87)), fill="#35544e", width=2 * scale)
        progress = (frame / 60) * 5
        active = int(progress)
        for index, (label, detail) in enumerate(STAGES):
            x = 112 + index * 244
            if index == active:
                pulse = sin((progress - active) * pi)
                radius = 26 + 5 * pulse
                draw.ellipse(box((x-radius, 87-radius, x+radius, 87+radius)), outline="#5b927a", width=scale)
            fill = MINT if index == active else "#18332e"
            ink = BACKGROUND if index == active else MINT
            draw.ellipse(box((x-22, 65, x+22, 109)), fill=fill, outline=MINT, width=scale)
            draw.text(box((x, 87)), f"{index + 1:02}", font=fonts[14], fill=ink, anchor="mm")
            draw.text(box((x, 131)), label, font=label_font, fill=INK, anchor="mm")
            draw.text(box((x, 158)), detail, font=fonts[13], fill=MUTED, anchor="mm")
        if active < 4:
            marker = 112 + active * 244 + (progress - active) * 244
            draw.ellipse(box((marker-3, 84, marker+3, 90)), fill=COPPER)
        frames.append(picture.resize((WIDTH, 198), Image.Resampling.LANCZOS))
    # Share a palette across frames to prevent text and background colour flicker.
    palette = frames[0].quantize(colors=128)
    frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
    frames[0].save(
        ASSETS / "workflow.gif", save_all=True, append_images=frames[1:],
        duration=100, loop=0, optimize=True, disposal=1,
    )


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "frontier-banner.svg").write_text(make_banner(), encoding="utf-8")
    (ASSETS / "workflow.svg").write_text(make_workflow_svg(), encoding="utf-8")
    make_workflow_gif()
    for path in sorted(ASSETS.iterdir()):
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
