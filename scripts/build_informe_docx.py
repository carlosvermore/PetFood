"""Genera el informe del proyecto PetFood en Word (.docx) a partir de docs/informe/informe.md.

Formato aplicado:
- Arial 12 en el cuerpo, interlineado 1,5 y margenes de 2,54 cm en los cuatro lados.
- Portada independiente (sin numeracion) y tabla de contenido con estilos TOC.
- Titulos jerarquicos con estilos Heading 1/2/3 (incluidos en la tabla de contenido).
- Figuras centradas con pie numerado; tablas con titulo, encabezado repetido y Arial 10.
- Bloques de codigo en Arial 10 con interlineado sencillo.
- Referencias con hipervínculos clicables y libros con URL de disponibilidad.

Uso:
    uv run python scripts/build_informe_docx.py                 # genera, pagina con Word y valida
    uv run python scripts/build_informe_docx.py --skip-word     # genera sin consultar Word
    uv run python scripts/build_informe_docx.py --validate      # solo valida el .docx
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import zipfile
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_COLOR_INDEX,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph
from docx.text.run import Run
from lxml import etree
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "docs" / "informe" / "informe.md"
DEFAULT_OUTPUT = ROOT / "docs" / "informe" / "PetFood_Informe.docx"
MERMAID_FIGURES = (
    ROOT / "docs" / "informe" / "figuras" / "figura1_arquitectura.png",
    ROOT / "docs" / "informe" / "figuras" / "figura2_casos_uso.png",
    ROOT / "docs" / "informe" / "figuras" / "figura3_clases.png",
    ROOT / "docs" / "informe" / "figuras" / "figura4_modelo_er.png",
    ROOT / "docs" / "informe" / "figuras" / "figura5_estados_pedido.png",
    ROOT / "docs" / "informe" / "figuras" / "figura6_secuencia_checkout.png",
)

FONT_NAME = "Arial"
BLACK = RGBColor(0x00, 0x00, 0x00)
CODE_COLOR = RGBColor(0x1F, 0x4E, 0x5A)
CODE_BLOCK_COLOR = RGBColor(0x1B, 0x2B, 0x2F)
HYPERLINK_COLOR = RGBColor(0x05, 0x63, 0xC1)
TABLE_BORDER_COLOR = "8FA9A4"
TABLE_HEADER_FILL = "E3F0ED"
TABLE_TOTAL_FILL = "EDF6F4"
CODE_FILL = "F4F7F6"
CODE_BORDER_COLOR = "C9D9D5"

PAGE_WIDTH_CM = 21.59
PAGE_HEIGHT_CM = 27.94
MARGIN_CM = 2.54
CONTENT_WIDTH_CM = round(PAGE_WIDTH_CM - 2 * MARGIN_CM, 2)  # 16,51 cm
MAX_FIGURE_WIDTH_CM = 16.3
MAX_FIGURE_HEIGHT_CM = 12.5

EXPECTED_FIGURES = 8
EXPECTED_DATA_TABLES = 14
EXPECTED_REFERENCES = 20

# Ancho (cm) de las columnas de cada tabla de datos, en orden de aparicion. Suman 16,5 cm.
TABLE_WIDTHS_CM: dict[int, list[float]] = {
    1: [3.5, 13.0],
    2: [3.2, 5.2, 8.1],
    3: [1.7, 7.2, 7.6],
    4: [3.6, 4.5, 2.4, 6.0],
    5: [2.2, 3.0, 2.8, 3.0, 2.8, 2.7],
    6: [3.0, 6.0, 7.5],
    7: [3.4, 3.6, 5.3, 4.2],
    8: [5.2, 6.3, 2.0, 3.0],
    9: [4.0, 4.7, 2.6, 2.6, 2.6],
    10: [10.0, 6.5],
    11: [7.0, 9.5],
    12: [4.0, 6.0, 6.5],
    13: [2.8, 5.2, 8.5],
    14: [4.2, 8.8, 3.5],
}
TABLE_CENTERED_COLUMNS: dict[int, set[int]] = {
    1: {0},
    2: set(),
    3: {0},
    4: {2, 3},
    5: set(),
    6: set(),
    7: set(),
    8: {2, 3},
    9: {2, 3, 4},
    10: {1},
    11: {1},
    12: set(),
    13: set(),
    14: {2},
}

COVER_PLACEHOLDERS = {
    "institucion": "CORPORACIÓN UNIFICADA NACIONAL DE EDUCACIÓN SUPERIOR – CUN",
    "facultad": "Escuela de Ingeniería",
    "programa": "Programa académico: Ingeniería de Sistemas",
    "docente": "MIGUEL ANGEL VILLAMIL BUSTOS",
    "ciudad": "Bogotá",
    "subtitulo": (
        "PetFood: sistema multiplataforma de gestión de pedidos para tiendas de mascotas "
        "en red local con enfoque de calidad ISO"
    ),
}

SECTPR_AFTER_PGNUMTYPE = (
    "w:cols",
    "w:formProt",
    "w:vAlign",
    "w:noEndnote",
    "w:titlePg",
    "w:textDirection",
    "w:bidi",
    "w:rtlGutter",
    "w:docGrid",
    "w:printerSettings",
    "w:sectPrChange",
)
SECTPR_AFTER_VALIGN = (
    "w:noEndnote",
    "w:titlePg",
    "w:textDirection",
    "w:bidi",
    "w:rtlGutter",
    "w:docGrid",
    "w:printerSettings",
    "w:sectPrChange",
)


# ---------------------------------------------------------------------------
# Analisis del Markdown
# ---------------------------------------------------------------------------

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
ITEM_RE = re.compile(r"^(?P<indent>\s*)(?:(?P<ul>[-*])|(?P<num>\d+)\.)\s+(?P<text>.+)$")
TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$")
IMAGE_RE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<path>[^)\s]+)\)\s*$")
TABLE_CAPTION_RE = re.compile(r"^\*\*TABLA\s+[IVXLC]+\.")
REFERENCE_RE = re.compile(r"^(\[\d+\])\s+(.*)$", flags=re.S)
HORIZONTAL_RULES = {"---", "***", "___"}

INLINE_RE = re.compile(
    r"`(?P<code>[^`\n]+)`"
    r"|\[(?P<link_label>[^\]\n]+)\]\((?P<link_url>[^)\s]+)\)"
    r"|<(?P<autolink>https?://[^>\s]+)>"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|\*(?P<italic>[^*\n]+?)\*"
    r"|(?<![A-Za-z0-9])_(?P<under_italic>[^_\n]+?)_(?![A-Za-z0-9])"
)
PLACEHOLDER_RE = re.compile(
    r"^\[(?:"
    r"Nombre del integrante \d+"
    r"|Programa académico(?:, Universidad)?"
    r"|Integrante \d+"
    r"|Por definir"
    r"|pegar aquí[^\]]*"
    r"|%"
    r"|Backend[^\]]*"
    r"|Escritorio[^\]]*"
    r"|Web[^\]]*"
    r"|Nombre de la universidad"
    r"|Facultad[^\]]*"
    r"|Nombre del docente"
    r"|Ciudad"
    r")\]$"
)


@dataclass(frozen=True)
class Segment:
    """Fragmento de texto con formato inline."""

    text: str
    bold: bool = False
    italic: bool = False
    code: bool = False
    url: str | None = None


@dataclass
class Block:
    """Bloque del documento Markdown."""

    kind: str
    text: str = ""
    level: int = 0
    lang: str = ""
    header: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    items: list[str] = field(default_factory=list)
    ordered: bool = False
    alt: str = ""
    path: str = ""


@dataclass(frozen=True)
class HeadingEntry:
    """Titulo incluido en la tabla de contenido, con su marcador interno."""

    level: int
    text: str
    bookmark: str


BOOKMARK_PREFIX = "TocPetFood"
TOC_PAGE_PLACEHOLDER = "0"


def collect_headings(blocks: list[Block]) -> list[HeadingEntry]:
    """Recopila los titulos H1-H3 en orden y les asigna un marcador interno."""
    headings: list[HeadingEntry] = []
    for block in blocks:
        if block.kind != "heading":
            continue
        number = len(headings) + 1
        display = block.text.upper() if block.level == 1 else block.text
        headings.append(
            HeadingEntry(
                level=block.level,
                text=display,
                bookmark=f"{BOOKMARK_PREFIX}{number:04d}",
            )
        )
    return headings


def split_front_matter(lines: list[str]) -> tuple[str, list[str], list[str]]:
    """Separa el titulo y los metadatos de la portada del cuerpo Markdown."""
    if not lines or not lines[0].startswith("# "):
        raise ValueError("El Markdown debe comenzar con el titulo '# ...'")
    title = lines[0][2:].strip()
    meta_lines: list[str] = []
    body_start = len(lines)
    index = 1
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped == "---":
            body_start = index + 1
            break
        if stripped:
            meta_lines.append(stripped)
        index += 1
    return title, meta_lines, lines[body_start:]


def extract_meta_value(meta_lines: list[str], label: str) -> str:
    """Obtiene el valor de un campo `**Etiqueta:** valor` de los metadatos."""
    pattern = re.compile(rf"\*\*{re.escape(label)}:\*\*\s*([^·]+)")
    for line in meta_lines:
        match = pattern.search(line)
        if match:
            return match.group(1).strip()
    return ""


def extract_authors(meta_lines: list[str]) -> list[str]:
    """Devuelve la lista de autores a partir de la linea de metadatos."""
    raw = extract_meta_value(meta_lines, "Autores")
    if not raw:
        return ["[Nombre del integrante 1]"]
    italic_parts = re.findall(r"_[^_]+_", raw)
    leftover = re.sub(r"_[^_]+_", "", raw).replace(",", "").strip()
    if italic_parts and not leftover:
        return [part.strip("_ ").strip() for part in italic_parts]
    return [part.strip().strip("_ ") for part in re.split(r",\s*", raw) if part.strip()]


def split_table_row(line: str) -> list[str]:
    """Divide una fila Markdown de tabla respetando celdas vacias."""
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def parse_blocks(lines: list[str]) -> list[Block]:
    """Convierte las lineas del cuerpo Markdown en bloques estructurados."""
    blocks: list[Block] = []
    index = 0
    total = len(lines)
    while index < total:
        raw = lines[index]
        stripped = raw.strip()
        if not stripped or stripped in HORIZONTAL_RULES:
            index += 1
            continue

        heading_match = HEADING_RE.match(stripped)
        if heading_match:
            md_level = len(heading_match.group(1))
            level = min(max(md_level - 1, 1), 3)
            blocks.append(Block("heading", text=heading_match.group(2).strip(), level=level))
            index += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            code_lines: list[str] = []
            index += 1
            while index < total and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            if index < total:
                index += 1
            blocks.append(Block("code", lang=lang, text="\n".join(code_lines)))
            continue

        if (
            stripped.startswith("|")
            and index + 1 < total
            and TABLE_SEP_RE.match(lines[index + 1].strip())
        ):
            table_lines = [stripped]
            index += 1
            while index < total and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            header = split_table_row(table_lines[0])
            rows = [split_table_row(row) for row in table_lines[2:]]
            blocks.append(Block("table", header=header, rows=rows))
            continue

        image_match = IMAGE_RE.match(stripped)
        if image_match:
            blocks.append(
                Block("image", alt=image_match.group("alt"), path=image_match.group("path"))
            )
            index += 1
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while index < total and lines[index].strip().startswith(">"):
                quote_lines.append(lines[index].strip()[1:].strip())
                index += 1
            blocks.append(Block("blockquote", text=" ".join(line for line in quote_lines if line)))
            continue

        item_match = ITEM_RE.match(raw)
        if item_match and not raw.startswith(" "):
            ordered = item_match.group("num") is not None
            items: list[str] = []
            while index < total:
                match = ITEM_RE.match(lines[index])
                if (
                    not match
                    or lines[index].startswith(" ")
                    or (match.group("num") is not None) != ordered
                ):
                    break
                parts = [match.group("text").strip()]
                index += 1
                while (
                    index < total
                    and lines[index].strip()
                    and lines[index].startswith("  ")
                    and not ITEM_RE.match(lines[index])
                ):
                    parts.append(lines[index].strip())
                    index += 1
                items.append(" ".join(parts))
            blocks.append(Block("list", items=items, ordered=ordered))
            continue

        paragraph_lines = [stripped]
        index += 1
        while index < total:
            next_line = lines[index]
            next_stripped = next_line.strip()
            if not next_stripped or next_stripped in HORIZONTAL_RULES:
                break
            if (
                HEADING_RE.match(next_stripped)
                or next_stripped.startswith(("```", "|", ">"))
                or IMAGE_RE.match(next_stripped)
            ):
                break
            if ITEM_RE.match(next_line) and not next_line.startswith(" "):
                break
            paragraph_lines.append(next_stripped)
            index += 1
        blocks.append(Block("paragraph", text=" ".join(paragraph_lines)))
    return blocks


# ---------------------------------------------------------------------------
# Formato inline
# ---------------------------------------------------------------------------


def is_placeholder(text: str) -> bool:
    """Indica si el texto es un marcador pendiente de completar por el equipo."""
    normalized = text.strip()
    if re.fullmatch(r"Integrante \d+", normalized):
        return True
    return bool(PLACEHOLDER_RE.match(normalized))


def parse_inline(text: str, *, bold: bool = False, italic: bool = False) -> list[Segment]:
    """Convierte Markdown inline en fragmentos con formato."""
    segments: list[Segment] = []
    position = 0
    for match in INLINE_RE.finditer(text):
        if match.start() > position:
            segments.append(Segment(text[position : match.start()], bold=bold, italic=italic))
        if match.group("code") is not None:
            segments.append(Segment(match.group("code"), bold=bold, italic=italic, code=True))
        elif match.group("link_label") is not None:
            url = match.group("link_url")
            for inner in parse_inline(match.group("link_label"), bold=bold, italic=italic):
                segments.append(replace(inner, url=url))
        elif match.group("autolink") is not None:
            url = match.group("autolink")
            segments.append(Segment(url, bold=bold, italic=italic, url=url))
        elif match.group("bold") is not None:
            segments.extend(parse_inline(match.group("bold"), bold=True, italic=italic))
        elif match.group("italic") is not None:
            segments.extend(parse_inline(match.group("italic"), bold=bold, italic=True))
        elif match.group("under_italic") is not None:
            segments.extend(parse_inline(match.group("under_italic"), bold=bold, italic=True))
        position = match.end()
    if position < len(text):
        segments.append(Segment(text[position:], bold=bold, italic=italic))
    return merge_segments(segments)


def merge_segments(segments: list[Segment]) -> list[Segment]:
    """Une fragmentos contiguos con el mismo formato."""
    merged: list[Segment] = []
    for segment in segments:
        if not segment.text:
            continue
        if merged and (
            merged[-1].bold,
            merged[-1].italic,
            merged[-1].code,
            merged[-1].url,
        ) == (segment.bold, segment.italic, segment.code, segment.url):
            merged[-1] = replace(merged[-1], text=merged[-1].text + segment.text)
        else:
            merged.append(segment)
    return merged


def plain_text(text: str) -> str:
    """Devuelve el texto sin marcas inline (para metadatos alternativos)."""
    return "".join(segment.text for segment in parse_inline(text))


def force_arial(rfonts: etree._Element) -> None:
    """Fija Arial en todos los atributos de una fuente y elimina referencias al tema."""
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rfonts.attrib.pop(qn(attr), None)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT_NAME)


def apply_run_font(
    run: Run,
    *,
    size: float,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = BLACK,
) -> None:
    """Aplica Arial, tamano, estilo y color a un run."""
    run.font.name = FONT_NAME
    rpr = run._element.get_or_add_rPr()
    if rpr.rFonts is not None:
        force_arial(rpr.rFonts)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color


def add_hyperlink(
    paragraph: Paragraph,
    text: str,
    url: str,
    *,
    size: float,
    bold: bool,
    italic: bool,
    code: bool,
) -> None:
    """Inserta un hipervínculo externo con Arial y estilo de enlace."""
    rel_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), rel_id)
    hyperlink.set(qn("w:history"), "1")
    run_element = OxmlElement("w:r")
    run = Run(run_element, paragraph)
    run.text = text
    apply_run_font(run, size=size, bold=bold, italic=italic, color=HYPERLINK_COLOR)
    run.font.underline = True
    if code:
        run.font.no_proof = True
    hyperlink.append(run_element)
    paragraph._p.append(hyperlink)


def append_inline(
    paragraph: Paragraph,
    text: str,
    *,
    size: float = 12,
    base_bold: bool = False,
    base_italic: bool = False,
) -> None:
    """Agrega texto Markdown inline a un párrafo de Word."""
    for segment in parse_inline(text, bold=base_bold, italic=base_italic):
        if segment.url and segment.url.startswith(("http://", "https://", "mailto:")):
            add_hyperlink(
                paragraph,
                segment.text,
                segment.url,
                size=size,
                bold=segment.bold,
                italic=segment.italic,
                code=segment.code,
            )
            continue
        run = paragraph.add_run(segment.text)
        apply_run_font(
            run,
            size=size,
            bold=segment.bold,
            italic=segment.italic,
            color=CODE_COLOR if segment.code else BLACK,
        )
        if segment.code:
            run.font.no_proof = True
        if is_placeholder(segment.text):
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW


# ---------------------------------------------------------------------------
# Estilos, secciones y campos de Word
# ---------------------------------------------------------------------------


def set_style_font(
    style,
    *,
    size: float,
    bold: bool = False,
    italic: bool = False,
    color: RGBColor = BLACK,
) -> None:
    """Configura la fuente de un estilo en Arial."""
    style.font.name = FONT_NAME
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    if rpr.rFonts is not None:
        force_arial(rpr.rFonts)
    color_element = rpr.find(qn("w:color"))
    if color_element is not None:
        for attr in ("w:themeColor", "w:themeShade", "w:themeTint"):
            color_element.attrib.pop(qn(attr), None)


def set_style_paragraph(
    style,
    *,
    alignment: WD_ALIGN_PARAGRAPH,
    before: float,
    after: float,
    line_spacing: float = 1.5,
    keep_with_next: bool = False,
    keep_together: bool = True,
    left_indent_cm: float = 0,
) -> None:
    """Configura párrafo de un estilo (alineacion, espaciado e interlineado)."""
    fmt = style.paragraph_format
    fmt.alignment = alignment
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line_spacing
    fmt.keep_with_next = keep_with_next
    fmt.keep_together = keep_together
    fmt.left_indent = Cm(left_indent_cm)
    fmt.first_line_indent = Cm(0)
    fmt.right_indent = Cm(0)
    fmt.widow_control = True


def get_or_add_paragraph_style(doc: Document, name: str):
    """Devuelve un estilo de párrafo existente o lo crea basado en Normal."""
    try:
        return doc.styles[name]
    except KeyError:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style.base_style = doc.styles["Normal"]
        return style


def configure_styles(doc: Document) -> None:
    """Define todos los estilos tipograficos del documento."""
    # docDefaults: Arial en lugar de la fuente del tema.
    styles_element = doc.styles.element
    doc_defaults = styles_element.find(qn("w:docDefaults"))
    if doc_defaults is not None:
        rpr_default = doc_defaults.find(qn("w:rPrDefault"))
        if rpr_default is not None:
            rpr = rpr_default.find(qn("w:rPr"))
            if rpr is not None:
                rfonts = rpr.find(qn("w:rFonts"))
                if rfonts is None:
                    rfonts = OxmlElement("w:rFonts")
                    rpr.insert(0, rfonts)
                force_arial(rfonts)

    normal = doc.styles["Normal"]
    set_style_font(normal, size=12)
    set_style_paragraph(
        normal,
        alignment=WD_ALIGN_PARAGRAPH.JUSTIFY,
        before=0,
        after=6,
        line_spacing=1.5,
        keep_together=False,
    )

    heading_specs = (
        (1, WD_ALIGN_PARAGRAPH.CENTER, 18, 10, False),
        (2, WD_ALIGN_PARAGRAPH.LEFT, 12, 6, False),
        (3, WD_ALIGN_PARAGRAPH.LEFT, 10, 4, True),
    )
    for level, alignment, before, after, italic in heading_specs:
        style = doc.styles[f"Heading {level}"]
        set_style_font(style, size=12, bold=True, italic=italic)
        set_style_paragraph(
            style,
            alignment=alignment,
            before=before,
            after=after,
            line_spacing=1.5,
            keep_with_next=True,
        )

    title_style = doc.styles["Title"]
    set_style_font(title_style, size=16, bold=True)
    set_style_paragraph(
        title_style,
        alignment=WD_ALIGN_PARAGRAPH.CENTER,
        before=0,
        after=8,
        line_spacing=1.5,
        keep_with_next=True,
    )
    # Quita el borde inferior azul y el espaciado de caracteres de la plantilla Title.
    title_ppr = title_style.element.get_or_add_pPr()
    for tag in ("w:pBdr", "w:contextualSpacing"):
        for element in title_ppr.findall(qn(tag)):
            title_ppr.remove(element)
    title_rpr = title_style.element.get_or_add_rPr()
    for tag in ("w:spacing", "w:kern"):
        for element in title_rpr.findall(qn(tag)):
            title_rpr.remove(element)

    toc_heading = doc.styles["TOC Heading"]
    set_style_font(toc_heading, size=12, bold=True)
    set_style_paragraph(
        toc_heading,
        alignment=WD_ALIGN_PARAGRAPH.CENTER,
        before=0,
        after=12,
        line_spacing=1.5,
        keep_with_next=True,
    )

    caption = get_or_add_paragraph_style(doc, "Pie de figura")
    set_style_font(caption, size=12, italic=True)
    set_style_paragraph(
        caption,
        alignment=WD_ALIGN_PARAGRAPH.CENTER,
        before=4,
        after=12,
        line_spacing=1.5,
        keep_together=True,
    )

    table_title = get_or_add_paragraph_style(doc, "Titulo de tabla")
    set_style_font(table_title, size=12, bold=True)
    set_style_paragraph(
        table_title,
        alignment=WD_ALIGN_PARAGRAPH.CENTER,
        before=8,
        after=6,
        line_spacing=1.5,
        keep_with_next=True,
    )

    code_style = get_or_add_paragraph_style(doc, "Codigo Informe")
    set_style_font(code_style, size=10)
    set_style_paragraph(
        code_style,
        alignment=WD_ALIGN_PARAGRAPH.LEFT,
        before=0,
        after=0,
        line_spacing=1.0,
        keep_together=True,
    )

    table_style = get_or_add_paragraph_style(doc, "Tabla Informe")
    set_style_font(table_style, size=10)
    set_style_paragraph(
        table_style,
        alignment=WD_ALIGN_PARAGRAPH.LEFT,
        before=0,
        after=0,
        line_spacing=1.0,
        keep_together=True,
    )

    for level in (1, 2, 3):
        toc_style = get_or_add_paragraph_style(doc, f"Contenido {level}")
        set_style_font(toc_style, size=12, bold=level == 1, italic=level == 3)
        set_style_paragraph(
            toc_style,
            alignment=WD_ALIGN_PARAGRAPH.LEFT,
            before=0,
            after=2,
            line_spacing=1.5,
            keep_together=True,
            left_indent_cm=0.6 * (level - 1),
        )
        toc_style.paragraph_format.tab_stops.add_tab_stop(
            Cm(CONTENT_WIDTH_CM), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
        )

    # Unifica tambien los estilos de plantilla no utilizados (p. ej. Courier en HTML Preformatted).
    for rfonts in styles_element.iter(qn("w:rFonts")):
        force_arial(rfonts)


def configure_section(section) -> None:
    """Aplica tamano Carta y margenes de 2,54 cm a una seccion."""
    section.page_width = Cm(PAGE_WIDTH_CM)
    section.page_height = Cm(PAGE_HEIGHT_CM)
    section.top_margin = Cm(MARGIN_CM)
    section.bottom_margin = Cm(MARGIN_CM)
    section.left_margin = Cm(MARGIN_CM)
    section.right_margin = Cm(MARGIN_CM)
    section.header_distance = Cm(1.25)
    section.footer_distance = Cm(1.25)
    section.gutter = Cm(0)


def set_page_number_start(section, start: int = 1) -> None:
    """Reinicia la numeracion de paginas de la seccion."""
    sect_pr = section._sectPr
    pg_num_type = sect_pr.find(qn("w:pgNumType"))
    if pg_num_type is None:
        pg_num_type = OxmlElement("w:pgNumType")
        sect_pr.insert_element_before(pg_num_type, *SECTPR_AFTER_PGNUMTYPE)
    pg_num_type.set(qn("w:start"), str(start))


def set_vertical_alignment(section, value: str) -> None:
    """Fija la alineacion vertical del contenido de la seccion ('center' o 'top')."""
    sect_pr = section._sectPr
    v_align = sect_pr.find(qn("w:vAlign"))
    if v_align is None:
        v_align = OxmlElement("w:vAlign")
        sect_pr.insert_element_before(v_align, *SECTPR_AFTER_VALIGN)
    v_align.set(qn("w:val"), value)


def add_field_char(
    paragraph: Paragraph, kind: str, *, size: float, bold: bool = False, italic: bool = False
) -> None:
    """Agrega un caracter de campo (begin/separate/end) a un párrafo."""
    run = paragraph.add_run()
    apply_run_font(run, size=size, bold=bold, italic=italic)
    element = OxmlElement("w:fldChar")
    element.set(qn("w:fldCharType"), kind)
    run._r.append(element)


def add_field(
    paragraph: Paragraph,
    instruction: str,
    result_text: str,
    *,
    size: float,
    bold: bool = False,
    italic: bool = False,
) -> None:
    """Inserta un campo complejo de Word (PAGE o PAGEREF) con su resultado en cache."""
    add_field_char(paragraph, "begin", size=size, bold=bold, italic=italic)
    instr_run = paragraph.add_run()
    apply_run_font(instr_run, size=size, bold=bold, italic=italic)
    instr_element = OxmlElement("w:instrText")
    instr_element.set(qn("xml:space"), "preserve")
    instr_element.text = f" {instruction} "
    instr_run._r.append(instr_element)
    add_field_char(paragraph, "separate", size=size, bold=bold, italic=italic)
    result_run = paragraph.add_run(result_text)
    apply_run_font(result_run, size=size, bold=bold, italic=italic)
    add_field_char(paragraph, "end", size=size, bold=bold, italic=italic)


def add_page_number_footer(section) -> None:
    """Crea el pie de pagina con el numero de pagina centrado (Arial 10)."""
    section.footer.is_linked_to_previous = False
    footer = section.footer
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing = 1.0
    add_field(paragraph, "PAGE", "1", size=10)


def add_bookmark(paragraph: Paragraph, bookmark: str, bookmark_id: int) -> None:
    """Envuelve el contenido actual del párrafo en un marcador de Word."""
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(bookmark_id))
    start.set(qn("w:name"), bookmark)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(bookmark_id))
    p_pr = paragraph._p.pPr
    if p_pr is not None:
        p_pr.addnext(start)
    else:
        paragraph._p.insert(0, start)
    paragraph._p.append(end)


def add_internal_hyperlink(paragraph: Paragraph, text: str, anchor: str, *, style: str) -> None:
    """Agrega un hipervínculo interno (sin color de enlace) a un marcador del documento."""
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("w:anchor"), anchor)
    hyperlink.set(qn("w:history"), "1")
    run_element = OxmlElement("w:r")
    run = Run(run_element, paragraph)
    run.text = text
    apply_run_font(
        run,
        size=12,
        bold=style == "Contenido 1",
        italic=style == "Contenido 3",
        color=BLACK,
    )
    hyperlink.append(run_element)
    paragraph._p.append(hyperlink)


# ---------------------------------------------------------------------------
# Construccion del documento
# ---------------------------------------------------------------------------


def add_centered_line(
    doc: Document,
    text: str,
    *,
    size: float,
    bold: bool = False,
    italic: bool = False,
    before: float = 0,
    after: float = 0,
    highlight: bool = False,
) -> Paragraph:
    """Agrega una linea centrada con formato uniforme (usada en la portada)."""
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = 1.5
    fmt.keep_together = True
    run = paragraph.add_run(text)
    apply_run_font(run, size=size, bold=bold, italic=italic)
    if highlight:
        run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    return paragraph


def add_cover(doc: Document, title: str, meta_lines: list[str]) -> None:
    """Construye la portada independiente (sin numeracion de pagina)."""
    authors = extract_authors(meta_lines)
    course = extract_meta_value(meta_lines, "Curso") or "Calidad de Software"
    date_text = extract_meta_value(meta_lines, "Fecha")

    add_centered_line(
        doc,
        COVER_PLACEHOLDERS["institucion"],
        size=14,
        bold=True,
        highlight=is_placeholder(COVER_PLACEHOLDERS["institucion"]),
    )
    add_centered_line(
        doc,
        COVER_PLACEHOLDERS["facultad"],
        size=12,
        highlight=is_placeholder(COVER_PLACEHOLDERS["facultad"]),
    )
    add_centered_line(
        doc,
        COVER_PLACEHOLDERS["programa"],
        size=12,
        after=6,
        highlight=is_placeholder(COVER_PLACEHOLDERS["programa"]),
    )
    add_centered_line(doc, course, size=12, bold=True, before=12)
    add_centered_line(doc, title, size=20, bold=True, before=72, after=8)
    add_centered_line(doc, COVER_PLACEHOLDERS["subtitulo"], size=12, italic=True)

    add_centered_line(doc, "Autores", size=12, bold=True, before=60)
    for author in authors:
        add_centered_line(doc, author, size=12, highlight=is_placeholder(author))

    teacher_paragraph = doc.add_paragraph()
    teacher_fmt = teacher_paragraph.paragraph_format
    teacher_fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    teacher_fmt.space_before = Pt(12)
    teacher_fmt.space_after = Pt(0)
    teacher_fmt.line_spacing = 1.5
    append_inline(teacher_paragraph, f"**Docente:** {COVER_PLACEHOLDERS['docente']}", size=12)

    city = COVER_PLACEHOLDERS["ciudad"]
    date_paragraph = doc.add_paragraph()
    date_fmt = date_paragraph.paragraph_format
    date_fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date_fmt.space_before = Pt(18)
    date_fmt.space_after = Pt(0)
    date_fmt.line_spacing = 1.5
    city_run = date_paragraph.add_run(city)
    apply_run_font(city_run, size=12)
    if is_placeholder(city):
        city_run.font.highlight_color = WD_COLOR_INDEX.YELLOW
    if date_text:
        date_run = date_paragraph.add_run(f", {date_text}")
        apply_run_font(date_run, size=12)


def add_toc(
    doc: Document,
    headings: list[HeadingEntry],
    page_numbers: dict[str, int] | None,
) -> None:
    """Inserta la tabla de contenido con enlaces internos y campos PAGEREF.

    Los numeros de pagina se precalculan con Word (solo lectura) y se guardan como resultado
    en cache de cada campo PAGEREF, de modo que la tabla se ve completa sin abrir Word.
    """
    heading = doc.add_paragraph(style="TOC Heading")
    heading_run = heading.add_run("TABLA DE CONTENIDO")
    apply_run_font(heading_run, size=12, bold=True)

    for entry in headings:
        style_name = f"Contenido {entry.level}"
        paragraph = doc.add_paragraph(style=style_name)
        add_internal_hyperlink(paragraph, entry.text, entry.bookmark, style=style_name)
        tab_run = paragraph.add_run()
        apply_run_font(
            tab_run,
            size=12,
            bold=entry.level == 1,
            italic=entry.level == 3,
        )
        tab_run.add_tab()
        page_number = page_numbers.get(entry.bookmark, 0) if page_numbers else 0
        add_field(
            paragraph,
            f"PAGEREF {entry.bookmark} \\h",
            str(page_number),
            size=12,
            bold=entry.level == 1,
            italic=entry.level == 3,
        )


def add_article_header(doc: Document, title: str, meta_lines: list[str]) -> None:
    """Agrega titulo, autores y metadatos del articulo despues de la tabla de contenido."""
    title_paragraph = doc.add_paragraph(style="Title")
    title_paragraph.paragraph_format.page_break_before = True
    title_run = title_paragraph.add_run(title)
    apply_run_font(title_run, size=16, bold=True)

    subtitle_paragraph = doc.add_paragraph()
    subtitle_fmt = subtitle_paragraph.paragraph_format
    subtitle_fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_fmt.space_before = Pt(0)
    subtitle_fmt.space_after = Pt(8)
    subtitle_fmt.line_spacing = 1.5
    subtitle_run = subtitle_paragraph.add_run(COVER_PLACEHOLDERS["subtitulo"])
    apply_run_font(subtitle_run, size=12, italic=True)

    meta_parts: list[str] = []
    for line in meta_lines:
        for part in re.split(r"\s+·\s+(?=\*\*)", line):
            part = part.strip()
            if part.startswith("**Autores:**"):
                part = part[len("**Autores:**") :].strip()
            if part:
                meta_parts.append(part)
    for index, line in enumerate(meta_parts):
        paragraph = doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(2 if index < len(meta_parts) - 1 else 14)
        fmt.line_spacing = 1.5
        append_inline(paragraph, line, size=12)


def cm_to_twips(value_cm: float) -> int:
    """Convierte centimetros a twips (1/1440 de pulgada)."""
    return int(round(value_cm / 2.54 * 1440))


def set_table_borders(table, *, color: str, size: int = 4) -> None:
    """Define bordes uniformes para una tabla."""
    tbl_pr = table._tbl.tblPr
    existing = tbl_pr.find(qn("w:tblBorders"))
    if existing is not None:
        tbl_pr.remove(existing)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), str(size))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tbl_pr.insert_element_before(
        borders,
        "w:shd",
        "w:tblLayout",
        "w:tblCellMar",
        "w:tblLook",
        "w:tblCaption",
        "w:tblDescription",
    )


def set_table_cell_margins(table, *, top: int, left: int, bottom: int, right: int) -> None:
    """Configura margenes internos de las celdas (en twips)."""
    tbl_pr = table._tbl.tblPr
    existing = tbl_pr.find(qn("w:tblCellMar"))
    if existing is not None:
        tbl_pr.remove(existing)
    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tbl_pr.insert_element_before(margins, "w:tblLook", "w:tblCaption", "w:tblDescription")


def set_table_fixed_width(table, widths_cm: list[float]) -> None:
    """Fija el ancho total, la grilla y el ancho de cada celda."""
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    total_twips = sum(cm_to_twips(width) for width in widths_cm)
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.insert_element_before(
            tbl_w,
            "w:jc",
            "w:tblCellSpacing",
            "w:tblInd",
            "w:tblBorders",
            "w:shd",
            "w:tblLayout",
            "w:tblCellMar",
            "w:tblLook",
            "w:tblCaption",
            "w:tblDescription",
        )
    tbl_w.set(qn("w:w"), str(total_twips))
    tbl_w.set(qn("w:type"), "dxa")
    for grid_col, width in zip(tbl.tblGrid.gridCol_lst, widths_cm, strict=True):
        grid_col.set(qn("w:w"), str(cm_to_twips(width)))
    for row in table.rows:
        for cell, width in zip(row.cells, widths_cm, strict=True):
            cell.width = Cm(width)


def set_row_properties(row, *, header: bool = False, cant_split: bool = True) -> None:
    """Evita que una fila se parta y repite el encabezado si corresponde."""
    tr_pr = row._tr.get_or_add_trPr()
    if cant_split:
        tr_pr.append(OxmlElement("w:cantSplit"))
    if header:
        tr_pr.append(OxmlElement("w:tblHeader"))


def shade_cell(cell, fill: str) -> None:
    """Aplica sombreado de fondo a una celda."""
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in tc_pr.findall(qn("w:shd")):
        tc_pr.remove(old)
    shading = OxmlElement("w:shd")
    shading.set(qn("w:val"), "clear")
    shading.set(qn("w:color"), "auto")
    shading.set(qn("w:fill"), fill)
    tc_pr.insert_element_before(
        shading,
        "w:noWrap",
        "w:tcMar",
        "w:textDirection",
        "w:tcFitText",
        "w:vAlign",
        "w:hideMark",
        "w:headers",
        "w:cellIns",
        "w:cellDel",
        "w:cellMerge",
        "w:tcPrChange",
    )


def add_spacer(doc: Document, *, height_pt: float = 4) -> None:
    """Agrega un párrafo vacio de altura fija para separar tablas y codigo."""
    paragraph = doc.add_paragraph()
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(0)
    fmt.space_after = Pt(0)
    fmt.line_spacing = Pt(height_pt)
    fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT


class Renderer:
    """Recorre los bloques Markdown y construye el cuerpo del documento."""

    def __init__(self, doc: Document, source_dir: Path, headings: list[HeadingEntry]) -> None:
        self.doc = doc
        self.source_dir = source_dir
        self.headings = headings
        self.heading_index = 0
        self.mermaid_index = 0
        self.figure_count = 0
        self.table_count = 0

    def render(self, blocks: list[Block]) -> None:
        index = 0
        while index < len(blocks):
            block = blocks[index]
            if block.kind == "heading":
                self._add_heading(block.text, block.level)
            elif block.kind == "paragraph":
                self._add_paragraph(block.text)
            elif block.kind == "list":
                self._add_list(block)
            elif block.kind == "code":
                if block.lang == "mermaid":
                    caption, index = self._take_caption(blocks, index + 1)
                    if self.mermaid_index >= len(MERMAID_FIGURES):
                        raise ValueError("Hay más bloques Mermaid que figuras pre-renderizadas")
                    image_path = MERMAID_FIGURES[self.mermaid_index]
                    self.mermaid_index += 1
                    self._add_figure(image_path, caption, alt=None)
                else:
                    self._add_code_block(block.text)
            elif block.kind == "image":
                image_path = (self.source_dir / block.path).resolve()
                if not image_path.exists():
                    raise FileNotFoundError(f"No existe la imagen referenciada: {image_path}")
                caption, index = self._take_caption(blocks, index + 1, fallback_alt=block.alt)
                self._add_figure(image_path, caption, alt=block.alt)
            elif block.kind == "table":
                self._add_table(block)
            elif block.kind == "blockquote":
                if not block.text.startswith("**Nota para el equipo:**"):
                    self._add_blockquote(block.text)
            else:
                raise ValueError(f"Tipo de bloque no soportado: {block.kind}")
            index += 1

    def _take_caption(
        self, blocks: list[Block], start: int, fallback_alt: str | None = None
    ) -> tuple[str, int]:
        """Consume el párrafo de pie de figura que sigue a una imagen o diagrama."""
        if (
            start < len(blocks)
            and blocks[start].kind == "paragraph"
            and blocks[start].text.strip().startswith("*Fig.")
        ):
            return blocks[start].text.strip(), start
        number = self.figure_count + 1
        if fallback_alt:
            return f"*Fig. {number}. {fallback_alt}.*", start - 1
        raise ValueError(f"Falta el pie de la figura {number} despues del diagrama Mermaid")

    def _add_heading(self, text: str, level: int) -> None:
        display = text.upper() if level == 1 else text
        if self.heading_index >= len(self.headings):
            raise ValueError(f"Titulo sin marcador asignado: {display}")
        entry = self.headings[self.heading_index]
        if entry.level != level or entry.text != display:
            raise ValueError(f"Los titulos no coinciden con la tabla de contenido: {display}")
        self.heading_index += 1

        paragraph = self.doc.add_paragraph(style=f"Heading {level}")
        paragraph.paragraph_format.keep_with_next = True
        paragraph.paragraph_format.keep_together = True
        run = paragraph.add_run(display)
        apply_run_font(run, size=12, bold=True, italic=level == 3)
        add_bookmark(paragraph, entry.bookmark, self.heading_index)

    def _add_paragraph(self, text: str) -> None:
        text = text.strip()
        if TABLE_CAPTION_RE.match(text):
            paragraph = self.doc.add_paragraph(style="Titulo de tabla")
            paragraph.paragraph_format.keep_with_next = True
            append_inline(paragraph, text, size=12)
            return
        reference_match = REFERENCE_RE.match(text)
        if reference_match:
            paragraph = self.doc.add_paragraph()
            fmt = paragraph.paragraph_format
            fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            fmt.left_indent = Cm(0.85)
            fmt.first_line_indent = Cm(-0.85)
            fmt.tab_stops.add_tab_stop(Cm(0.85), WD_TAB_ALIGNMENT.LEFT)
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(6)
            fmt.line_spacing = 1.5
            fmt.widow_control = True
            append_inline(
                paragraph,
                f"{reference_match.group(1)}\t{reference_match.group(2)}",
                size=12,
            )
            return
        paragraph = self.doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        fmt.space_before = Pt(0)
        fmt.space_after = Pt(6)
        fmt.line_spacing = 1.5
        fmt.widow_control = True
        append_inline(paragraph, text, size=12)

    def _add_list(self, block: Block) -> None:
        for number, item in enumerate(block.items, start=1):
            marker = f"{number}." if block.ordered else "•"
            paragraph = self.doc.add_paragraph()
            fmt = paragraph.paragraph_format
            fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            fmt.left_indent = Cm(0.75)
            fmt.first_line_indent = Cm(-0.75)
            fmt.tab_stops.add_tab_stop(Cm(0.75), WD_TAB_ALIGNMENT.LEFT)
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(3)
            fmt.line_spacing = 1.5
            fmt.widow_control = True
            append_inline(paragraph, f"{marker}\t{item}", size=12)

    def _add_blockquote(self, text: str) -> None:
        paragraph = self.doc.add_paragraph()
        fmt = paragraph.paragraph_format
        fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        fmt.left_indent = Cm(0.75)
        fmt.right_indent = Cm(0.75)
        fmt.space_before = Pt(6)
        fmt.space_after = Pt(6)
        fmt.line_spacing = 1.5
        append_inline(paragraph, text, size=12, base_italic=True)

    def _add_figure(self, image_path: Path, caption: str, *, alt: str | None) -> None:
        number = self.figure_count + 1
        if not caption.startswith(f"*Fig. {number}."):
            raise ValueError(f"La figura {number} debe tener el pie '*Fig. {number}.'")
        self.figure_count = number
        with Image.open(image_path) as image:
            width_px, height_px = image.size
        scale = min(MAX_FIGURE_WIDTH_CM / width_px, MAX_FIGURE_HEIGHT_CM / height_px)
        width_cm = width_px * scale
        height_cm = height_px * scale

        image_paragraph = self.doc.add_paragraph()
        fmt = image_paragraph.paragraph_format
        fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fmt.space_before = Pt(6)
        fmt.space_after = Pt(0)
        fmt.line_spacing = 1.0
        fmt.keep_with_next = True
        fmt.keep_together = True
        run = image_paragraph.add_run()
        shape = run.add_picture(str(image_path), width=Cm(width_cm), height=Cm(height_cm))
        alt_text = alt or plain_text(caption)
        doc_pr = shape._inline.docPr
        doc_pr.set("descr", alt_text)
        doc_pr.set("title", alt_text)

        caption_paragraph = self.doc.add_paragraph(style="Pie de figura")
        caption_fmt = caption_paragraph.paragraph_format
        caption_fmt.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption_fmt.space_before = Pt(4)
        caption_fmt.space_after = Pt(12)
        caption_fmt.line_spacing = 1.5
        caption_fmt.keep_together = True
        append_inline(caption_paragraph, caption, size=12)

    def _add_code_block(self, code: str) -> None:
        table = self.doc.add_table(rows=1, cols=1)
        table.style = self.doc.styles["Table Grid"]
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        widths = [CONTENT_WIDTH_CM]
        set_table_fixed_width(table, widths)
        set_table_borders(table, color=CODE_BORDER_COLOR, size=4)
        set_table_cell_margins(table, top=90, left=130, bottom=90, right=130)
        set_row_properties(table.rows[0], header=False, cant_split=True)
        cell = table.cell(0, 0)
        shade_cell(cell, CODE_FILL)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        lines = code.splitlines() or [""]
        for line_index, line in enumerate(lines):
            if line_index == 0:
                paragraph = cell.paragraphs[0]
                paragraph.style = self.doc.styles["Codigo Informe"]
            else:
                paragraph = cell.add_paragraph(style="Codigo Informe")
            fmt = paragraph.paragraph_format
            fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
            fmt.space_before = Pt(0)
            fmt.space_after = Pt(0)
            fmt.line_spacing = 1.0
            if line:
                run = paragraph.add_run(line)
                apply_run_font(run, size=10, color=CODE_BLOCK_COLOR)
                run.font.no_proof = True
        add_spacer(self.doc, height_pt=6)

    def _add_table(self, block: Block) -> None:
        self.table_count += 1
        table_number = self.table_count
        columns = len(block.header)
        widths = TABLE_WIDTHS_CM.get(table_number, [round(CONTENT_WIDTH_CM / columns, 2)] * columns)
        if len(widths) != columns:
            widths = [round(CONTENT_WIDTH_CM / columns, 2)] * columns
        centered = TABLE_CENTERED_COLUMNS.get(table_number, set())

        table = self.doc.add_table(rows=len(block.rows) + 1, cols=columns)
        table.style = self.doc.styles["Table Grid"]
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        set_table_fixed_width(table, widths)
        set_table_borders(table, color=TABLE_BORDER_COLOR, size=4)
        set_table_cell_margins(table, top=35, left=85, bottom=35, right=85)

        for row_index, row in enumerate(table.rows):
            is_header = row_index == 0
            set_row_properties(row, header=is_header, cant_split=True)
            if is_header:
                source_cells = block.header
                is_total = False
            else:
                raw_row = block.rows[row_index - 1]
                source_cells = raw_row + [""] * (columns - len(raw_row))
                is_total = bool(raw_row) and raw_row[0].strip("* ").lower().startswith("total")
            for column_index, cell in enumerate(row.cells):
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if is_header:
                    shade_cell(cell, TABLE_HEADER_FILL)
                elif is_total:
                    shade_cell(cell, TABLE_TOTAL_FILL)
                paragraph = cell.paragraphs[0]
                paragraph.style = self.doc.styles["Tabla Informe"]
                fmt = paragraph.paragraph_format
                fmt.alignment = (
                    WD_ALIGN_PARAGRAPH.CENTER
                    if column_index in centered
                    else WD_ALIGN_PARAGRAPH.LEFT
                )
                fmt.space_before = Pt(1)
                fmt.space_after = Pt(1)
                fmt.line_spacing = 1.0
                append_inline(
                    paragraph,
                    source_cells[column_index],
                    size=10,
                    base_bold=is_header or is_total,
                )
        add_spacer(self.doc, height_pt=6)


def compose_document(
    source_path: Path,
    page_numbers: dict[str, int] | None,
) -> tuple[Document, Renderer, list[HeadingEntry]]:
    """Compone el documento completo en memoria con los numeros de pagina dados."""
    lines = source_path.read_text(encoding="utf-8-sig").splitlines()
    title, meta_lines, body_lines = split_front_matter(lines)
    blocks = parse_blocks(body_lines)
    headings = collect_headings(blocks)

    doc = Document()
    configure_styles(doc)
    cover_section = doc.sections[0]
    configure_section(cover_section)
    set_vertical_alignment(cover_section, "center")
    add_cover(doc, title, meta_lines)

    paragraphs_before = len(doc.paragraphs)
    main_section = doc.add_section(1)  # WD_SECTION.NEW_PAGE
    if (
        len(doc.paragraphs) > paragraphs_before
        and doc.paragraphs[-1]._p.pPr is not None
        and doc.paragraphs[-1]._p.pPr.sectPr is not None
    ):
        break_paragraph = doc.paragraphs[-1]
        break_fmt = break_paragraph.paragraph_format
        break_fmt.space_before = Pt(0)
        break_fmt.space_after = Pt(0)
        break_fmt.line_spacing = Pt(1)
    configure_section(main_section)
    set_vertical_alignment(main_section, "top")
    set_page_number_start(main_section, 1)
    add_page_number_footer(main_section)

    add_toc(doc, headings, page_numbers)
    add_article_header(doc, title, meta_lines)
    renderer = Renderer(doc, source_path.parent, headings)
    renderer.render(blocks)

    if renderer.heading_index != len(headings):
        raise ValueError(
            f"Se recolectaron {len(headings)} titulos y se renderizaron {renderer.heading_index}"
        )
    if renderer.mermaid_index != len(MERMAID_FIGURES):
        raise ValueError(
            f"Se esperaban {len(MERMAID_FIGURES)} diagramas Mermaid y se procesaron "
            f"{renderer.mermaid_index}"
        )

    properties = doc.core_properties
    properties.title = title
    properties.subject = "Calidad de Software — Proyecto"
    properties.author = ", ".join(extract_authors(meta_lines))
    properties.last_modified_by = "Equipo PetFood"
    properties.keywords = "PetFood, calidad de software, ISO 9001, ISO/IEC 27001, ISO/IEC 25010"
    properties.comments = "Generado con scripts/build_informe_docx.py"
    properties.category = "Documento academico"
    properties.language = "es-CO"
    properties.created = datetime(2026, 12, 28, 12, 0, 0)
    properties.modified = datetime(2026, 12, 28, 12, 0, 0)
    return doc, renderer, headings


def build_document(
    source_path: Path,
    output_path: Path,
    *,
    skip_word: bool = False,
) -> dict[str, object]:
    """Construye el .docx con la tabla de contenido paginada y lo valida.

    Si Word esta disponible en Windows, se abre el archivo en solo lectura para leer la pagina
    real de cada marcador y se recompone el documento con esos numeros como cache de los campos
    PAGEREF. El archivo no se guarda desde Word, por lo que no se le agregan artefactos externos.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    page_numbers: dict[str, int] | None = None
    toc_ready = False
    max_attempts = 1 if skip_word else 4
    for _ in range(max_attempts):
        doc, renderer, headings = compose_document(source_path, page_numbers)
        if renderer.table_count != EXPECTED_DATA_TABLES:
            raise ValueError(
                f"Se generaron {renderer.table_count} tablas de datos; se esperaban "
                f"{EXPECTED_DATA_TABLES}. Ajusta TABLE_WIDTHS_CM."
            )
        doc.save(str(output_path))
        if skip_word:
            break
        computed = compute_pages_with_word(output_path)
        if computed is None:
            print(
                "Aviso: no se pudo leer la paginacion con Word; la tabla de contenido queda "
                "con paginas en 0. Abre el documento en Word y pulsa F9.",
                file=sys.stderr,
            )
            break
        missing = [entry.bookmark for entry in headings if entry.bookmark not in computed]
        if missing:
            print(
                f"Aviso: Word no devolvio la pagina de {missing[:3]}; la tabla de contenido "
                "queda incompleta.",
                file=sys.stderr,
            )
            break
        if page_numbers == computed:
            toc_ready = True
            break
        page_numbers = computed
    else:
        print(
            "Aviso: la paginacion no se estabilizo tras varios intentos; revisa la tabla "
            "de contenido en Word (F9).",
            file=sys.stderr,
        )

    summary = validate_document(output_path, require_toc=toc_ready)
    summary["toc_actualizada"] = toc_ready
    return summary


