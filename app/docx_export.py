"""Generate editable Word (.docx) documents using Python's standard library."""
from io import BytesIO
import re
from xml.sax.saxutils import escape
import zipfile

from pydantic import BaseModel, Field

MAX_SECTIONS = 100
MAX_LINES_PER_SECTION = 200
MAX_PARTS_PER_LINE = 100
MAX_PART_CHARS = 8_000


class DocxPart(BaseModel):
    text: str = Field(default="", max_length=MAX_PART_CHARS)
    blank: bool = False


class DocxSection(BaseModel):
    kind: str = "p"
    heading: str | None = Field(default=None, max_length=200)
    lines: list[list[DocxPart]] = Field(default_factory=list, max_length=MAX_LINES_PER_SECTION)


class DocxExportRequest(BaseModel):
    title: str = Field(default="Document", max_length=150)
    language: str = "ta"
    sections: list[DocxSection] = Field(default_factory=list, max_length=MAX_SECTIONS)


_CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""


def _font_for(language: str) -> str:
    return {
        "ta": "Noto Sans Tamil",
        "hi": "Noto Sans Devanagari",
        "te": "Noto Sans Telugu",
        "kn": "Noto Sans Kannada",
    }.get(language, "Calibri")


def _run_xml(
    text: str,
    *,
    font: str,
    size_half_pt: int = 22,
    bold: bool = False,
    underline: bool = False,
    highlight: bool = False,
) -> str:
    if not text:
        return ""
    rpr = [f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>']
    rpr.append(f'<w:sz w:val="{size_half_pt}"/><w:szCs w:val="{size_half_pt}"/>')
    if bold:
        rpr.append("<w:b/><w:bCs/>")
    if underline:
        rpr.append('<w:u w:val="single"/>')
    if highlight:
        rpr.append('<w:highlight w:val="yellow"/>')
    safe_text = escape(text)
    return f'<w:r><w:rPr>{"".join(rpr)}</w:rPr><w:t xml:space="preserve">{safe_text}</w:t></w:r>'


def _paragraph_xml(
    runs_xml: str,
    *,
    align: str | None = None,
    space_before: int = 0,
    space_after: int = 120,
    left_indent: int = 0,
) -> str:
    ppr = [f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="276" w:lineRule="auto"/>']
    if align:
        ppr.append(f'<w:jc w:val="{align}"/>')
    if left_indent:
        ppr.append(f'<w:ind w:left="{left_indent}"/>')
    return f'<w:p><w:pPr>{"".join(ppr)}</w:pPr>{runs_xml}</w:p>'


def build_docx(request: DocxExportRequest) -> bytes:
    """Build an OOXML .docx binary from rendered document sections."""
    font = _font_for(request.language)
    paragraphs: list[str] = []
    clause_number = 0

    for section in request.sections:
        if section.heading:
            paragraphs.append(
                _paragraph_xml(
                    _run_xml(section.heading, font=font, size_half_pt=22, bold=True),
                    space_before=160,
                    space_after=80,
                )
            )
        for line in section.lines[:MAX_LINES_PER_SECTION]:
            runs: list[str] = []
            if section.kind == "clauses":
                clause_number += 1
                runs.append(_run_xml(f"{clause_number}. ", font=font, size_half_pt=22, bold=True))

            for part in line[:MAX_PARTS_PER_LINE]:
                is_title = section.kind == "title"
                is_subject = section.kind == "subject"
                runs.append(
                    _run_xml(
                        part.text,
                        font=font,
                        size_half_pt=28 if is_title else 22,
                        bold=is_title or is_subject,
                        underline=part.blank,
                        highlight=part.blank,
                    )
                )

            if section.kind == "title":
                paragraphs.append(
                    _paragraph_xml("".join(runs), align="center", space_before=60, space_after=200)
                )
            elif section.kind in ("signature", "closing"):
                paragraphs.append(
                    _paragraph_xml("".join(runs), space_before=40, space_after=80)
                )
            elif section.kind == "clauses":
                paragraphs.append(
                    _paragraph_xml("".join(runs), space_after=100, left_indent=360)
                )
            else:
                paragraphs.append(_paragraph_xml("".join(runs), space_after=120))

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>"
        f'{"".join(paragraphs)}'
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr>'
        "</w:body></w:document>"
    )

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", _RELS_XML)
        zf.writestr("word/document.xml", document_xml.encode("utf-8"))
    return buffer.getvalue()


def safe_filename(title: str) -> str:
    """Return an ASCII-safe download filename ending in .docx."""
    ascii_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", title).strip("-_")
    stem = (ascii_slug[:60] or "sol-aavanam-document").lower()
    return f"{stem}.docx"
