
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether
)

from config import OUTPUT_DIR


FONT_REGULAR = "ReportArial"
FONT_BOLD = "ReportArialBold"

PDF_COLORS = {
    "heading": colors.HexColor("#172554"),
    "text": colors.HexColor("#1F2937"),
    "muted": colors.HexColor("#64748B"),
    "table_header": colors.HexColor("#1E3A8A"),
    "table_alternate": colors.HexColor("#F1F5F9"),
    "border": colors.HexColor("#CBD5E1"),
    "link": colors.HexColor("#2563EB")
}


def register_pdf_fonts():
    regular_path = Path("C:/Windows/Fonts/arial.ttf")
    bold_path = Path("C:/Windows/Fonts/arialbd.ttf")

    if regular_path.exists() and bold_path.exists():
        registered_fonts = pdfmetrics.getRegisteredFontNames()

        if FONT_REGULAR not in registered_fonts:
            pdfmetrics.registerFont(
                TTFont(FONT_REGULAR, str(regular_path))
            )

        if FONT_BOLD not in registered_fonts:
            pdfmetrics.registerFont(
                TTFont(FONT_BOLD, str(bold_path))
            )

        return FONT_REGULAR, FONT_BOLD

    return "Helvetica", "Helvetica-Bold"


def clean_pdf_text(value):
    text = str(value or "")

    text = unicodedata.normalize("NFKC", text)

    replacements = {
        "\u2010": "-",
        "\u2011": "-",
        "\u2012": "-",
        "\u2013": "-",
        "\u2014": "-",
        "\u2212": "-",
        "\u00a0": " ",
        "\u202f": " ",
        "\u2009": " ",
        "\u200b": "",
        "\ufeff": "",
        "\u2022": "-",
        "\u25cf": "-",
        "\u25aa": "-",
        "\u25a0": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "..."
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = "".join(
        character
        for character in text
        if character in "\n\t"
        or unicodedata.category(character) != "Cc"
    )

    return text.strip()


def safe_url(url):
    url = str(url or "").strip()

    if not url:
        return ""

    try:
        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):
            return ""

        if not parsed.netloc:
            return ""

        return url

    except Exception:
        return ""


def markdown_cell(value):
    text = clean_pdf_text(value)
    text = text.replace("|", "\\|")
    text = text.replace("\n", " ")
    return text


def normalize_contradictions(contradictions):
    if not contradictions:
        return {
            "summary": "No contradictions identified.",
            "count": 0,
            "contradictions": []
        }

    if not isinstance(contradictions, dict):
        return {
            "summary": "Contradiction information is available.",
            "count": 0,
            "contradictions": []
        }

    nested = contradictions.get("contradictions")

    if isinstance(nested, dict):
        contradictions = nested

    items = contradictions.get("contradictions", [])

    if not isinstance(items, list):
        items = []

    summary = contradictions.get(
        "summary",
        "Contradiction analysis completed."
    )

    return {
        "summary": clean_pdf_text(summary),
        "count": contradictions.get("count", len(items)),
        "contradictions": items
    }


def make_styles():
    regular_font, bold_font = register_pdf_fonts()

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName=bold_font,
            fontSize=20,
            leading=25,
            alignment=TA_CENTER,
            textColor=PDF_COLORS["heading"],
            spaceAfter=16
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportSubtitle",
            parent=styles["Normal"],
            fontName=regular_font,
            fontSize=9,
            leading=13,
            alignment=TA_CENTER,
            textColor=PDF_COLORS["muted"],
            spaceAfter=18
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportHeading",
            parent=styles["Heading2"],
            fontName=bold_font,
            fontSize=14,
            leading=18,
            textColor=PDF_COLORS["heading"],
            spaceBefore=14,
            spaceAfter=8,
            keepWithNext=True
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportSubHeading",
            parent=styles["Heading3"],
            fontName=bold_font,
            fontSize=10.5,
            leading=14,
            textColor=PDF_COLORS["heading"],
            spaceBefore=8,
            spaceAfter=5,
            keepWithNext=True
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportBody",
            parent=styles["BodyText"],
            fontName=regular_font,
            fontSize=9.5,
            leading=14,
            textColor=PDF_COLORS["text"],
            alignment=TA_LEFT,
            spaceAfter=7,
            splitLongWords=True
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportSmall",
            parent=styles["ReportBody"],
            fontSize=8,
            leading=11,
            textColor=PDF_COLORS["muted"]
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportTableHeader",
            parent=styles["ReportBody"],
            fontName=bold_font,
            fontSize=8,
            leading=10,
            textColor=colors.white
        )
    )

    styles.add(
        ParagraphStyle(
            name="ReportTableCell",
            parent=styles["ReportBody"],
            fontSize=8,
            leading=11,
            spaceAfter=2
        )
    )

    return styles


