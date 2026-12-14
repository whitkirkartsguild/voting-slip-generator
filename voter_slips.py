#!/usr/bin/env python3
# /// script
# dependencies = ["reportlab>=4,<5"]
# ///
"""Make cut-out A4 voter slips from a plain-text list of OpaVote codes."""

import argparse
import re
from io import BytesIO
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

COLUMNS = 2
ROWS = 8
MARGIN = 8 * mm
SLIP_WIDTH = (A4[0] - 2 * MARGIN) / COLUMNS
SLIP_HEIGHT = (A4[1] - 2 * MARGIN) / ROWS
QR_SIZE = 27 * mm
TEXT_WIDTH = SLIP_WIDTH - QR_SIZE - 9 * mm


def read_codes(path):
    codes = []
    seen = set()
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        code = line.strip()
        if not code:
            continue
        if not re.fullmatch(r"[A-Za-z0-9]+", code):
            raise ValueError(f"Expected one alphanumeric voter code on line {number}.")
        if code in seen:
            raise ValueError(f"Duplicate voter code on line {number}.")
        seen.add(code)
        codes.append(code)
    if not codes:
        raise ValueError("The codes file is empty.")
    return codes


def make_pdf(title, url, codes):
    title_font = "Helvetica-Bold"
    for title_size in range(12, 7, -1):
        title_lines = simpleSplit(title, title_font, title_size, TEXT_WIDTH)
        if len(title_lines) <= (3 if title_size <= 10 else 2) and all(
            stringWidth(line, title_font, title_size) <= TEXT_WIDTH
            for line in title_lines
        ):
            break
    else:
        raise ValueError("The election title is too wide for the slip.")

    election_id = url.split("?", 1)[0].rsplit("/", 1)[-1]
    code_entry_url = f"https://opavote.com/code/{election_id}"
    vote_url = f"https://opavote.com/vote/{election_id}"

    url_size = 8
    if stringWidth(code_entry_url, "Helvetica", url_size) > TEXT_WIDTH:
        raise ValueError("The election URL is too wide for the slip.")

    code_font = "Courier-Bold"
    code_size = 16
    if any(stringWidth(code, code_font, code_size) > TEXT_WIDTH for code in codes):
        raise ValueError("A voter code is too wide for the slip.")

    output = BytesIO()
    pdf = Canvas(output, pagesize=A4)
    pdf.setTitle("Voter code slips")
    per_page = COLUMNS * ROWS
    for start in range(0, len(codes), per_page):
        page_codes = codes[start : start + per_page]
        rows_used = (len(page_codes) + COLUMNS - 1) // COLUMNS
        top = A4[1] - MARGIN
        pdf.setStrokeGray(0.55)
        pdf.setLineWidth(0.4)
        for row in range(rows_used + 1):
            y = top - row * SLIP_HEIGHT
            end = MARGIN + COLUMNS * SLIP_WIDTH
            if row == 0 and len(page_codes) == 1 or row == rows_used and len(page_codes) % COLUMNS:
                end = MARGIN + SLIP_WIDTH
            pdf.line(MARGIN, y, end, y)
        for column in range(COLUMNS + 1):
            x = MARGIN + column * SLIP_WIDTH
            height = rows_used * SLIP_HEIGHT
            if column == COLUMNS and len(page_codes) % COLUMNS:
                height -= SLIP_HEIGHT
            if height:
                pdf.line(x, top, x, top - height)

        for index, code in enumerate(page_codes):
            row, column = divmod(index, COLUMNS)
            x = MARGIN + column * SLIP_WIDTH
            y = top - (row + 1) * SLIP_HEIGHT
            text_x = x + 4 * mm
            pdf.setFont(title_font, title_size)
            for line_number, line in enumerate(title_lines):
                pdf.drawString(
                    text_x, y + SLIP_HEIGHT - 16 - line_number * (title_size + 1), line
                )
            pdf.setFont("Helvetica", 8)
            pdf.drawString(text_x, y + 40, "Voter code")
            pdf.setFont(code_font, code_size)
            pdf.drawString(text_x, y + 24, code)
            pdf.setFont("Helvetica", url_size)
            pdf.drawString(text_x, y + 11, code_entry_url)
            qr = QrCodeWidget(
                f"{vote_url}?c={code}", barWidth=QR_SIZE, barHeight=QR_SIZE, barBorder=4
            )
            drawing = Drawing(QR_SIZE, QR_SIZE)
            drawing.add(qr)
            renderPDF.draw(
                drawing, pdf, x + SLIP_WIDTH - QR_SIZE - 3 * mm,
                y + (SLIP_HEIGHT - QR_SIZE) / 2,
            )
        pdf.showPage()
    pdf.save()
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--title", required=True, help="Election title")
    parser.add_argument("--url", required=True, help="OpaVote code-entry URL")
    parser.add_argument("--codes", required=True, type=Path, help="UTF-8 text file, one code per line")
    parser.add_argument("--output", required=True, type=Path, help="Path for the new PDF")
    args = parser.parse_args()
    title = " ".join(args.title.split())
    if not title:
        parser.error("Enter a non-empty election title.")
    if not re.fullmatch(r"https://(?:www\.)?opavote\.com/(?:[a-z]{2}/)?(?:code|vote)/[0-9]+(?:\?kiosk=1)?", args.url):
        parser.error("Use the OpaVote code-entry URL, such as https://opavote.com/code/1234567890.")
    try:
        codes = read_codes(args.codes)
        document = make_pdf(title, args.url, codes)
        with args.output.open("xb") as stream:
            stream.write(document)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"Wrote {len(codes)} slips to {args.output}")


if __name__ == "__main__":
    main()
