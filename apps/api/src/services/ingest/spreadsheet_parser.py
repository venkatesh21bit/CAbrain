"""
Spreadsheet Parser — reads .xlsx and .xls files using openpyxl.
Iterates rows and identifies columns containing equipment tags, dates, parameters.
"""
from __future__ import annotations

import io
import os

from . import BaseParser, ParseResult


class SpreadsheetParser(BaseParser):
    """Parse Excel spreadsheet files."""

    SUPPORTED_EXTENSIONS = {".xlsx", ".xls", ".csv"}

    def can_handle(self, filename: str, mime_type: str = "") -> bool:
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.SUPPORTED_EXTENSIONS

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        result = ParseResult()
        result.metadata = {"filename": filename, "doc_type": "xlsx"}

        ext = os.path.splitext(filename)[1].lower()

        if ext == ".csv":
            return self._parse_csv(file_bytes, filename, result)
        else:
            return self._parse_xlsx(file_bytes, filename, result)

    def _parse_xlsx(self, file_bytes: bytes, filename: str, result: ParseResult) -> ParseResult:
        try:
            import openpyxl

            wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
            all_text = []

            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                headers = []

                for row_idx, row in enumerate(ws.iter_rows(values_only=True)):
                    row_texts = [str(cell) if cell is not None else "" for cell in row]

                    if row_idx == 0:
                        headers = row_texts
                        all_text.append(f"[Sheet: {sheet_name}] Headers: {', '.join(headers)}")
                        continue

                    # Build a key-value representation for each row
                    row_dict = {}
                    for col_idx, val in enumerate(row_texts):
                        header = headers[col_idx] if col_idx < len(headers) else f"col_{col_idx}"
                        row_dict[header] = val

                    row_str = " | ".join([f"{k}: {v}" for k, v in row_dict.items() if v])
                    if row_str.strip():
                        all_text.append(row_str)

            wb.close()
            total_rows = len(all_text) - len(wb.sheetnames) # subtract header rows
            summary_header = f"Spreadsheet Summary:\n- Total items/rows: {total_rows}\n- Total sheets: {len(wb.sheetnames)}\n\n"
            result.raw_text = summary_header + "\n".join(all_text)
            result.metadata["sheet_count"] = len(wb.sheetnames)

        except ImportError:
            print("[SpreadsheetParser] openpyxl not installed.")
        except Exception as e:
            print(f"[SpreadsheetParser] Error: {e}")

        return result

    def _parse_csv(self, file_bytes: bytes, filename: str, result: ParseResult) -> ParseResult:
        import csv

        try:
            text = file_bytes.decode("utf-8", errors="replace")
            reader = csv.reader(io.StringIO(text))
            rows = list(reader)

            all_text = []
            headers = rows[0] if rows else []

            for row_idx, row in enumerate(rows):
                if row_idx == 0:
                    all_text.append(f"Headers: {', '.join(headers)}")
                    continue
                row_dict = {}
                for col_idx, val in enumerate(row):
                    header = headers[col_idx] if col_idx < len(headers) else f"col_{col_idx}"
                    row_dict[header] = val
                row_str = " | ".join([f"{k}: {v}" for k, v in row_dict.items() if v])
                if row_str.strip():
                    all_text.append(row_str)

            total_rows = len(all_text) - 1 if len(all_text) > 0 else 0
            summary_header = f"Spreadsheet Summary:\n- Total items/rows: {total_rows}\n\n"
            result.raw_text = summary_header + "\n".join(all_text)

        except Exception as e:
            print(f"[SpreadsheetParser] CSV error: {e}")

        return result