def make_paragraph(text, style):
    text = clean_pdf_text(text)
    text = escape(text)
    text = text.replace("\n", "<br/>")

    return Paragraph(text, style)


def make_bullet_list(items, styles):
    elements = []

    if not isinstance(items, list):
        return elements

    for item in items:
        if isinstance(item, dict):
            item = item.get(
                "claim",
                item.get("text", str(item))
            )

        if not str(item or "").strip():
            continue

        elements.append(
            KeepTogether([
                Paragraph(
                    "- " + escape(clean_pdf_text(item)),
                    styles["ReportBody"]
                ),
                Spacer(1, 2)
            ])
        )

    return elements


def make_page_number(canvas, document):
    canvas.saveState()

    page_width, page_height = A4

    canvas.setStrokeColor(PDF_COLORS["border"])
    canvas.setLineWidth(0.5)

    canvas.line(
        18 * mm,
        15 * mm,
        page_width - 18 * mm,
        15 * mm
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(PDF_COLORS["muted"])

    canvas.drawString(
        18 * mm,
        10 * mm,
        "ResearchAssistance"
    )

    canvas.drawRightString(
        page_width - 18 * mm,
        10 * mm,
        f"Page {document.page}"
    )

    canvas.restoreState()


def add_section(story, title, content, styles):
    if not content:
        return

    story.append(
        Paragraph(
            escape(clean_pdf_text(title)),
            styles["ReportHeading"]
        )
    )

    if isinstance(content, list):
        story.extend(make_bullet_list(content, styles))
    else:
        story.append(
            make_paragraph(content, styles["ReportBody"])
        )


def add_verified_claims(story, verified_claims, styles):
    if not verified_claims:
        return

    story.append(
        Paragraph(
            "Verified Claims",
            styles["ReportHeading"]
        )
    )

    table_data = [[
        "Claim",
        "Status",
        "Confidence",
        "Sources"
    ]]

    for item in verified_claims:
        if not isinstance(item, dict):
            continue

        claim = clean_pdf_text(item.get("claim", ""))
        status = clean_pdf_text(
            item.get("status", "Not available")
        )

        score = item.get(
            "confidence_score",
            item.get("confidence", "N/A")
        )

        label = item.get(
            "confidence_label",
            ""
        )

        if isinstance(score, (int, float)):
            confidence = f"{score:.1f}/100"
        else:
            confidence = str(score)

        if label:
            confidence += f" ({clean_pdf_text(label)})"

        sources = item.get(
            "supporting_sources",
            item.get("source_ids", [])
        )

        if not isinstance(sources, list):
            sources = []

        table_data.append([
            Paragraph(
                escape(claim),
                styles["ReportTableCell"]
            ),
            Paragraph(
                escape(status),
                styles["ReportTableCell"]
            ),
            Paragraph(
                escape(confidence),
                styles["ReportTableCell"]
            ),
            Paragraph(
                escape(", ".join(map(str, sources))),
                styles["ReportTableCell"]
            )
        ])

    if len(table_data) == 1:
        return

    table = Table(
        table_data,
        colWidths=[78 * mm, 25 * mm, 30 * mm, 35 * mm],
        repeatRows=1,
        hAlign="LEFT"
    )

    table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                PDF_COLORS["table_header"]
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                PDF_COLORS["border"]
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                6
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                6
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                6
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                6
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    PDF_COLORS["table_alternate"]
                ]
            )
        ])
    )

    story.append(table)
    story.append(Spacer(1, 8))


def add_contradictions(story, contradictions, styles):
    normalized = normalize_contradictions(contradictions)

    story.append(
        Paragraph(
            "Contradiction Analysis",
            styles["ReportHeading"]
        )
    )

    story.append(
        make_paragraph(
            normalized["summary"],
            styles["ReportBody"]
        )
    )

    items = normalized["contradictions"]

    if not items:
        story.append(
            make_paragraph(
                "No specific contradictory claim pairs were identified.",
                styles["ReportSmall"]
            )
        )
        return

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            continue

        claim_1 = item.get("claim_1", "")
        claim_2 = item.get("claim_2", "")
        explanation = item.get("explanation", "")
        severity = item.get("severity", "Not available")

        story.append(
            Paragraph(
                f"Contradiction {index}",
                styles["ReportSubHeading"]
            )
        )

        story.append(
            make_paragraph(
                f"Claim 1: {claim_1}",
                styles["ReportBody"]
            )
        )

        story.append(
            make_paragraph(
                f"Claim 2: {claim_2}",
                styles["ReportBody"]
            )
        )

        story.append(
            make_paragraph(
                f"Explanation: {explanation}",
                styles["ReportBody"]
            )
        )

        story.append(
            make_paragraph(
                f"Severity: {severity}",
                styles["ReportSmall"]
            )
        )


