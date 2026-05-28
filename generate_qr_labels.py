#!/usr/bin/env python3
"""Generiert Regal-Etiketten mit QR-Code als PDF.

Format: Reihe-Regal-Etage-Zone, z.B. 1-1-1-A
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path

import qrcode
from PIL import Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas


# ---------------------------------------------------------------------------
# Konfiguration – hier anpassen
# ---------------------------------------------------------------------------
ROWS = range(1, 9)          # Reihe 1–8
SHELVES = range(1, 5)       # Regal 1–4 pro Reihe
FLOORS = range(1, 5)        # Etage 1–4
ZONES = ("A", "B", "C")

LABEL_WIDTH_MM = 70
LABEL_HEIGHT_MM = 20
FONT_HEIGHT_MM = 12
QR_PADDING_MM = 1

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_PDF = OUTPUT_DIR / "regal_qr_codes.pdf"

# A4-Raster: 3 Etiketten nebeneinander, Abstand 2 mm
PAGE_MARGIN_MM = 10
LABEL_GAP_MM = 2


@dataclass(frozen=True)
class LabelSpec:
    row: int
    shelf: int
    floor: int
    zone: str

    @property
    def code(self) -> str:
        return f"{self.row}-{self.shelf}-{self.floor}-{self.zone}"


def iter_labels() -> list[LabelSpec]:
    labels: list[LabelSpec] = []
    for row in ROWS:
        for shelf in SHELVES:
            for floor in FLOORS:
                for zone in ZONES:
                    labels.append(LabelSpec(row, shelf, floor, zone))
    return labels


def make_qr_image(data: str, size_px: int = 300) -> Image.Image:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.ERROR_CORRECT_M,
        box_size=10,
        border=1,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    return img.resize((size_px, size_px), Image.Resampling.NEAREST)


def register_font() -> str:
    """Registriert eine Helvetica-ähnliche Schrift; Fallback auf Helvetica."""
    candidates = [
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            pdfmetrics.registerFont(TTFont("LabelFont", path))
            return "LabelFont"
    return "Helvetica-Bold"


def draw_label(
    c: canvas.Canvas,
    x: float,
    y: float,
    label: LabelSpec,
    qr_img: Image.Image,
    font_name: str,
) -> None:
    label_w = LABEL_WIDTH_MM * mm
    label_h = LABEL_HEIGHT_MM * mm
    qr_size = (LABEL_HEIGHT_MM - 2 * QR_PADDING_MM) * mm
    qr_x = x + QR_PADDING_MM * mm
    qr_y = y + QR_PADDING_MM * mm

    # Etikett-Rahmen (optional, zum Schneiden hilfreich)
    c.setStrokeColorRGB(0.7, 0.7, 0.7)
    c.setLineWidth(0.2)
    c.rect(x, y, label_w, label_h, stroke=1, fill=0)

    # QR-Code links
    buf = io.BytesIO()
    qr_img.save(buf, format="PNG")
    buf.seek(0)
    c.drawImage(ImageReader(buf), qr_x, qr_y, qr_size, qr_size, mask="auto")

    # Text rechts, vertikal zentriert
    font_size_pt = FONT_HEIGHT_MM / 25.4 * 72
    text_x = qr_x + qr_size + 3 * mm
    text_y = y + (label_h - font_size_pt) / 2 + font_size_pt * 0.12

    c.setFillColorRGB(0, 0, 0)
    c.setFont(font_name, font_size_pt)
    c.drawString(text_x, text_y, label.code)


def generate_pdf(labels: list[LabelSpec], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    page_w, page_h = A4
    label_w = LABEL_WIDTH_MM * mm
    label_h = LABEL_HEIGHT_MM * mm
    gap = LABEL_GAP_MM * mm
    margin = PAGE_MARGIN_MM * mm

    cols = int((page_w - 2 * margin + gap) // (label_w + gap))
    rows_per_page = int((page_h - 2 * margin + gap) // (label_h + gap))
    per_page = cols * rows_per_page

    font_name = register_font()
    c = canvas.Canvas(str(output_path), pagesize=A4)

    for idx, label in enumerate(labels):
        page_idx = idx // per_page
        pos_on_page = idx % per_page
        col = pos_on_page % cols
        row = pos_on_page // cols

        if idx > 0 and pos_on_page == 0:
            c.showPage()

        x = margin + col * (label_w + gap)
        y = page_h - margin - (row + 1) * label_h - row * gap

        qr_img = make_qr_image(label.code)
        draw_label(c, x, y, label, qr_img, font_name)

    c.save()


def main() -> None:
    labels = iter_labels()
    generate_pdf(labels, OUTPUT_PDF)
    print(f"Generiert: {len(labels)} Etiketten")
    print(f"PDF: {OUTPUT_PDF.resolve()}")


if __name__ == "__main__":
    main()
