#!/usr/bin/env python3
"""Draw SVG timing charts from a benchmark results.json."""
import argparse
import json
import math
from html import escape
from pathlib import Path

CHARTS = {
    **{
        workload: (f"update() для объекта {kind}", ("Node / V8", "Bun / JavaScriptCore", "clang -O3",
            "clang -O3 + host CPU", "clang -O3 + LTO", f"clang -O3 + LTO + PGO ({workload})",
            "clang -O3 + LTO direct", "Node / V8 without inlining"))
        for workload, kind in (("mono-a", "A"), ("mono-b", "B"), ("mono-c", "C"))
    },
    "poly8": ("update() для восьми типов", ("Node / V8", "Bun / JavaScriptCore", "clang -O3",
        "clang -O3 + host CPU", "clang -O3 + LTO", "clang -O3 + LTO + PGO (poly8)",
        "clang -O3 + LTO direct")),
    "recipe": ("Правило из восьми операций", ("Node / V8", "Bun / JavaScriptCore",
        "clang -O3 recipe interpreter", "clang -O3 + LTO recipe interpreter",
        "clang -O3 native recipe", "clang -O3 + host CPU native recipe")),
}
LABELS = {
    "Node / V8": "Node.js · V8",
    "Node / V8 without inlining": "V8 · инлайнинг выключен",
    "Bun / JavaScriptCore": "Bun · JavaScriptCore",
    "clang -O3": "Clang · -O3",
    "clang -O3 + host CPU": "Clang · -O3 + настройки CPU",
    "clang -O3 + LTO": "Clang · -O3 + LTO",
    "clang -O3 + LTO direct": "Clang · прямой вызов + LTO",
    **{f"clang -O3 + LTO + PGO ({kind})": "Clang · -O3 + LTO + PGO"
       for kind in ("mono-a", "mono-b", "mono-c", "poly8")},
    "clang -O3 recipe interpreter": "Clang · интерпретатор -O3",
    "clang -O3 + LTO recipe interpreter": "Clang · интерпретатор -O3 + LTO",
    "clang -O3 native recipe": "Clang · готовое правило -O3",
    "clang -O3 + host CPU native recipe": "Clang · готовое правило + настройки CPU",
}


def color(variant):
    if variant == "Node / V8":
        return "#F6D85B"
    if variant == "Bun / JavaScriptCore":
        return "#F0A9BF"
    if variant.startswith("clang"):
        return "#79B4FF"
    if variant.startswith("gcc"):
        return "#78D7BA"
    return "#8994AE"


def plot(path, rows, title, cpu, unit):
    canvas_width, x, graph_width = 1120, 445, 538
    top, step = 151, 52
    height = top + len(rows) * step + 70
    ceiling = max(row["q3_ns"] for row in rows) * 1.08
    power = 10 ** math.floor(math.log10(ceiling / 4))
    tick = next(scale * power for scale in (1, 2, 2.5, 5, 10) if scale * power >= ceiling / 5)
    limit = math.ceil(ceiling / tick) * tick

    def position(value):
        return x + graph_width * value / limit

    def svg_text(px, py, value, size=19, fill="#E9EBF4", weight=400, anchor="start"):
        return (f'<text x="{px}" y="{py}" fill="{fill}" font-size="{size}" '
                f'font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>')

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{canvas_width}" height="{height}" '
        f'viewBox="0 0 {canvas_width} {height}" role="img" aria-labelledby="heading">',
        f'<title id="heading">{escape(title)}</title>',
        f'<rect width="{canvas_width}" height="{height}" fill="#101321"/>',
        '<g font-family="Inter, Arial, sans-serif">',
        svg_text(36, 57, title, 34, "#FFFFFF", 700),
        svg_text(36, 96, f"{cpu} · {rows[0]['n']} замеров на вариант · меньше — быстрее", 18, "#A9B4CF"),
    ]
    axis = top + len(rows) * step
    for i in range(round(limit / tick) + 1):
        value = tick * i
        px = position(value)
        parts.append(f'<path d="M {px} {top - 20} V {axis}" stroke="#30384B"/>')
        parts.append(svg_text(px, axis + 24, f"{value:g}", 17, "#A9B4CF", anchor="middle"))
    parts.append(svg_text(canvas_width - 35, axis + 48, unit, 16, "#A9B4CF", anchor="end"))

    for i, row in enumerate(rows):
        y = top + i * step + 8
        name = row["variant"]
        label = "Node.js · сгенерированная функция" if unit == "нс на правило" and name == "Node / V8" else LABELS.get(name, name)
        end = position(row["median_ns"])
        low, high = position(row["q1_ns"]), position(row["q3_ns"])
        parts.append(svg_text(36, y + 6, label, 19, "#E9EBF4", 600 if name == "Node / V8" else 400))
        parts.append(f'<rect x="{x}" y="{y - 11}" width="{end - x}" height="22" rx="3" fill="{color(name)}"/>')
        parts.append(f'<path d="M {low} {y} H {high} M {low} {y-5} v 10 M {high} {y-5} v 10" '
                     'stroke="#FFFFFF" stroke-width="1.5"/>')
        parts.append(svg_text(canvas_width - 35, y + 6, f'{row["median_ns"]:.2f}'.replace(".", ","),
                              19, "#FFFFFF", 650, "end"))
    parts.extend(("</g>", "</svg>"))
    path.write_text("\n".join(parts) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    data = json.loads(args.results.read_text())
    for workload, (title, names) in CHARTS.items():
        rows = [r for r in data["summary"] if r["workload"] == workload and
                (r["variant"] in names or r["variant"].startswith("gcc") and r["variant"][3:] in
                 {name[5:] for name in names if name.startswith("clang")})]
        if rows:
            unit = "нс на правило" if workload == "recipe" else "нс на вызов update()"
            plot(args.results.with_name(f"{workload}.svg"), rows, title, data["metadata"]["cpu"], unit)


if __name__ == "__main__":
    main()