# ---------------------------------------------------------------------------
# Paginacion de la tabla de contenido con Word (solo lectura, sin guardar)
# ---------------------------------------------------------------------------

WORD_PAGES_SCRIPT = r"""
$ErrorActionPreference = "Stop"
$path = $env:PETFOOD_DOCX_PATH
if (-not (Test-Path -LiteralPath $path)) { throw "No existe el documento: $path" }
$word = New-Object -ComObject Word.Application
try {
    $word.Visible = $false
    $word.DisplayAlerts = 0
    $doc = $word.Documents.Open($path, $false, $true)
    try {
        $doc.Repaginate()
        foreach ($b in $doc.Bookmarks) {
            if ($b.Name -like "TocPetFood*") {
                $adjusted = $b.Range.Information(1)
                $physical = $b.Range.Information(3)
                Write-Output ("{0}={1};{2}" -f $b.Name, $adjusted, $physical)
            }
        }
    } finally {
        $doc.Close(0)
    }
} finally {
    $word.Quit()
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word)
}
"""


def compute_pages_with_word(path: Path) -> dict[str, int] | None:
    """Lee en Word (solo lectura) la pagina de cada marcador de titulo.

    Devuelve {marcador: pagina_ajustada}. La pagina ajustada es la numeracion que muestra el
    pie de pagina (reiniciada en 1 despues de la portada).
    """
    if os.name != "nt":
        return None
    env = os.environ.copy()
    env["PETFOOD_DOCX_PATH"] = str(path.resolve())
    try:
        result = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                WORD_PAGES_SCRIPT,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=240,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        print(result.stdout, file=sys.stderr)
        print(result.stderr, file=sys.stderr)
        return None
    pages: dict[str, int] = {}
    for line in result.stdout.splitlines():
        if "=" not in line:
            continue
        name, _, values = line.strip().partition("=")
        adjusted = values.split(";", 1)[0]
        if name.startswith(BOOKMARK_PREFIX) and adjusted.isdigit():
            pages[name] = int(adjusted)
    return pages or None


