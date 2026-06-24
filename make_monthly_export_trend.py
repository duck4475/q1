import csv
import html
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_PATH = ROOT / "outputs" / "monthly_export_trend_2024_2025.svg"


def esc(value):
    return html.escape(str(value), quote=True)


def fmt(value):
    return f"{value:,.0f}"


def text(x, y, content, size=18, weight="400", color="#111827", anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}">{esc(content)}</text>'
    )


def rect(x, y, w, h, fill="#ffffff", stroke="#d9dee7", radius=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>'


def main():
    monthly = defaultdict(float)
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        for row in csv.DictReader(f):
            monthly[(int(row["year"]), int(row["month"]))] += float(row["export_value_usd"])

    years = [2024, 2025]
    months = list(range(1, 13))
    series = {year: [monthly[(year, month)] for month in months] for year in years}
    all_values = [value for values in series.values() for value in values]
    y_min = 30000
    y_max = 80000

    width, height = 1500, 980
    chart_x, chart_y = 125, 170
    chart_w, chart_h = 1240, 520

    def px(month):
        return chart_x + (month - 1) * chart_w / 11

    def py(value):
        return chart_y + chart_h - (value - y_min) * chart_h / (y_max - y_min)

    colors = {2024: "#2f6f73", 2025: "#d28b3c"}
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:"Malgun Gothic","Apple SD Gothic Neo",Arial,sans-serif;}</style>',
        '<rect width="1500" height="980" fill="#f6f8fb"/>',
        text(750, 62, "월별 수출액 추이 비교", 34, "700", "#111827", "middle"),
        text(750, 100, "export_value_usd 월별 합계 | 2024년 vs 2025년", 18, "400", "#4b5563", "middle"),
        rect(60, 130, 1380, 620),
    ]

    # Grid and axes
    for tick in range(y_min, y_max + 1, 10000):
        y = py(tick)
        svg.append(f'<line x1="{chart_x}" y1="{y:.2f}" x2="{chart_x + chart_w}" y2="{y:.2f}" stroke="#e5e9f0"/>')
        svg.append(text(chart_x - 18, y + 5, f"${tick//1000}k", 14, "400", "#6b7280", "end"))
    svg.append(f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')
    svg.append(f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')

    for month in months:
        x = px(month)
        svg.append(f'<line x1="{x:.2f}" y1="{chart_y + chart_h}" x2="{x:.2f}" y2="{chart_y + chart_h + 8}" stroke="#9aa3af"/>')
        svg.append(text(x, chart_y + chart_h + 34, f"{month}월", 14, "400", "#4b5563", "middle"))

    # Lines
    for year in years:
        points = " ".join(f"{px(month):.2f},{py(value):.2f}" for month, value in zip(months, series[year]))
        svg.append(f'<polyline points="{points}" fill="none" stroke="{colors[year]}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')
        for month, value in zip(months, series[year]):
            x, y = px(month), py(value)
            svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="7" fill="#ffffff" stroke="{colors[year]}" stroke-width="4"/>')
            if month in [1, 6, 8, 12] or value == max(series[year]):
                dy = -16 if year == 2024 else 28
                svg.append(text(x, y + dy, f"${fmt(value)}", 13, "700", colors[year], "middle"))

    # Legend
    legend_y = 155
    svg.append(f'<line x1="1110" y1="{legend_y}" x2="1170" y2="{legend_y}" stroke="{colors[2024]}" stroke-width="5"/>')
    svg.append(f'<circle cx="1140" cy="{legend_y}" r="6" fill="#ffffff" stroke="{colors[2024]}" stroke-width="4"/>')
    svg.append(text(1185, legend_y + 5, "2024년", 17, "700", "#111827"))
    svg.append(f'<line x1="1260" y1="{legend_y}" x2="1320" y2="{legend_y}" stroke="{colors[2025]}" stroke-width="5"/>')
    svg.append(f'<circle cx="1290" cy="{legend_y}" r="6" fill="#ffffff" stroke="{colors[2025]}" stroke-width="4"/>')
    svg.append(text(1335, legend_y + 5, "2025년", 17, "700", "#111827"))

    # Summary cards
    total_2024 = sum(series[2024])
    total_2025 = sum(series[2025])
    diff = total_2025 - total_2024
    top_2024 = max(months, key=lambda m: series[2024][m - 1])
    top_2025 = max(months, key=lambda m: series[2025][m - 1])

    summary_y = 785
    card_w = 315
    cards = [
        ("2024 총 수출액", f"${fmt(total_2024)}", f"최고 {top_2024}월 ${fmt(series[2024][top_2024 - 1])}"),
        ("2025 총 수출액", f"${fmt(total_2025)}", f"최고 {top_2025}월 ${fmt(series[2025][top_2025 - 1])}"),
        ("연간 차이", f"${fmt(diff)}", "2025 - 2024"),
        ("전체 월평균", f"${fmt((total_2024 + total_2025) / 24)}", "24개월 기준"),
    ]
    for idx, (label, value, sub) in enumerate(cards):
        x = 60 + idx * (card_w + 40)
        svg.append(rect(x, summary_y, card_w, 120))
        svg.append(text(x + 24, summary_y + 38, label, 17, "700", "#4b5563"))
        svg.append(text(x + 24, summary_y + 76, value, 27, "700", "#111827"))
        svg.append(text(x + 24, summary_y + 103, sub, 14, "400", "#6b7280"))

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    print(OUT_PATH)
    print("year,month,export_value_usd_sum")
    for year in years:
        for month, value in zip(months, series[year]):
            print(f"{year},{month},{int(value)}")


if __name__ == "__main__":
    main()