def add_bibliography(story, bibliography, styles):
    if not bibliography:
        return

    story.append(
        Paragraph(
            "Bibliography",
            styles["ReportHeading"]
        )
    )

    for index, item in enumerate(bibliography, start=1):
        if not isinstance(item, dict):
            continue

        number = item.get("number", index)
        source_id = item.get("source_id", "")
        title = clean_pdf_text(
            item.get("title", "Untitled Source")
        )
        url = safe_url(item.get("url", ""))

        source_type = clean_pdf_text(
            item.get("source_type", "Web")
        )

        date = clean_pdf_text(
            item.get("date", item.get("published_date", ""))
        )

        paragraph = (
            f"{number}. <b>{escape(title)}</b>"
        )

        if source_id:
            paragraph += f" [{escape(str(source_id))}]"

        paragraph += f" ({escape(source_type)})"

        if date:
            paragraph += f" - {escape(date)}"

        if url:
            safe_link = escape(url, {'"': "&quot;"})
            paragraph += (
                f'<br/><link href="{safe_link}" '
                f'color="#2563EB">{escape(url)}</link>'
            )

        story.append(
            Paragraph(
                paragraph,
                styles["ReportSmall"]
            )
        )

        story.append(Spacer(1, 5))


def add_source_details(story, sources, styles):
    if not sources:
        return

    story.append(
        Paragraph(
            "Research Sources",
            styles["ReportHeading"]
        )
    )

    for source in sources:
        if not isinstance(source, dict):
            continue

        source_id = source.get("source_id", "")
        title = source.get("title", "Untitled Source")
        content = source.get(
            "content",
            source.get("page_content", "")
        )
        url = safe_url(source.get("url", ""))

        heading = f"{source_id} - {title}"

        story.append(
            Paragraph(
                escape(clean_pdf_text(heading)),
                styles["ReportSubHeading"]
            )
        )

        if content:
            story.append(
                make_paragraph(
                    content,
                    styles["ReportBody"]
                )
            )

        if url:
            safe_link = escape(url, {'"': "&quot;"})

            story.append(
                Paragraph(
                    f'<link href="{safe_link}" color="#2563EB">'
                    f'Open source</link>',
                    styles["ReportSmall"]
                )
            )

        story.append(Spacer(1, 6))


def add_confidence(story, confidence, styles):
    if not isinstance(confidence, dict) or not confidence:
        return

    story.append(
        Paragraph(
            "Overall Research Confidence",
            styles["ReportHeading"]
        )
    )

    score = confidence.get(
        "overall_score",
        confidence.get("score")
    )

    label = confidence.get(
        "overall_label",
        confidence.get("label", "Not available")
    )

    if score is not None:
        try:
            score_text = f"{float(score):.1f}/100"
        except (TypeError, ValueError):
            score_text = str(score)

        story.append(
            make_paragraph(
                f"Overall score: {score_text} ({label})",
                styles["ReportBody"]
            )
        )

    factors = confidence.get(
        "factors",
        confidence.get("components", {})
    )

    if isinstance(factors, dict) and factors:
        factor_rows = [["Factor", "Score"]]

        for name, value in factors.items():
            if isinstance(value, dict):
                value = value.get(
                    "score",
                    value.get("value", "N/A")
                )

            factor_rows.append([
                Paragraph(
                    escape(clean_pdf_text(name.replace("_", " ").title())),
                    styles["ReportTableCell"]
                ),
                Paragraph(
                    escape(clean_pdf_text(value)),
                    styles["ReportTableCell"]
                )
            ])

        table = Table(
            factor_rows,
            colWidths=[90 * mm, 35 * mm],
            repeatRows=1
        )

        table.setStyle(
            TableStyle([
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    PDF_COLORS["table_header"]
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    PDF_COLORS["border"]
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        PDF_COLORS["table_alternate"]
                    ]
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    6
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    6
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                )
            ])
        )

        story.append(table)

    story.append(
        Spacer(1, 5)
    )

    story.append(
        make_paragraph(
            "Confidence values are heuristic scores based on evidence "
            "verification and source-quality signals. They are not "
            "statistically calibrated probabilities.",
            styles["ReportSmall"]
        )
    )


