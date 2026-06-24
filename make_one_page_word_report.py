import csv
from collections import defaultdict
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
CSV_PATH = ROOT / "ocean_fisheries_sample_300_cp949 (1).csv"
OUT_DIR = ROOT / "outputs"
OUT_PATH = OUT_DIR / "해양수산_KPI_1페이지_보고서.docx"


BLUE = RGBColor(46, 116, 181)
DARK = RGBColor(17, 24, 39)
MUTED = RGBColor(91, 100, 114)
TEAL = "2F6F73"
ORANGE = "D28B3C"
RED = "C75F4A"
LIGHT_GRAY = "F2F4F7"
BORDER = "D9DEE7"


def set_run_font(run, size=10, bold=False, color=None, name="Malgun Gothic"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:ascii"), name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), name)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = color


def add_text(paragraph, value, size=10, bold=False, color=None):
    run = paragraph.add_run(str(value))
    set_run_font(run, size=size, bold=bold, color=color)
    return run


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_border(cell, color=BORDER, size="6"):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.find(qn("w:tcBorders"))
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ["top", "left", "bottom", "right"]:
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = tc_pr.find(qn("w:tcMar"))
    if mar is None:
        mar = OxmlElement("w:tcMar")
        tc_pr.append(mar)
    for side, value in [("top", top), ("start", start), ("bottom", bottom), ("end", end)]:
        node = mar.find(qn("w:" + side))
        if node is None:
            node = OxmlElement("w:" + side)
            mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_width(table, widths_dxa):
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    table.autofit = False
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths_dxa)))
    tbl_w.set(qn("w:type"), "dxa")

    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")

    grid = tbl.tblGrid
    if grid is None:
        grid = OxmlElement("w:tblGrid")
        tbl.insert(0, grid)
    for child in list(grid):
        grid.remove(child)
    for width in widths_dxa:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            cell.width = Inches(widths_dxa[idx] / 1440)
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(widths_dxa[idx]))
            tc_w.set(qn("w:type"), "dxa")
            set_cell_margins(cell)
            set_cell_border(cell)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER


def format_paragraph(p, before=0, after=3, line=1.05, align=None):
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line
    if align is not None:
        p.alignment = align


def load_data():
    with CSV_PATH.open("r", encoding="cp949", newline="") as f:
        return list(csv.DictReader(f))


def build_metrics(rows):
    port_landing = defaultdict(lambda: {"landing": 0.0, "count": 0})
    monthly_export = defaultdict(float)
    weather = defaultdict(lambda: {"count": 0, "safety": 0})
    for row in rows:
        port_landing[row["port_ko"]]["landing"] += float(row["landing_value_usd"])
        port_landing[row["port_ko"]]["count"] += 1
        monthly_export[(int(row["year"]), int(row["month"]))] += float(row["export_value_usd"])
        weather[row["weather_risk_level"]]["count"] += 1
        weather[row["weather_risk_level"]]["safety"] += int(row["safety_incident_count"])

    return {
        "total_catch": sum(float(row["catch_tons"]) for row in rows),
        "total_export": sum(float(row["export_value_usd"]) for row in rows),
        "avg_satisfaction": sum(float(row["public_satisfaction_score"]) for row in rows) / len(rows),
        "total_safety": sum(int(row["safety_incident_count"]) for row in rows),
        "top_ports": sorted(port_landing.items(), key=lambda item: item[1]["landing"], reverse=True)[:5],
        "monthly_export": monthly_export,
        "weather": weather,
    }


def add_kpi_table(doc, metrics):
    labels = [
        ("총 어획량", f"{metrics['total_catch']:,.2f} tons", TEAL),
        ("총 수출액", f"${metrics['total_export']:,.0f}", ORANGE),
        ("평균 만족도", f"{metrics['avg_satisfaction']:.2f}점", "496A81"),
        ("총 안전사고", f"{metrics['total_safety']:,.0f}건", RED),
    ]
    table = doc.add_table(rows=1, cols=4)
    set_table_width(table, [2340, 2340, 2340, 2340])
    for cell, (label, value, color) in zip(table.rows[0].cells, labels):
        set_cell_shading(cell, "FFFFFF")
        p = cell.paragraphs[0]
        format_paragraph(p, after=1)
        add_text(p, label, size=8.5, bold=True, color=MUTED)
        p2 = cell.add_paragraph()
        format_paragraph(p2, after=0)
        add_text(p2, value, size=15, bold=True, color=DARK)
        accent = OxmlElement("w:shd")
        accent.set(qn("w:fill"), color)


def add_section_title(doc, title):
    p = doc.add_paragraph()
    format_paragraph(p, before=6, after=3)
    add_text(p, title, size=12, bold=True, color=BLUE)


def add_top_ports_table(doc, top_ports):
    add_section_title(doc, "항만별 위판금액 TOP 5")
    table = doc.add_table(rows=1, cols=4)
    set_table_width(table, [900, 2300, 2700, 3460])
    headers = ["순위", "항만", "위판금액 합계", "비고"]
    for cell, header in zip(table.rows[0].cells, headers):
        set_cell_shading(cell, LIGHT_GRAY)
        p = cell.paragraphs[0]
        format_paragraph(p, after=1, align=WD_ALIGN_PARAGRAPH.CENTER)
        add_text(p, header, size=8.5, bold=True, color=DARK)
    for idx, (port, data) in enumerate(top_ports, start=1):
        cells = table.add_row().cells
        values = [idx, port, f"${data['landing']:,.0f}", f"{data['count']}건 집계"]
        for c_idx, (cell, value) in enumerate(zip(cells, values)):
            p = cell.paragraphs[0]
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx in [0, 2, 3] else WD_ALIGN_PARAGRAPH.LEFT
            format_paragraph(p, after=1, align=align)
            add_text(p, value, size=8.5, bold=(idx == 1), color=DARK)
            set_cell_margins(cell, top=55, bottom=55, start=120, end=120)


