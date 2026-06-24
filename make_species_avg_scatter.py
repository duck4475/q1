import csv
import html
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_PATH = ROOT / "outputs" / "species_avg_catch_export_scatter.svg"


def esc(value):
    return html.escape(str(value), quote=True)


def fmt(value, decimals=0):
    return f"{value:,.{decimals}f}"


def text(x, y, content, size=18, weight="400", color="#111827", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{esc(content)}</text>'
    )


def rect(x, y, w, h, fill="#ffffff", stroke="#d9dee7", radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def main():
    grouped = defaultdict(lambda: {"count": 0, "catch": 0.0, "export": 0.0})
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        for row in csv.DictReader(f):
            species = row["species_ko"]
            grouped[species]["count"] += 1
            grouped[species]["catch"] += float(row["catch_tons"])
            grouped[species]["export"] += float(row["export_value_usd"])

    data = []
    for species, values in grouped.items():
        count = values["count"]
        data.append(
            {
                "species": species,
                "count": count,
                "avg_catch": values["catch"] / count,
                "avg_export": values["export"] / count,
            }
        )
    data.sort(key=lambda item: item["avg_catch"], reverse=True)

    avg_catch_all = sum(item["avg_catch"] * item["count"] for item in data) / sum(item["count"] for item in data)
    avg_export_all = sum(item["avg_export"] * item["count"] for item in data) / sum(item["count"] for item in data)

    width, height = 1500, 980
    chart_x, chart_y, chart_w, chart_h = 110, 180, 880, 620
    x_min, x_max = 1.0, 5.3
    y_min, y_max = 1000, 9500

    def px(value):
        return chart_x + (value - x_min) * chart_w / (x_max - x_min)

    def py(value):
        return chart_y + chart_h - (value - y_min) * chart_h / (y_max - y_min)

    colors = {
        "해조류": "#c75f4a",
        "연어": "#2f6f73",
        "참치": "#496a81",
        "명태": "#7c9a92",
        "고등어": "#c7a76c",
        "오징어": "#6d5f8f",
        "새우": "#d28b3c",
        "게": "#b5655e",
    }

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:"Malgun Gothic","Apple SD Gothic Neo",Arial,sans-serif;}</style>',
        '<rect width="1500" height="980" fill="#f6f8fb"/>',
        text(750, 62, "어종별 평균 어획량과 평균 수출액", 34, "700", "#111827", "middle"),
        text(750, 100, "x축: 평균 catch_tons | y축: 평균 export_value_usd | 점 크기: 데이터 건수", 18, "400", "#4b5563", "middle"),
        rect(55, 135, 980, 745),
        rect(1070, 135, 370, 745),
    ]

    # Grid
    for tick in [1000, 3000, 5000, 7000, 9000]:
        y = py(tick)
        svg.append(f'<line x1="{chart_x}" y1="{y:.2f}" x2="{chart_x + chart_w}" y2="{y:.2f}" stroke="#e5e9f0"/>')
        svg.append(text(chart_x - 16, y + 5, f"${tick//1000}k", 14, "400", "#6b7280", "end"))
    for tick in [1, 2, 3, 4, 5]:
        x = px(tick)
        svg.append(f'<line x1="{x:.2f}" y1="{chart_y}" x2="{x:.2f}" y2="{chart_y + chart_h}" stroke="#eef1f5"/>')
        svg.append(text(x, chart_y + chart_h + 32, f"{tick}", 14, "400", "#6b7280", "middle"))

    # Overall average guide lines
    avg_x = px(avg_catch_all)
    avg_y = py(avg_export_all)
    svg.append(f'<line x1="{avg_x:.2f}" y1="{chart_y}" x2="{avg_x:.2f}" y2="{chart_y + chart_h}" stroke="#9ca3af" stroke-dasharray="7 7"/>')
    svg.append(f'<line x1="{chart_x}" y1="{avg_y:.2f}" x2="{chart_x + chart_w}" y2="{avg_y:.2f}" stroke="#9ca3af" stroke-dasharray="7 7"/>')
    svg.append(text(avg_x + 8, chart_y + 18, f"전체 평균 어획량 {avg_catch_all:.2f}", 13, "700", "#6b7280"))
    svg.append(text(chart_x + chart_w - 8, avg_y - 10, f"전체 평균 수출액 ${fmt(avg_export_all)}", 13, "700", "#6b7280", "end"))

    # Axes
    svg.append(f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')
    svg.append(f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')
    svg.append(text(chart_x + chart_w / 2, 858, "평균 어획량 (catch_tons)", 17, "700", "#374151", "middle"))
    svg.append(
        f'<text x="34" y="{chart_y + chart_h / 2}" font-size="17" font-weight="700" fill="#374151" '
        f'text-anchor="middle" transform="rotate(-90 34 {chart_y + chart_h / 2})">평균 수출액 (export_value_usd)</text>'
    )

    # Points
    label_offsets = {
        "해조류": (58, 2),
        "연어": (46, -16),
        "참치": (42, 4),
        "명태": (43, 20),
        "고등어": (50, 0),
        "오징어": (52, 0),
        "새우": (44, -14),
        "게": (35, 24),
    }
    for item in data:
        x = px(item["avg_catch"])
        y = py(item["avg_export"])
        radius = 11 + item["count"] * 0.32
        color = colors.get(item["species"], "#496a81")
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{color}" fill-opacity="0.86" stroke="#ffffff" stroke-width="3"/>')
        dx, dy = label_offsets.get(item["species"], (35, 0))
        svg.append(text(x + dx, y + dy, item["species"], 17, "700", "#111827"))
        svg.append(text(x + dx, y + dy + 23, f"{item['avg_catch']:.2f}t / ${fmt(item['avg_export'])}", 13, "400", "#4b5563"))

    # Side table
    svg.append(text(1105, 185, "어종별 평균 표", 24, "700"))
    svg.append(text(1105, 225, "어종", 14, "700", "#6b7280"))
    svg.append(text(1210, 225, "어획량", 14, "700", "#6b7280", "end"))
    svg.append(text(1365, 225, "수출액", 14, "700", "#6b7280", "end"))
    y = 265
    for idx, item in enumerate(data):
        if idx % 2 == 0:
            svg.append(f'<rect x="1095" y="{y - 25}" width="310" height="42" rx="7" fill="#f1f4f8" stroke="none"/>')
        svg.append(text(1110, y, item["species"], 17, "700", colors.get(item["species"], "#111827")))
        svg.append(text(1210, y, f"{item['avg_catch']:.2f}", 16, "400", "#111827", "end"))
        svg.append(text(1365, y, f"${fmt(item['avg_export'])}", 16, "400", "#111827", "end"))
        y += 47

    svg.append(text(1105, 690, "해석", 24, "700"))
    notes = [
        "해조류는 평균 어획량이 가장 높지만",
        "평균 수출액은 가장 낮은 축에 있어",
        "물량 대비 수출 가치가 낮은 후보입니다.",
        "",
        "연어와 참치는 어획량과 수출액이",
        "둘 다 높아 고부가가치 어종에 가깝습니다.",
    ]
    y = 730
    for note in notes:
        if note:
            svg.append(text(1105, y, note, 16, "400", "#4b5563"))
        y += 25

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    print(OUT_PATH)
    print("species_ko,count,avg_catch_tons,avg_export_value_usd")
    for item in data:
        print(f"{item['species']},{item['count']},{item['avg_catch']:.2f},{item['avg_export']:.0f}")


if __name__ == "__main__":
    main()