def build_markdown(
    report,
    bibliography,
    verified_claims=None,
    contradictions=None,
    sources=None,
    confidence=None
):
    report = report or {}

    sections = [
        f"# {markdown_cell(report.get('title', 'Research Report'))}",
        "## Executive Summary",
        markdown_cell(
            report.get("executive_summary", "")
        ),
        "## Research Findings"
    ]

    for item in report.get("findings", []):
        sections.append(f"- {markdown_cell(item)}")

    sections.append("## Different Perspectives")

    for item in report.get("perspectives", []):
        sections.append(f"- {markdown_cell(item)}")

    sections.append("## Limitations")

    for item in report.get("limitations", []):
        sections.append(f"- {markdown_cell(item)}")

    if verified_claims:
        sections.append("## Verified Claims")

        for item in verified_claims:
            if not isinstance(item, dict):
                continue

            sections.append(
                f"- **{markdown_cell(item.get('status', ''))}:** "
                f"{markdown_cell(item.get('claim', ''))}"
            )

    if confidence:
        sections.append("## Overall Research Confidence")

        sections.append(
            f"Score: {confidence.get('overall_score', confidence.get('score', 'N/A'))}"
        )

        sections.append(
            "Confidence values are heuristic scores, not calibrated probabilities."
        )

    normalized = normalize_contradictions(contradictions)

    sections.append("## Contradiction Analysis")
    sections.append(normalized["summary"])

    for item in normalized["contradictions"]:
        if not isinstance(item, dict):
            continue

        sections.append(
            f"- Claim 1: {markdown_cell(item.get('claim_1', ''))}"
        )
        sections.append(
            f"  Claim 2: {markdown_cell(item.get('claim_2', ''))}"
        )
        sections.append(
            f"  Explanation: {markdown_cell(item.get('explanation', ''))}"
        )
        sections.append(
            f"  Severity: {markdown_cell(item.get('severity', ''))}"
        )

    sections.append("## Bibliography")

    for index, item in enumerate(bibliography or [], start=1):
        if not isinstance(item, dict):
            continue

        title = markdown_cell(item.get("title", "Untitled Source"))
        url = safe_url(item.get("url", ""))

        if url:
            sections.append(f"{index}. [{title}]({url})")
        else:
            sections.append(f"{index}. {title}")

    if sources:
        sections.append("## Research Sources")

        for source in sources:
            if not isinstance(source, dict):
                continue

            sections.append(
                f"### {markdown_cell(source.get('source_id', ''))} "
                f"- {markdown_cell(source.get('title', ''))}"
            )

            sections.append(
                markdown_cell(
                    source.get(
                        "content",
                        source.get("page_content", "")
                    )
                )
            )

    return "\n\n".join(sections)


def export_markdown(
    report,
    bibliography,
    filename="research_report.md",
    verified_claims=None,
    contradictions=None,
    sources=None,
    confidence=None
):
    output_directory = Path(OUTPUT_DIR)
    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = output_directory / filename

    content = build_markdown(
        report,
        bibliography,
        verified_claims,
        contradictions,
        sources,
        confidence
    )

    file_path.write_text(
        content,
        encoding="utf-8"
    )

    return file_path


def export_pdf(
    report,
    bibliography,
    filename="research_report.pdf",
    verified_claims=None,
    contradictions=None,
    sources=None,
    confidence=None
):
    output_directory = Path(OUTPUT_DIR)

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    file_path = output_directory / filename

    report = report or {}
    bibliography = bibliography or []

    styles = make_styles()
    story = []

    title = report.get(
        "title",
        "Research Report"
    )

    story.append(
        Paragraph(
            escape(clean_pdf_text(title)),
            styles["ReportTitle"]
        )
    )

    story.append(
        Paragraph(
            "Generated by ResearchAssistance",
            styles["ReportSubtitle"]
        )
    )

    add_section(
        story,
        "Executive Summary",
        report.get("executive_summary", ""),
        styles
    )

    add_section(
        story,
        "Research Findings",
        report.get("findings", []),
        styles
    )

    add_section(
        story,
        "Different Perspectives",
        report.get("perspectives", []),
        styles
    )

    add_section(
        story,
        "Limitations",
        report.get("limitations", []),
        styles
    )

    add_confidence(
        story,
        confidence,
        styles
    )

    add_verified_claims(
        story,
        verified_claims,
        styles
    )

    add_contradictions(
        story,
        contradictions,
        styles
    )

    add_bibliography(
        story,
        bibliography,
        styles
    )

    add_source_details(
        story,
        sources,
        styles
    )

    document = SimpleDocTemplate(
        str(file_path),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=22 * mm,
        title=clean_pdf_text(title),
        author="ResearchAssistance",
        subject="Research Report"
    )

    document.build(
        story,
        onFirstPage=make_page_number,
        onLaterPages=make_page_number
    )

    if not file_path.exists() or file_path.stat().st_size == 0:
        raise RuntimeError(
            "PDF export failed: the generated file is missing or empty."
        )

    return file_path
