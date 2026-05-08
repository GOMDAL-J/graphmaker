from __future__ import annotations

import csv
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree


@dataclass(frozen=True)
class TableData:
    headers: list[str]
    rows: list[dict[str, str]]


class DataLoadError(Exception):
    """Raised when a CSV or Excel file cannot be loaded."""


def load_table(path: str | Path) -> TableData:
    file_path = Path(path)
    suffix = file_path.suffix.lower()

    if suffix == ".csv":
        return _load_csv(file_path)
    if suffix == ".xlsx":
        return _load_xlsx(file_path)

    raise DataLoadError("Choose a .csv or .xlsx file.")


def numeric_values(rows: Iterable[dict[str, str]], column: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        raw_value = row.get(column, "").strip()
        if not raw_value:
            raise DataLoadError(f"Column '{column}' contains an empty value.")
        try:
            values.append(float(raw_value.replace(",", "")))
        except ValueError as exc:
            raise DataLoadError(f"Column '{column}' must contain only numbers.") from exc
    return values


def _load_csv(path: Path) -> TableData:
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)
            if not reader.fieldnames:
                raise DataLoadError("The CSV file does not contain a header row.")
            headers = [_clean_header(header, index) for index, header in enumerate(reader.fieldnames)]
            rows = []
            for raw_row in reader:
                rows.append({
                    headers[index]: (raw_row.get(reader.fieldnames[index]) or "").strip()
                    for index in range(len(headers))
                })
    except UnicodeDecodeError:
        with path.open("r", newline="", encoding="cp949") as file:
            reader = csv.DictReader(file)
            if not reader.fieldnames:
                raise DataLoadError("The CSV file does not contain a header row.")
            headers = [_clean_header(header, index) for index, header in enumerate(reader.fieldnames)]
            rows = []
            for raw_row in reader:
                rows.append({
                    headers[index]: (raw_row.get(reader.fieldnames[index]) or "").strip()
                    for index in range(len(headers))
                })

    return _validate_table(headers, rows)


def _load_xlsx(path: Path) -> TableData:
    try:
        with zipfile.ZipFile(path) as workbook:
            shared_strings = _read_shared_strings(workbook)
            sheet_path = _first_sheet_path(workbook)
            sheet_xml = workbook.read(sheet_path)
    except (KeyError, zipfile.BadZipFile) as exc:
        raise DataLoadError("The Excel file could not be read.") from exc

    root = ElementTree.fromstring(sheet_xml)
    ns = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    matrix: list[list[str]] = []

    for row in root.findall(".//main:sheetData/main:row", ns):
        cells: dict[int, str] = {}
        for cell in row.findall("main:c", ns):
            ref = cell.attrib.get("r", "")
            column_index = _column_index(ref)
            cells[column_index] = _cell_value(cell, shared_strings, ns)

        if cells:
            max_index = max(cells)
            matrix.append([cells.get(index, "") for index in range(max_index + 1)])

    if not matrix:
        raise DataLoadError("The Excel sheet does not contain data.")

    headers = [_clean_header(header, index) for index, header in enumerate(matrix[0])]
    rows = []
    for values in matrix[1:]:
        rows.append({
            headers[index]: values[index].strip() if index < len(values) else ""
            for index in range(len(headers))
        })

    return _validate_table(headers, rows)


def _read_shared_strings(workbook: zipfile.ZipFile) -> list[str]:
    try:
        xml = workbook.read("xl/sharedStrings.xml")
    except KeyError:
        return []

    ns = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    root = ElementTree.fromstring(xml)
    strings: list[str] = []
    for item in root.findall("main:si", ns):
        parts = [node.text or "" for node in item.findall(".//main:t", ns)]
        strings.append("".join(parts))
    return strings


def _first_sheet_path(workbook: zipfile.ZipFile) -> str:
    workbook_xml = ElementTree.fromstring(workbook.read("xl/workbook.xml"))
    ns = {
        "main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
        "rel": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    }
    first_sheet = workbook_xml.find(".//main:sheets/main:sheet", ns)
    if first_sheet is None:
        raise DataLoadError("The Excel workbook does not contain a sheet.")

    relation_id = first_sheet.attrib.get(f"{{{ns['rel']}}}id")
    rels_xml = ElementTree.fromstring(workbook.read("xl/_rels/workbook.xml.rels"))
    rel_ns = {"rel": "http://schemas.openxmlformats.org/package/2006/relationships"}
    for relationship in rels_xml.findall("rel:Relationship", rel_ns):
        if relationship.attrib.get("Id") == relation_id:
            target = relationship.attrib["Target"].lstrip("/")
            if target.startswith("xl/"):
                return target
            return f"xl/{target}"

    raise DataLoadError("The first worksheet could not be found.")


def _cell_value(cell: ElementTree.Element, shared_strings: list[str], ns: dict[str, str]) -> str:
    cell_type = cell.attrib.get("t")

    if cell_type == "inlineStr":
        parts = [node.text or "" for node in cell.findall(".//main:t", ns)]
        return "".join(parts)

    value_node = cell.find("main:v", ns)
    if value_node is None or value_node.text is None:
        return ""

    value = value_node.text
    if cell_type == "s":
        index = int(value)
        return shared_strings[index] if index < len(shared_strings) else ""
    return value


def _column_index(cell_ref: str) -> int:
    letters = re.sub(r"[^A-Z]", "", cell_ref.upper())
    if not letters:
        return 0

    index = 0
    for letter in letters:
        index = index * 26 + (ord(letter) - ord("A") + 1)
    return index - 1


def _clean_header(header: str | None, index: int) -> str:
    name = (header or "").strip()
    return name or f"Column {index + 1}"


def _validate_table(headers: list[str], rows: list[dict[str, str]]) -> TableData:
    if len(headers) < 2:
        raise DataLoadError("The file needs at least two columns.")
    if not rows:
        raise DataLoadError("The file needs at least one data row.")
    return TableData(headers=headers, rows=rows)