def add_trend_table(doc, metrics):
    add_section_title(doc, "월별 수출액 추이 및 기상위험도별 사고 비교")
    monthly = metrics["monthly_export"]
    total_2024 = sum(monthly[(2024, m)] for m in range(1, 13))
    total_2025 = sum(monthly[(2025, m)] for m in range(1, 13))
    peak_2024 = max(range(1, 13), key=lambda m: monthly[(2024, m)])
    peak_2025 = max(range(1, 13), key=lambda m: monthly[(2025, m)])
    weather = metrics["weather"]

    table = doc.add_table(rows=1, cols=4)
    set_table_width(table, [1900, 2500, 2500, 2460])
    headers = ["구분", "2024 / Low", "2025 / Medium", "High"]
    for cell, header in zip(table.rows[0].cells, headers):
        set_cell_shading(cell, LIGHT_GRAY)
        p = cell.paragraphs[0]
        format_paragraph(p, after=1, align=WD_ALIGN_PARAGRAPH.CENTER)
        add_text(p, header, size=8.2, bold=True, color=DARK)

    rows = [
        ("연간 수출액", f"${total_2024:,.0f}", f"${total_2025:,.0f}", f"차이 ${total_2025 - total_2024:,.0f}"),
        ("최고 월", f"{peak_2024}월 ${monthly[(2024, peak_2024)]:,.0f}", f"{peak_2025}월 ${monthly[(2025, peak_2025)]:,.0f}", "2025년 6월 최고"),
        (
            "평균 사고",
            f"{weather['Low']['safety'] / weather['Low']['count']:.3f}",
            f"{weather['Medium']['safety'] / weather['Medium']['count']:.3f}",
            f"{weather['High']['safety'] / weather['High']['count']:.3f}",
        ),
        ("총 사고/건수", f"{weather['Low']['safety']}건 / {weather['Low']['count']}건", f"{weather['Medium']['safety']}건 / {weather['Medium']['count']}건", f"{weather['High']['safety']}건 / {weather['High']['count']}건"),
    ]
    for row_values in rows:
        cells = table.add_row().cells
        for c_idx, (cell, value) in enumerate(zip(cells, row_values)):
            p = cell.paragraphs[0]
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx else WD_ALIGN_PARAGRAPH.LEFT
            format_paragraph(p, after=1, align=align)
            add_text(p, value, size=8.1, bold=(c_idx == 0), color=DARK)
            set_cell_margins(cell, top=50, bottom=50, start=100, end=100)


def add_key_takeaways(doc):
    add_section_title(doc, "핵심 해석")
    table = doc.add_table(rows=1, cols=1)
    set_table_width(table, [9360])
    cell = table.rows[0].cells[0]
    set_cell_shading(cell, "F7FAFC")
    p = cell.paragraphs[0]
    format_paragraph(p, after=2, line=1.03)
    add_text(
        p,
        "수출액은 2024년 $670,065에서 2025년 $649,459로 소폭 감소했습니다. "
        "위판금액은 앵커리지가 $501,792로 가장 높고, 기상위험도는 High 구간에서 평균 안전사고가 0.706건으로 가장 높습니다.",
        size=8.8,
        bold=False,
        color=DARK,
    )
    p2 = cell.add_paragraph()
    format_paragraph(p2, after=0, line=1.03)
    add_text(
        p2,
        "따라서 운영 관점에서는 고위판 항만의 성과 관리와 고위험 기상 구간의 안전 대응을 우선 관리 지표로 두는 것이 적절합니다.",
        size=8.8,
        bold=True,
        color=DARK,
    )


def build_docx():
    rows = load_data()
    metrics = build_metrics(rows)
    doc = Document()

    section = doc.sections[0]
    section.orientation = WD_ORIENT.PORTRAIT
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.7)
    section.right_margin = Inches(0.7)
    section.header_distance = Inches(0.35)
    section.footer_distance = Inches(0.35)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Malgun Gothic"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Malgun Gothic")
    normal.font.size = Pt(9.2)
    normal.paragraph_format.space_after = Pt(3)
    normal.paragraph_format.line_spacing = 1.05

    header = section.header.paragraphs[0]
    format_paragraph(header, after=0)
    add_text(header, "해양수산 데이터 분석 보고서", size=8.5, bold=True, color=MUTED)
    header.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    footer = section.footer.paragraphs[0]
    format_paragraph(footer, after=0)
    add_text(footer, "Source: ocean_fisheries_sample_300_cp949 (1).csv", size=7.5, color=MUTED)
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    title = doc.add_paragraph()
    format_paragraph(title, before=0, after=1)
    add_text(title, "해양수산 KPI 1페이지 보고서", size=20, bold=True, color=DARK)

    subtitle = doc.add_paragraph()
    format_paragraph(subtitle, after=8)
    add_text(subtitle, "2024-01-03 ~ 2025-12-28 | 총 300건 | 대시보드 요약 기반", size=9.5, color=MUTED)

    add_kpi_table(doc, metrics)
    add_top_ports_table(doc, metrics["top_ports"])
    add_trend_table(doc, metrics)
    add_key_takeaways(doc)

    OUT_DIR.mkdir(exist_ok=True)
    doc.save(OUT_PATH)
    print(OUT_PATH)


if __name__ == "__main__":
    build_docx()
