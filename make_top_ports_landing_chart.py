import csv
import html
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_PATH = ROOT / "outputs" / "top5_ports_landing_value.svg"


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
    totals = defaultdict(lambda: {"landing": 0.0, "count": 0})
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        for row in csv.DictReader(f):
            port = row["port_ko"]
            totals[port]["landing"] += float(row["landing_value_usd"])
            totals[port]["count"] += 1

    top5 = sorted(totals.items(), key=lambda item: item[1]["landing"], reverse=True)[:5]
    max_value = top5[0][1]["landing"]
    total_top5 = sum(data["landing"] for _, data in top5)

    width, height = 1300, 820
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<style>text{font-family:"Malgun Gothic","Apple SD Gothic Neo",Arial,sans-serif;}</style>',
        '<rect width="1300" height="820" fill="#f6f8fb"/>',
        text(650, 62, "총 위판금액 상위 5개 항만", 34, "700", "#111827", "middle"),
        text(650, 100, "port_ko 기준 landing_value_usd 합계", 18, "400", "#4b5563", "middle"),
        rect(70, 140, 1160, 560),
    ]

    chart_x = 285
    chart_y = 210
    bar_max_w = 760
    bar_h = 54
    gap = 42
    colors = ["#2f6f73", "#496a81", "#7c9a92", "#c7a76c", "#b5655e"]

    for idx, (port, data) in enumerate(top5, start=1):
        y = chart_y + (idx - 1) * (bar_h + gap)
        value = data["landing"]
        bar_w = bar_max_w * value / max_value
        svg.append(text(115, y + 36, f"{idx}. {port}", 24, "700", "#111827"))
        svg.append(f'<rect x="{chart_x}" y="{y}" width="{bar_w:.2f}" height="{bar_h}" rx="8" fill="{colors[idx - 1]}"/>')
        svg.append(f'<rect x="{chart_x}" y="{y}" width="{bar_max_w}" height="{bar_h}" rx="8" fill="none" stroke="#e2e7ef"/>')
        svg.append(text(chart_x + bar_w + 22, y + 34, f"${fmt(value)}", 22, "700", "#111827"))
        svg.append(text(1085, y + 34, f"{data['count']}건", 17, "400", "#6b7280"))

    summary_y = 735
    svg.append(text(105, summary_y, f"상위 5개 항만 합계: ${fmt(total_top5)}", 22, "700", "#111827"))
    svg.append(text(105, summary_y + 38, f"1위 앵커리지는 ${fmt(max_value)}로, 상위 5개 중 가장 높은 위판금액을 기록했습니다.", 17, "400", "#4b5563"))

    OUT_PATH.parent.mkdir(exist_ok=True)
    OUT_PATH.write_text("\n".join(svg + ["</svg>"]), encoding="utf-8")
    print(OUT_PATH)
    print("port_ko,landing_value_usd_sum,count")
    for port, data in top5:
        print(f"{port},{int(data['landing'])},{data['count']}")


if __name__ == "__main__":
    main()
