"""Minimal, deterministic Word (.docx) and Excel (.xlsx) writers for the synthetic documents.

Both need nothing beyond the standard library: each is a zip of a few XML parts. Every zip entry carries
a fixed timestamp, so the same content always gives the same bytes. The workbook stores every cell as an
inline string, so dates and times stay text and are cast in Silver.
"""
from __future__ import annotations

import zipfile
from xml.sax.saxutils import escape

_FIXED = (2026, 1, 1, 0, 0, 0)


def _zip(path: str, parts: list[tuple[str, str]]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, body in parts:
            info = zipfile.ZipInfo(name, date_time=_FIXED)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, body)


_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
_PKG_RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
_DOC_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def write_docx(path: str, lines: list[str]) -> None:
    """One paragraph per line."""
    paras = "".join(f'<w:p><w:r><w:t xml:space="preserve">{escape(line)}</w:t></w:r></w:p>' for line in lines)
    _zip(path, [
        ("[Content_Types].xml", _XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="xml" ContentType="application/xml"/>'
         '<Override PartName="/word/document.xml" '
         'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'),
        ("_rels/.rels", _XML + f'<Relationships xmlns="{_PKG_RELS}"><Relationship Id="rId1" '
         f'Type="{_DOC_REL}/officeDocument" Target="word/document.xml"/></Relationships>'),
        ("word/document.xml", _XML + '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
         f"<w:body>{paras}</w:body></w:document>"),
    ])


def _col(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(path: str, header: list[str], rows: list[list], sheet: str = "Roster") -> None:
    """One sheet; the first row is the header. Every cell is an inline string."""
    body = []
    for r, row in enumerate([header] + rows, 1):
        cells = "".join(f'<c r="{_col(c)}{r}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>' for c, v in enumerate(row))
        body.append(f'<row r="{r}">{cells}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    _zip(path, [
        ("[Content_Types].xml", _XML + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="xml" ContentType="application/xml"/>'
         '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
         '<Override PartName="/xl/worksheets/sheet1.xml" '
         'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>'),
        ("_rels/.rels", _XML + f'<Relationships xmlns="{_PKG_RELS}"><Relationship Id="rId1" '
         f'Type="{_DOC_REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>'),
        ("xl/workbook.xml", _XML + f'<workbook {ns} xmlns:r="{_DOC_REL}"><sheets>'
         f'<sheet name="{escape(sheet)}" sheetId="1" r:id="rId1"/></sheets></workbook>'),
        ("xl/_rels/workbook.xml.rels", _XML + f'<Relationships xmlns="{_PKG_RELS}"><Relationship Id="rId1" '
         f'Type="{_DOC_REL}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'),
        ("xl/worksheets/sheet1.xml", _XML + f'<worksheet {ns}><sheetData>{"".join(body)}</sheetData></worksheet>'),
    ])


def read_xlsx(path: str) -> list[list[str]]:
    """Read back a sheet written by write_xlsx (used by the tests)."""
    import re
    with zipfile.ZipFile(path) as z:
        xml = z.read("xl/worksheets/sheet1.xml").decode("utf-8")
    from xml.sax.saxutils import unescape
    return [[unescape(t) for t in re.findall(r"<t>(.*?)</t>", row)] for row in re.findall(r"<row[^>]*>(.*?)</row>", xml)]
