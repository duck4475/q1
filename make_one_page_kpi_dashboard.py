import csv
import html
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_PATH = ROOT / "outputs" / "one_page_kpi_dashboard.svg"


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
    rows = []
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        rows = list(csv.DictReader(f))

    total_catch = sum(float(row["catch_tons"]) for row in rows)
    total_export = sum(float(row["export_value_usd"]) for row in rows)
    avg_satisfaction = sum(float(row["public_satisfaction_score"]) for row in rows) / len(rows)
    total_safety = sum(int(row["safety_incident_count"]) for row in rows)

    port_landing = defaultdict(lambda: {"landing": 0.0, "count": 0})
    monthly_export = defaultdict(float)
    weather = defaultdict(lambda: {"count": 0, "safety": 0})

    for row in rows:
        port_landing[row["port_ko"]]["landing"] += float(row["landing_value_usd"])
        port_landing[row["port_ko"]]["count"] += 1
        monthly_export[(int(row["year"]), int(row["month"]))] += float(row["export_value_usd"])
        weather[row["weather_risk_level"]]["count"] += 1
        weather[row["weather_risk_level"]]["safety"] += int(row["safety_incident_count"])

    top_ports = sorted(port_landing.items(), key=lambda item: item[1]["landing"], reverse=True)[:5]
    weather_levels = ["Low", "Medium", "High"]
    weather_rows = [
        {
            "level": level,
            "count": weather[level]["count"],
            "total_safety": weather[level]["safety"],
            "avg_safety": weather[level]["safety"] / weather[level]["count"],
        }
        for level in weather_levels
    ]

    width, height = 1800, 1220
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:"Malgun Gothic","Apple SD Gothic Neo",Arial,sans-serif;}</style>',
        '<rect width="1800" height="1220" fill="#f5f7fb"/>',
        text(80, 70, "해양수산 데이터 KPI 대시보드", 38, "700", "#111827"),
        text(80, 108, f"총 {len(rows):,}건 | 2024-01-03 ~ 2025-12-28 | 기준 파일: ocean_fisheries_sample_300_cp949 (1).csv", 18, "400", "#5b6472"),
    ]

    # KPI cards
    kpi_cards = [
        ("총 어획량", f"{fmt(total_catch, 2)} tons", "#2f6f73"),
        ("총 수출액", f"${fmt(total_export)}", "#d28b3c"),
        ("평균 만족도", f"{avg_satisfaction:.2f}점", "#496a81"),
        ("총 안전사고 건수", f"{fmt(total_safety)}건", "#c75f4a"),
    ]
    card_w, card_h, gap = 390, 145, 30
    for idx, (label, value, color) in enumerate(kpi_cards):
        x = 80 + idx * (card_w + gap)
        y = 145
        svg.append(rect(x, y, card_w, card_h))
        svg.append(f'<rect x="{x}" y="{y}" width="8" height="{card_h}" rx="4" fill="{color}" stroke="none"/>')
        svg.append(text(x + 32, y + 48, label, 20, "700", "#5b6472"))
        svg.append(text(x + 32, y + 103, value, 34, "700", "#111827"))

    # Top ports chart
    left_x, left_y, left_w, left_h = 80, 335, 770, 505
    svg.append(rect(left_x, left_y, left_w, left_h))
    svg.append(text(left_x + 34, left_y + 52, "항만별 위판금액 TOP 5", 25, "700"))
    svg.append(text(left_x + 34, left_y + 82, "landing_value_usd 합계", 15, "400", "#6b7280"))
    max_port = top_ports[0][1]["landing"]
    colors = ["#2f6f73", "#496a81", "#7c9a92", "#c7a76c", "#b5655e"]
    bar_x, bar_y = left_x + 190, left_y + 130
    for idx, (port, data) in enumerate(top_ports, start=1):
        y = bar_y + (idx - 1) * 70
        bar_w = 430 * data["landing"] / max_port
        svg.append(text(left_x + 34, y + 26, f"{idx}. {port}", 20, "700"))
        svg.append(f'<rect x="{bar_x}" y="{y}" width="{bar_w:.2f}" height="34" rx="7" fill="{colors[idx - 1]}"/>')
        svg.append(f'<rect x="{bar_x}" y="{y}" width="430" height="34" rx="7" fill="none" stroke="#e2e7ef"/>')
        svg.append(text(bar_x + bar_w + 16, y + 25, f"${fmt(data['landing'])}", 18, "700", "#111827"))
        svg.append(text(left_x + left_w - 42, y + 25, f"{data['count']}건", 14, "400", "#6b7280", "end"))

    # Monthly export line chart
    right_x, right_y, right_w, right_h = 890, 335, 830, 505
    svg.append(rect(right_x, right_y, right_w, right_h))
    svg.append(text(right_x + 34, right_y + 52, "월별 수출액 추이", 25, "700"))
    svg.append(text(right_x + 34, right_y + 82, "export_value_usd 월별 합계, 2024년과 2025년 비교", 15, "400", "#6b7280"))
    chart_x, chart_y, chart_w, chart_h = right_x + 70, right_y + 120, 690, 290
    y_min, y_max = 30000, 80000

    def monthly_px(month):
        return chart_x + (month - 1) * chart_w / 11

    def monthly_py(value):
        return chart_y + chart_h - (value - y_min) * chart_h / (y_max - y_min)

    for tick in [30000, 40000, 50000, 60000, 70000, 80000]:
        y = monthly_py(tick)
        svg.append(f'<line x1="{chart_x}" y1="{y:.2f}" x2="{chart_x + chart_w}" y2="{y:.2f}" stroke="#e5e9f0"/>')
        svg.append(text(chart_x - 12, y + 5, f"${tick//1000}k", 12, "400", "#6b7280", "end"))
    svg.append(f'<line x1="{chart_x}" y1="{chart_y + chart_h}" x2="{chart_x + chart_w}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')
    svg.append(f'<line x1="{chart_x}" y1="{chart_y}" x2="{chart_x}" y2="{chart_y + chart_h}" stroke="#9aa3af"/>')
    for month in range(1, 13):
        x = monthly_px(month)
        if month in [1, 3, 5, 7, 9, 11]:
            svg.append(text(x, chart_y + chart_h + 26, f"{month}월", 12, "400", "#6b7280", "middle"))

    line_colors = {2024: "#2f6f73", 2025: "#d28b3c"}
    for year in [2024, 2025]:
        points = []
        for month in range(1, 13):
            value = monthly_export[(year, month)]
            points.append(f"{monthly_px(month):.2f},{monthly_py(value):.2f}")
        svg.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{line_colors[year]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>')
        for month in range(1, 13):
            value = monthly_export[(year, month)]
            x, y = monthly_px(month), monthly_py(value)
            svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4.5" fill="#ffffff" stroke="{line_colors[year]}" stroke-width="3"/>')
    svg.append(f'<line x1="{right_x + 565}" y1="{right_y + 57}" x2="{right_x + 610}" y2="{right_y + 57}" stroke="{line_colors[2024]}" stroke-width="4"/>')
    svg.append(text(right_x + 620, right_y + 62, "2024", 15, "700"))
    svg.append(f'<line x1="{right_x + 665}" y1="{right_y + 57}" x2="{right_x + 710}" y2="{right_y + 57}" stroke="{line_colors[2025]}" stroke-width="4"/>')
    svg.append(text(right_x + 720, right_y + 62, "2025", 15, "700"))
    svg.append(text(right_x + 70, right_y + right_h - 35, f"2024 총 ${fmt(sum(monthly_export[(2024, m)] for m in range(1, 13)))} | 2025 총 ${fmt(sum(monthly_export[(2025, m)] for m in range(1, 13)))}", 16, "700", "#374151"))

    # Weather risk safety comparison
    bottom_x, bottom_y, bottom_w, bottom_h = 80, 885, 1640, 260
    svg.append(rect(bottom_x, bottom_y, bottom_w, bottom_h))
    svg.append(text(bottom_x + 34, bottom_y + 50, "기상위험도별 사고 건수 비교", 25, "700"))
    svg.append(text(bottom_x + 34, bottom_y + 80, "막대: 평균 안전사고 건수 | 라벨: 총 사고 건수 / 데이터 건수", 15, "400", "#6b7280"))
    wx, wy, ww, wh = bottom_x + 420, bottom_y + 60, 1030, 145
    max_avg = max(row["avg_safety"] for row in weather_rows)
    weather_colors = {"Low": "#7c9a92", "Medium": "#c7a76c", "High": "#c75f4a"}
    for idx, row in enumerate(weather_rows):
        x = wx + idx * 330
        bar_h = row["avg_safety"] / max_avg * 120
        bar_y = wy + wh - bar_h
        svg.append(text(x + 70, wy + wh + 34, row["level"], 20, "700", "#111827", "middle"))
        svg.append(f'<rect x="{x + 20}" y="{bar_y:.2f}" width="100" height="{bar_h:.2f}" rx="8" fill="{weather_colors[row["level"]]}"/>')
        svg.append(text(x + 70, bar_y - 12, f"평균 {row['avg_safety']:.3f}", 17, "700", weather_colors[row["level"]], "middle"))
        svg.append(text(x + 205, wy + 52, f"총 {row['total_safety']}건", 22, "700", "#111827"))
        svg.append(text(x + 205, wy + 82, f"데이터 {row['count']}건", 15, "400", "#6b7280"))

    svg.append(text(bottom_x + 34, bottom_y + 140, "요약", 18, "700", "#374151"))
    svg.append(text(bottom_x + 34, bottom_y + 175, "High 구간의 평균 사고 건수가 가장 높습니다.", 21, "700", "#c75f4a"))
    svg.append(text(bottom_x + 34, bottom_y + 210, "위험도별 표본 수가 다르므로 총건수보다 평균값 비교가 더 적절합니다.", 16, "400", "#5b6472"))

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    print(OUT_PATH)
    print(f"total_catch,{total_catch:.2f}")
    print(f"total_export,{total_export:.0f}")
    print(f"avg_satisfaction,{avg_satisfaction:.2f}")
    print(f"total_safety,{total_safety}")
    print("top_ports")
    for port, data in top_ports:
        print(f"{port},{data['landing']:.0f},{data['count']}")
    print("weather")
    for row in weather_rows:
        print(f"{row['level']},{row['total_safety']},{row['avg_safety']:.3f},{row['count']}")


if __name__ == "__main__":
    main()
