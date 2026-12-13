"""Tests for Word (.docx) document export."""
from io import BytesIO
import zipfile

from fastapi.testclient import TestClient

from app.docx_export import DocxExportRequest, DocxPart, DocxSection, build_docx, safe_filename
from app.main import app


def test_build_docx_preserves_unicode_escapes_xml_and_blanks():
    req = DocxExportRequest(
        title="வாடகை ஒப்பந்தம் <Draft>",
        language="ta",
        sections=[
            DocxSection(kind="title", lines=[[DocxPart(text="வாடகை ஒப்பந்தம் & Terms")]]),
            DocxSection(
                kind="clauses",
                heading="Conditions",
                lines=[
                    [DocxPart(text="Rent Rs. 15,000 "), DocxPart(text="__________", blank=True)],
                ],
            ),
        ],
    )
    raw = build_docx(req)
    with zipfile.ZipFile(BytesIO(raw)) as zf:
        names = set(zf.namelist())
        assert {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= names
        xml_text = zf.read("word/document.xml").decode("utf-8")

    assert "வாடகை ஒப்பந்தம் &amp; Terms" in xml_text
    assert "1. " in xml_text
    assert '<w:highlight w:val="yellow"/>' in xml_text


def test_export_docx_endpoint_returns_word_file():
    client = TestClient(app)
    res = client.post(
        "/api/documents/export/docx",
        json={
            "title": "Bonafide Certificate",
            "language": "ta",
            "sections": [
                {"kind": "title", "lines": [[{"text": "Bonafide Certificate", "blank": False}]]},
                {"kind": "p", "lines": [[{"text": "Issued to Priya", "blank": False}]]},
            ],
        },
    )
    assert res.status_code == 200
    assert (
        res.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert 'filename="bonafide-certificate.docx"' in res.headers["content-disposition"]
    with zipfile.ZipFile(BytesIO(res.content)) as zf:
        assert "Issued to Priya" in zf.read("word/document.xml").decode("utf-8")


def test_safe_filename_falls_back_when_title_has_only_unicode():
    assert safe_filename("வாடகை ஒப்பந்தம்") == "sol-aavanam-document.docx"
    assert safe_filename("House Rental Agreement 2026") == "house-rental-agreement-2026.docx"
