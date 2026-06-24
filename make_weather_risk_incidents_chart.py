import csv
import html
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_PATH = ROOT / "outputs" / "weather_risk_incidents_violations.svg"


def esc(value):
    return html.escape(str(value), quote=True)


def text(x, y, content, size=18, weight="400", color="#111827", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{esc(content)}</text>'
    )


def rect(x, y, w, h, fill="#ffffff", stroke="#d9dee7", radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def main():
    grouped = defaultdict(lambda: {"count": 0, "safety": 0.0, "violation": 0.0})
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        for row in csv.DictReader(f):
            level = row["weather_risk_level"]
            grouped[level]["count"] += 1
            grouped[level]["safety"] += float(row["safety_incident_count"])
            grouped[level]["violation"] += float(row["violation_count"])

    levels = ["Low", "Medium", "High"]
    data = []
    for level in levels:
        values = grouped[level]
        count = values["count"]
        data.append(
            {
                "level": level,
                "count": count,
                "avg_safety": values["safety"] / count,
                "avg_violation": values["violation"] / count,
            }
        )

    width, height = 1400, 880
    chart_x, chart_y, chart_w, chart_h = 120, 170, 850, 530
    y_max = 1.2

    def py(value):
        return chart_y + chart_h - value * chart_h / y_max

    def bar(x, value, color):
        y = py(value)
        h = chart_y + chart_h - y
        return f'<rect x="{x}" y="{y:.2f}" width="72" height="{h:.2f}" rx="8" fill="{color}"/>'

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:"Malgun Gothic","Apple SD Gothic Neo",Arial,sans-serif;}</style>',
        '<rect width="1400" height="880" fill="#f6f8fb"/>',
        text(700, 62, "기상위험도별 평균 사고·위반 건수 비교", 33, "700", "#111827", "middle"),
        text(700, 100, "weather_risk_level 기준 | safety_incident_count와 violation_count 평균", 18, "400", "#4b5563", "middle"),
        rect(60, 135, 970, 640),
        rect(1060, 135, 285, 640),
    ]

    # Grid and axes
    for tick in [0, 0.3, 0.6, 0.9, 1.2]:
        y = py(tick)
        svg.append(f'<line x1="{chart_x}" y1="{y:.2f}" x2="{chart_x + chart_w}" y2="{y:.2f}" stroke="#e5e9f0"/>')
        svg.append(text(chart_x - 18, y + 5, f"{tick:.1f}", 14, "400", "#6b7280", "end"))
    svg.append(f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')
    svg.append(f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')
    svg.append(text(42, chart_y + chart_h / 2, "평균 건수", 17, "700", "#374151", "middle"))

    safety_color = "#c75f4a"
    violation_color = "#496a81"
    group_centers = [255, 545, 835]
    safety_points = []
    violation_points = []

    for item, center in zip(data, group_centers):
        safety_x = center - 82
        violation_x = center + 10
        svg.append(bar(safety_x, item["avg_safety"], safety_color))
        svg.append(bar(violation_x, item["avg_violation"], violation_color))
        safety_points.append((safety_x + 36, py(item["avg_safety"])))
        violation_points.append((violation_x + 36, py(item["avg_violation"])))
        svg.append(text(safety_x + 36, py(item["avg_safety"]) - 12, f"{item['avg_safety']:.3f}", 15, "700", safety_color, "middle"))
        svg.append(text(violation_x + 36, py(item["avg_violation"]) - 12, f"{item['avg_violation']:.3f}", 15, "700", violation_color, "middle"))
        svg.append(text(center, chart_y + chart_h + 38, item["level"], 20, "700", "#111827", "middle"))
        svg.append(text(center, chart_y + chart_h + 66, f"{item['count']}건", 14, "400", "#6b7280", "middle"))

    for points, color in [(safety_points, safety_color), (violation_points, violation_color)]:
        point_str = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        svg.append(f'<polyline points="{point_str}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>')
        for x, y in points:
            svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5" fill="#ffffff" stroke="{color}" stroke-width="3"/>')

    # Legend
    svg.append(f'<rect x="640" y="158" width="20" height="20" rx="4" fill="{safety_color}"/>')
    svg.append(text(670, 174, "평균 안전사고 건수", 15, "700", "#111827"))
    svg.append(f'<rect x="805" y="158" width="20" height="20" rx="4" fill="{violation_color}"/>')
    svg.append(text(835, 174, "평균 위반건수", 15, "700", "#111827"))

    # Side summary
    svg.append(text(1095, 190, "요약 표", 24, "700"))
    svg.append(text(1095, 235, "위험도", 14, "700", "#6b7280"))
    svg.append(text(1204, 235, "사고", 14, "700", "#6b7280", "end"))
    svg.append(text(1310, 235, "위반", 14, "700", "#6b7280", "end"))
    y = 280
    for idx, item in enumerate(data):
        if idx % 2 == 0:
            svg.append(f'<rect x="1088" y="{y - 28}" width="230" height="44" rx="7" fill="#f1f4f8" stroke="none"/>')
        svg.append(text(1098, y, item["level"], 18, "700"))
        svg.append(text(1204, y, f"{item['avg_safety']:.3f}", 17, "400", "#111827", "end"))
        svg.append(text(1310, y, f"{item['avg_violation']:.3f}", 17, "400", "#111827", "end"))
        y += 54

    svg.append(text(1095, 505, "해석", 24, "700"))
    notes = [
        "안전사고 평균은",
        "Low → Medium → High",
        "순서로 증가합니다.",
        "",
        "위반건수 평균도 같은 방향으로",
        "완만하게 증가합니다.",
        "",
        "따라서 이 데이터에서는",
        "기상위험도가 높을수록",
        "사고가 증가하는 경향이 있습니다.",
    ]
    y = 545
    for note in notes:
        if note:
            weight = "700" if "증가" in note or "경향" in note else "400"
            svg.append(text(1095, y, note, 16, weight, "#4b5563"))
        y += 25

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    print(OUT_PATH)
    print("weather_risk_level,count,avg_safety_incident_count,avg_violation_count")
    for item in data:
        print(f"{item['level']},{item['count']},{item['avg_safety']:.3f},{item['avg_violation']:.3f}")


if __name__ == "__main__":
    main()
