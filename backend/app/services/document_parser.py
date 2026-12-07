import io
import re
import struct
import zipfile
from pathlib import Path
from typing import Tuple

import pymupdf
import olefile
from docx import Document
from fastapi import HTTPException, status


ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}
ALLOWED_MIME_TYPES = {
    ".pdf": {"application/pdf", "application/x-pdf", "application/octet-stream"},
    ".docx": {
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/zip",
        "application/octet-stream",
    },
    ".doc": {"application/msword", "application/vnd.ms-word", "application/octet-stream"},
}


def validate_resume_file(filename: str, content: bytes, content_type: str, max_bytes: int) -> Tuple[str, str]:
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Please upload a PDF, DOCX, or DOC resume.",
        )

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(content) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds the maximum allowed limit of {max_mb} MB.",
        )

    # Verify magic bytes to prevent spoofed file extensions
    if ext == ".pdf" and not content.startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header.",
        )
    if ext == ".docx":
        if not content.startswith(b"PK") or not zipfile.is_zipfile(io.BytesIO(content)):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid DOCX archive.",
            )
    if ext == ".doc":
        is_ole = content.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")
        is_rtf = content.lstrip().startswith(b"{\\rtf")
        if not (is_ole or is_rtf):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid DOC file signature.",
            )

    mime = content_type or "application/octet-stream"
    return ext, mime


def _extract_pdf_text(content: bytes) -> str:
    doc = pymupdf.open(stream=content, filetype="pdf")
    try:
        pages = [page.get_text("text") for page in doc]
        return "\n".join(pages)
    finally:
        doc.close()


def _extract_docx_text(content: bytes) -> str:
    doc = Document(io.BytesIO(content))
    parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            parts.append(para.text.strip())
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                parts.append(" | ".join(row_cells))
    return "\n".join(parts)


def _extract_doc_text(content: bytes) -> str:
    # Handle RTF-saved .doc files cleanly if encountered
    if content.lstrip().startswith(b"{\\rtf"):
        text = content.decode("latin-1", errors="ignore")
        text = re.sub(r"\\[a-zA-Z]+\d*\s?", " ", text)
        text = re.sub(r"[{}]", " ", text)
        return text

    # Parse Microsoft Compound Binary Format (.doc) using olefile
    if not olefile.isOleFile(io.BytesIO(content)):
        raise ValueError("Unsupported legacy .doc binary format.")

    with olefile.OleFileIO(io.BytesIO(content)) as ole:
        if not ole.exists("WordDocument"):
            raise ValueError("WordDocument stream missing in .doc file.")

        word_stream = ole.openstream("WordDocument").read()
        # Try parsing FibBase flags + Piece Table if 0Table/1Table exists
        extracted_chunks = []
        if len(word_stream) >= 12:
            flags = struct.unpack_from("<H", word_stream, 0x000A)[0]
            table_name = "1Table" if (flags & 0x0200) else "0Table"
            if ole.exists(table_name) and len(word_stream) >= 0x01AA:
                fc_clx = struct.unpack_from("<I", word_stream, 0x01A2)[0]
                lcb_clx = struct.unpack_from("<I", word_stream, 0x01A6)[0]
                table_stream = ole.openstream(table_name).read()
                if lcb_clx > 0 and fc_clx + lcb_clx <= len(table_stream):
                    clx = table_stream[fc_clx : fc_clx + lcb_clx]
                    pos = 0
                    while pos < len(clx):
                        clxt = clx[pos]
                        if clxt == 0x01 and pos + 3 <= len(clx):
                            cb_grpprl = struct.unpack_from("<H", clx, pos + 1)[0]
                            pos += 3 + cb_grpprl
                        elif clxt == 0x02 and pos + 5 <= len(clx):
                            lcb_pcd = struct.unpack_from("<I", clx, pos + 1)[0]
                            pcd_bytes = clx[pos + 5 : pos + 5 + lcb_pcd]
                            n = (len(pcd_bytes) - 4) // 12
                            if n > 0:
                                cps = struct.unpack_from(f"<{n + 1}I", pcd_bytes, 0)
                                pcd_offset = (n + 1) * 4
                                for i in range(n):
                                    fc_val = struct.unpack_from("<I", pcd_bytes, pcd_offset + i * 8 + 2)[0]
                                    char_count = cps[i + 1] - cps[i]
                                    is_ansi = bool(fc_val & 0x40000000)
                                    raw_offset = (fc_val & 0x3FFFFFFF) // (2 if is_ansi else 1)
                                    byte_len = char_count * (1 if is_ansi else 2)
                                    segment = word_stream[raw_offset : raw_offset + byte_len]
                                    decoded = segment.decode("cp1252" if is_ansi else "utf-16-le", errors="ignore")
                                    extracted_chunks.append(decoded)
                            break
                        else:
                            break

        text = "".join(extracted_chunks)
        if not text.strip():
            # Fallback readable ASCII/UTF-16 extraction from WordDocument stream
            ascii_runs = re.findall(rb"[A-Za-z0-9@.,:;()/\-\s]{6,}", word_stream)
            text = "\n".join(run.decode("latin-1", errors="ignore") for run in ascii_runs)

        # Clean Word control characters (\r -> \n, remove non-printable chars)
        text = text.replace("\r", "\n").replace("\x07", " | ").replace("\x0b", "\n")
        text = re.sub(r"[\x00-\x08\x0c\x0e-\x1f]", "", text)
        return text


def extract_resume_text(extension: str, content: bytes) -> str:
    try:
        if extension == ".pdf":
            raw_text = _extract_pdf_text(content)
        elif extension == ".docx":
            raw_text = _extract_docx_text(content)
        elif extension == ".doc":
            raw_text = _extract_doc_text(content)
        else:
            raise ValueError(f"Unsupported extension: {extension}")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not extract text from the uploaded resume: {exc}",
        )

    cleaned = re.sub(r"\n{3,}", "\n\n", raw_text).strip()
    if len(cleaned) < 40:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Could not extract enough readable text from this resume. Please upload a text-based PDF, DOCX, or DOC file.",
        )
    return cleaned