# ---------------------------------------------------------------------------
# Validacion del .docx
# ---------------------------------------------------------------------------


def _effective_line_spacing(paragraph: Paragraph) -> float | object | None:
    """Obtiene el interlineado efectivo recorriendo la cadena de estilos."""
    fmt = paragraph.paragraph_format
    if fmt.line_spacing is not None:
        return fmt.line_spacing
    style = paragraph.style
    visited: set[str] = set()
    while style is not None and style.style_id not in visited:
        visited.add(style.style_id)
        if style.paragraph_format.line_spacing is not None:
            return style.paragraph_format.line_spacing
        style = style.base_style
    return None


def _effective_run_font(run: Run, paragraph: Paragraph) -> tuple[str | None, float | None]:
    """Obtiene fuente y tamano efectivos de un run (directo o por estilo)."""
    name = run.font.name
    size = run.font.size.pt if run.font.size is not None else None
    if name is not None and size is not None:
        return name, size
    style = paragraph.style
    visited: set[str] = set()
    while style is not None and style.style_id not in visited:
        visited.add(style.style_id)
        if name is None and style.font.name is not None:
            name = style.font.name
        if size is None and style.font.size is not None:
            size = style.font.size.pt
        if name is not None and size is not None:
            break
        style = style.base_style
    if name is None:
        name = "Arial"
    return name, size


