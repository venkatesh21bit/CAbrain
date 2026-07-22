"""
Email Parser — extracts structured data from .eml and .mbox email files.
Uses Python's built-in email and mailbox modules.
"""
from __future__ import annotations

import email
import mailbox
import io
import os
from email import policy
from email.utils import parsedate_to_datetime

from . import BaseParser, ParseResult


class EmailParser(BaseParser):
    """Parse email files (.eml, .mbox)."""

    SUPPORTED_EXTENSIONS = {".eml", ".mbox", ".msg"}

    def can_handle(self, filename: str, mime_type: str = "") -> bool:
        ext = os.path.splitext(filename)[1].lower()
        return ext in self.SUPPORTED_EXTENSIONS or mime_type == "message/rfc822"

    def parse(self, file_bytes: bytes, filename: str) -> ParseResult:
        result = ParseResult()
        result.metadata = {"filename": filename, "doc_type": "email"}

        ext = os.path.splitext(filename)[1].lower()

        if ext == ".mbox":
            return self._parse_mbox(file_bytes, filename, result)
        else:
            return self._parse_eml(file_bytes, filename, result)

    def _parse_eml(self, file_bytes: bytes, filename: str, result: ParseResult) -> ParseResult:
        try:
            msg = email.message_from_bytes(file_bytes, policy=policy.default)
            email_data = self._extract_email_fields(msg)

            result.metadata.update(email_data["metadata"])

            # Build raw text from email
            parts = []
            parts.append(f"From: {email_data['metadata'].get('from', '')}")
            parts.append(f"To: {email_data['metadata'].get('to', '')}")
            parts.append(f"Subject: {email_data['metadata'].get('subject', '')}")
            parts.append(f"Date: {email_data['metadata'].get('date', '')}")
            parts.append(f"\n{email_data['body']}")

            result.raw_text = "\n".join(parts)

            # Extract personnel from email headers
            for field in ["from", "to", "cc"]:
                val = email_data["metadata"].get(field, "")
                if val:
                    result.entities.append({
                        "entity_type": "personnel",
                        "id": val.strip(),
                        "label": val.strip(),
                        "properties": {"role": field, "source": "email_header"},
                    })

        except Exception as e:
            print(f"[EmailParser] Error: {e}")

        return result

    def _parse_mbox(self, file_bytes: bytes, filename: str, result: ParseResult) -> ParseResult:
        try:
            # Write to temp for mailbox to read
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".mbox", delete=False) as tmp:
                tmp.write(file_bytes)
                tmp_path = tmp.name

            mbox = mailbox.mbox(tmp_path)
            all_text = []
            msg_count = 0

            for msg in mbox:
                msg_count += 1
                email_data = self._extract_email_fields(msg)
                all_text.append(
                    f"--- Email {msg_count} ---\n"
                    f"From: {email_data['metadata'].get('from', '')}\n"
                    f"Subject: {email_data['metadata'].get('subject', '')}\n"
                    f"Date: {email_data['metadata'].get('date', '')}\n"
                    f"{email_data['body']}\n"
                )

            mbox.close()
            os.remove(tmp_path)

            result.raw_text = "\n".join(all_text)
            result.metadata["message_count"] = msg_count

        except Exception as e:
            print(f"[EmailParser] mbox error: {e}")

        return result

    def _extract_email_fields(self, msg) -> dict:
        """Extract metadata and body from an email message."""
        metadata = {
            "from": str(msg.get("From", "")),
            "to": str(msg.get("To", "")),
            "cc": str(msg.get("Cc", "")),
            "subject": str(msg.get("Subject", "")),
            "date": str(msg.get("Date", "")),
        }

        # Try to parse date
        try:
            if metadata["date"]:
                dt = parsedate_to_datetime(metadata["date"])
                metadata["date_parsed"] = dt.isoformat()
        except Exception:
            pass

        # Extract body
        body = ""
        if hasattr(msg, "get_body"):
            body_part = msg.get_body(preferencelist=("plain", "html"))
            if body_part:
                try:
                    body = body_part.get_content()
                except Exception:
                    body = str(body_part)
        else:
            # Fallback for older email module
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    if content_type == "text/plain":
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode("utf-8", errors="replace")
                        break
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode("utf-8", errors="replace")

        return {"metadata": metadata, "body": body}