def _iter_table_paragraphs(table):
    """Recorre los párrafos de una tabla (incluidas celdas combinadas)."""
    for row in table.rows:
        for cell in row.cells:
            yield from cell.paragraphs


def _xml_fonts(xml_bytes: bytes) -> set[str]:
    """Devuelve los nombres de fuente declarados en un XML de Word."""
    root = etree.fromstring(xml_bytes)
    names: set[str] = set()
    for rfonts in root.iter(qn("w:rFonts")):
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            value = rfonts.get(qn(attr))
            if value:
                names.add(value)
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            themed = rfonts.get(qn(attr))
            if themed and not themed.startswith("minor") and not themed.startswith("major"):
                names.add(themed)
    return names


def _has_drawing(paragraph: Paragraph) -> bool:
    return bool(paragraph._p.findall(".//" + qn("w:drawing")))


def _footer_reference(section) -> bool:
    return section._sectPr.find(qn("w:footerReference")) is not None


def validate_document(
    path: Path,
    *,
    require_toc: bool = False,
    expected_figures: int = EXPECTED_FIGURES,
    expected_tables: int = EXPECTED_DATA_TABLES,
    expected_references: int = EXPECTED_REFERENCES,
) -> dict[str, object]:
    """Verifica el formato del .docx y devuelve un resumen con los conteos."""
    doc = Document(str(path))
    issues: list[str] = []

    def check(condition: bool, message: str) -> None:
        if not condition:
            issues.append(message)

    # 1. Secciones, portada y margenes.
    check(len(doc.sections) == 2, f"Se esperaban 2 secciones y hay {len(doc.sections)}")
    for number, section in enumerate(doc.sections, start=1):
        check(abs(section.left_margin.cm - MARGIN_CM) < 0.01, f"Margen izquierdo S{number}")
        check(abs(section.right_margin.cm - MARGIN_CM) < 0.01, f"Margen derecho S{number}")
        check(abs(section.top_margin.cm - MARGIN_CM) < 0.01, f"Margen superior S{number}")
        check(abs(section.bottom_margin.cm - MARGIN_CM) < 0.01, f"Margen inferior S{number}")
        check(abs(section.page_width.cm - PAGE_WIDTH_CM) < 0.01, f"Ancho S{number}")
        check(abs(section.page_height.cm - PAGE_HEIGHT_CM) < 0.01, f"Alto S{number}")
    check(not _footer_reference(doc.sections[0]), "La portada no debe tener pie de pagina")
    check(_footer_reference(doc.sections[1]), "La seccion principal debe tener pie de pagina")
    pg_num = doc.sections[1]._sectPr.find(qn("w:pgNumType"))
    check(
        pg_num is not None and pg_num.get(qn("w:start")) == "1",
        "La numeracion debe reiniciar en 1 despues de la portada",
    )
    footer_text = " ".join(p.text for p in doc.sections[1].footer.paragraphs)
    check("1" in footer_text, "El pie de pagina debe incluir el campo PAGE")
    cover_paragraphs = []
    for paragraph in doc.paragraphs:
        cover_paragraphs.append(paragraph)
        if paragraph._p.pPr is not None and paragraph._p.pPr.sectPr is not None:
            break
    cover_text = "\n".join(p.text for p in cover_paragraphs)
    check(
        COVER_PLACEHOLDERS["institucion"] in cover_text
        and COVER_PLACEHOLDERS["programa"] in cover_text
        and "Autores" in cover_text
        and "Docente" in cover_text,
        "La portada debe incluir institucion, programa, autores y docente",
    )

    # 2. Estilos base y jerarquia de titulos.
    normal = doc.styles["Normal"]
    check(normal.font.name == FONT_NAME, "Normal debe usar Arial")
    check(normal.font.size == Pt(12), "Normal debe ser Arial 12")
    check(normal.paragraph_format.line_spacing == 1.5, "Normal debe tener interlineado 1,5")

    for level in (1, 2, 3):
        style = doc.styles[f"Heading {level}"]
        check(style.font.name == FONT_NAME, f"Heading {level} debe usar Arial")
        check(style.font.size == Pt(12), f"Heading {level} debe ser Arial 12")
        check(bool(style.font.bold), f"Heading {level} debe ser negrita")
        check(
            bool(style.font.italic) == (level == 3),
            f"Heading {level}: cursiva solo para el nivel 3",
        )
        check(
            style.paragraph_format.line_spacing == 1.5,
            f"Heading {level} debe tener interlineado 1,5",
        )
        expected_alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
        check(
            style.paragraph_format.alignment == expected_alignment,
            f"Heading {level} con alineacion incorrecta",
        )

    heading_counts = {1: 0, 2: 0, 3: 0}
    for paragraph in doc.paragraphs:
        style_name = paragraph.style.name if paragraph.style is not None else ""
        if style_name.startswith("Heading "):
            try:
                level = int(style_name.split()[-1])
            except ValueError:
                continue
            if level in heading_counts:
                heading_counts[level] += 1
    check(heading_counts[1] >= 4, "Faltan titulos de nivel 1 (capitulos)")
    check(heading_counts[2] >= 5, "Faltan titulos de nivel 2 (subsecciones)")

    # 3. Interlineado 1,5 en todos los párrafos de texto del cuerpo.
    spacing_issues: list[str] = []
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if not text or _has_drawing(paragraph):
            continue
        spacing = _effective_line_spacing(paragraph)
        if not isinstance(spacing, float) or abs(spacing - 1.5) > 0.01:
            spacing_issues.append(f"{paragraph.style.name}: {spacing!r} -> {text[:50]!r}")
    check(not spacing_issues, f"Interlineado distinto de 1,5: {spacing_issues[:4]}")

    # 4. Figuras centradas con pie numerado.
    figure_captions: list[str] = []
    body_paragraphs = doc.paragraphs
    for index, paragraph in enumerate(body_paragraphs):
        if not _has_drawing(paragraph):
            continue
        check(
            paragraph.alignment == WD_ALIGN_PARAGRAPH.CENTER,
            "Las figuras deben estar centradas",
        )
        next_paragraph = body_paragraphs[index + 1] if index + 1 < len(body_paragraphs) else None
        if next_paragraph is None:
            check(False, "Figura sin pie de figura")
            continue
        caption_text = next_paragraph.text.strip()
        figure_captions.append(caption_text)
        check(
            next_paragraph.style.name == "Pie de figura",
            "El pie de figura debe usar el estilo 'Pie de figura'",
        )
        check(
            next_paragraph.alignment == WD_ALIGN_PARAGRAPH.CENTER,
            "El pie de figura debe estar centrado",
        )
        check(caption_text.startswith("Fig. "), f"Pie de figura invalido: {caption_text[:40]!r}")
    check(
        len(doc.inline_shapes) == expected_figures,
        f"Se esperaban {expected_figures} figuras y hay {len(doc.inline_shapes)}",
    )
    for number, caption in enumerate(figure_captions, start=1):
        check(
            caption.startswith(f"Fig. {number}."),
            f"La figura {number} tiene pie fuera de orden: {caption[:40]!r}",
        )
    check(
        all(shape._inline.docPr.get("descr") for shape in doc.inline_shapes),
        "Todas las figuras deben tener texto alternativo",
    )

    # 5. Tablas: datos en Arial 10 con encabezado repetido; codigo en Arial 10.
    data_tables = 0
    code_tables = 0
    for table in doc.tables:
        is_code_table = len(table.rows) == 1 and len(table.columns) == 1
        if is_code_table:
            code_tables += 1
        else:
            data_tables += 1
            header_flag = table.rows[0]._tr.trPr
            check(
                header_flag is not None and header_flag.find(qn("w:tblHeader")) is not None,
                "Las tablas de datos deben repetir el encabezado",
            )
        for paragraph in _iter_table_paragraphs(table):
            text = paragraph.text.strip()
            if not text:
                continue
            spacing = _effective_line_spacing(paragraph)
            check(
                isinstance(spacing, float) and abs(spacing - 1.0) <= 0.001,
                f"Tabla/codigo con interlineado distinto de sencillo: {text[:40]!r}",
            )
            for run in paragraph.runs:
                font_name, font_size = _effective_run_font(run, paragraph)
                check(font_name == FONT_NAME, f"Tabla/codigo con fuente {font_name!r}")
                check(font_size == 10, f"Tabla/codigo con tamano {font_size!r}")
    check(
        data_tables == expected_tables,
        f"Se esperaban {expected_tables} tablas de datos y hay {data_tables}",
    )
    check(code_tables >= 2, "Faltan tablas de bloque de codigo")

    # 6. Referencias con hipervínculos externos.
    external_targets = {
        rel_id: rel.target_ref
        for rel_id, rel in doc.part.rels.items()
        if rel.reltype == RT.HYPERLINK and rel.is_external
    }
    reference_paragraphs: dict[int, Paragraph] = {}
    for paragraph in doc.paragraphs:
        match = re.match(r"^\[(\d+)\]\s", paragraph.text)
        if match:
            reference_paragraphs[int(match.group(1))] = paragraph
    check(
        len(reference_paragraphs) == expected_references,
        f"Se esperaban {expected_references} referencias y hay {len(reference_paragraphs)}",
    )
    for number in range(1, expected_references + 1):
        paragraph = reference_paragraphs.get(number)
        if paragraph is None:
            continue
        links = paragraph._p.findall(qn("w:hyperlink"))
        target_urls = [
            external_targets.get(link.get(qn("r:id")), "") for link in links if link.get(qn("r:id"))
        ]
        check(
            any(url.startswith(("http://", "https://")) for url in target_urls),
            f"La referencia [{number}] no tiene hipervínculo externo",
        )

    # 7. Texto: sin marcas Markdown residuales.
    body_text_parts = [paragraph.text for paragraph in doc.paragraphs]
    for table in doc.tables:
        for paragraph in _iter_table_paragraphs(table):
            body_text_parts.append(paragraph.text)
    all_text = "\n".join(body_text_parts)
    for artifact in ("**", "](", "<https://", "<http://", "`"):
        check(artifact not in all_text, f"Quedan marcas Markdown sin convertir: {artifact!r}")

    # 8. Solo Arial en todo el paquete (estilos, documento y pies).
    package_fonts: set[str] = set()
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if re.match(r"word/(document|styles|footer\d*|header\d*)\.xml$", name):
                package_fonts |= _xml_fonts(archive.read(name))
    unexpected_fonts = package_fonts - {FONT_NAME}
    check(not unexpected_fonts, f"Fuentes distintas de Arial en el paquete: {unexpected_fonts}")

    # 9. Marcadores resaltados (incluye portada, cuerpo y tablas).
    highlighted = 0
    unhighlighted_placeholders: list[str] = []
    for paragraph in [*doc.paragraphs, *(p for t in doc.tables for p in _iter_table_paragraphs(t))]:
        for run in paragraph.runs:
            if run.font.highlight_color == WD_COLOR_INDEX.YELLOW:
                highlighted += 1
            elif is_placeholder(run.text):
                unhighlighted_placeholders.append(run.text.strip())
    check(
        not unhighlighted_placeholders,
        f"Marcadores pendientes sin resaltar: {unhighlighted_placeholders[:4]}",
    )

    # 10. Tabla de contenido: una entrada por titulo, enlace interno y pagina.
    toc_entries = [
        paragraph
        for paragraph in doc.paragraphs
        if paragraph.style is not None
        and paragraph.style.name in {"Contenido 1", "Contenido 2", "Contenido 3"}
    ]
    expected_toc_entries = sum(heading_counts.values())
    check(
        len(toc_entries) == expected_toc_entries,
        f"La tabla de contenido tiene {len(toc_entries)} entradas y hay "
        f"{expected_toc_entries} titulos",
    )
    toc_pages: list[int] = []
    for paragraph in toc_entries:
        text = paragraph.text.strip()
        check(
            paragraph._p.find(qn("w:hyperlink")) is not None,
            f"Entrada de tabla de contenido sin enlace interno: {text[:40]!r}",
        )
        match = re.search(r"(\d+)\s*$", text)
        check(
            match is not None,
            f"Entrada de tabla de contenido sin numero de pagina: {text[:50]!r}",
        )
        if match is not None:
            toc_pages.append(int(match.group(1)))
    toc_text = "\n".join(paragraph.text for paragraph in toc_entries)
    check(
        "CAPÍTULO 1: ANTEPROYECTO" in toc_text
        and "CAPÍTULO 2: APLICACIÓN" in toc_text
        and "CAPÍTULO 3: CONCLUSIONES" in toc_text
        and "REFERENCIAS" in toc_text,
        "La tabla de contenido no contiene los capitulos esperados",
    )
    if require_toc:
        check(
            len(toc_pages) == len(toc_entries) and all(page >= 1 for page in toc_pages),
            "La tabla de contenido tiene paginas sin calcular (0)",
        )
        check(
            toc_pages == sorted(toc_pages), "Las paginas de la tabla de contenido no son crecientes"
        )

    if issues:
        details = "\n  - ".join(issues)
        raise ValueError(f"El documento no cumple el formato del proyecto:\n  - {details}")

    return {
        "archivo": str(path),
        "tamano_kb": round(path.stat().st_size / 1024, 1),
        "secciones": len(doc.sections),
        "parrafos": len(doc.paragraphs),
        "titulos": heading_counts,
        "entradas_toc": len(toc_entries),
        "paginas_toc": f"{toc_pages[0]}–{toc_pages[-1]}" if toc_pages else "0",
        "figuras": len(doc.inline_shapes),
        "tablas_datos": data_tables,
        "tablas_codigo": code_tables,
        "referencias_con_enlace": expected_references,
        "hipervínculos_externos": len(external_targets),
        "marcadores_resaltados": highlighted,
        "fuentes": sorted(package_fonts),
    }


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada de la linea de comandos."""
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(
        description="Genera y valida el Proyecto PetFood en formato .docx"
    )
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--skip-word",
        action="store_true",
        help="No consulta Word para calcular las paginas de la tabla de contenido",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Solo valida el archivo de salida existente, sin regenerarlo",
    )
    args = parser.parse_args(argv)

    if args.validate:
        if not args.output.exists():
            print(f"No existe el documento a validar: {args.output}", file=sys.stderr)
            return 1
        summary = validate_document(args.output, require_toc=True)
    else:
        summary = build_document(
            args.source.resolve(),
            args.output.resolve(),
            skip_word=args.skip_word,
        )
    for key, value in summary.items():
        print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
