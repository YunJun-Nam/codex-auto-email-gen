"""지원 첨부파일에서 AI 분석용 텍스트를 안전하게 추출합니다."""

import logging
from pathlib import Path
from typing import Callable, Dict

LOGGER = logging.getLogger("outlook_ai_assistant")
MAX_SUMMARY_CHARS = 12_000


def _truncate(text: str, limit: int = MAX_SUMMARY_CHARS) -> str:
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[:limit] + "\n... (길이 제한으로 일부 생략)"


def read_attachment(file_path: str, max_size_mb: int = 20) -> str:
    """확장자에 맞는 읽기 함수를 선택하고 실패를 안전한 메시지로 바꿉니다."""
    path = Path(file_path)
    if not path.exists():
        return "첨부파일 분석 실패: 파일을 찾을 수 없습니다."

    try:
        if path.stat().st_size > max_size_mb * 1024 * 1024:
            return "첨부파일 분석 실패: 허용된 파일 크기를 초과했습니다."

        readers: Dict[str, Callable[[str], str]] = {
            ".pdf": read_pdf,
            ".xlsx": read_excel,
            ".xlsm": read_excel,
            ".pptx": read_pptx,
            ".png": read_image,
            ".jpg": read_image,
            ".jpeg": read_image,
        }
        reader = readers.get(path.suffix.lower())
        if reader is None:
            return "첨부파일 분석 실패: 지원하지 않는 파일 형식입니다."
        return _truncate(reader(str(path)))
    except Exception as exc:
        LOGGER.warning(
            "첨부파일 분석 실패: file=%s error=%s", path.name, type(exc).__name__
        )
        return "첨부파일 분석 실패: 파일을 읽는 중 오류가 발생했습니다."


def read_pdf(file_path: str) -> str:
    """PDF 페이지에서 텍스트를 추출합니다."""
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF가 설치되어 있지 않습니다.") from exc

    parts = []
    with fitz.open(file_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = page.get_text("text").strip()
            if text:
                parts.append(f"[페이지 {page_number}]\n{text}")
    return "\n\n".join(parts) or "PDF에서 추출할 텍스트가 없습니다."


def read_excel(file_path: str) -> str:
    """Excel의 시트명과 앞부분 셀을 읽어 간단한 텍스트로 만듭니다."""
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise RuntimeError("openpyxl이 설치되어 있지 않습니다.") from exc

    workbook = load_workbook(file_path, read_only=True, data_only=True)
    parts = []
    try:
        for worksheet in workbook.worksheets[:5]:
            rows = []
            for row in worksheet.iter_rows(
                min_row=1, max_row=20, min_col=1, max_col=10, values_only=True
            ):
                values = ["" if value is None else str(value) for value in row]
                if any(values):
                    rows.append(" | ".join(values))
            parts.append(f"[시트: {worksheet.title}]\n" + "\n".join(rows))
    finally:
        workbook.close()
    return "\n\n".join(parts) or "Excel에서 확인할 데이터가 없습니다."


def read_pptx(file_path: str) -> str:
    """PowerPoint 슬라이드의 텍스트를 순서대로 추출합니다."""
    try:
        from pptx import Presentation
    except ImportError as exc:
        raise RuntimeError("python-pptx가 설치되어 있지 않습니다.") from exc

    presentation = Presentation(file_path)
    parts = []
    for slide_number, slide in enumerate(presentation.slides, start=1):
        if slide_number > 50:
            break
        texts = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text.strip():
                texts.append(shape.text.strip())
        if texts:
            parts.append(f"[슬라이드 {slide_number}]\n" + "\n".join(texts))
    return "\n\n".join(parts) or "PowerPoint에서 추출할 텍스트가 없습니다."


def read_image(file_path: str) -> str:
    """MVP에서는 이미지 내용 대신 파일 형식과 크기만 반환합니다."""
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("pillow가 설치되어 있지 않습니다.") from exc

    path = Path(file_path)
    with Image.open(file_path) as image:
        return (
            f"이미지 파일명: {path.name}\n"
            f"형식: {image.format or path.suffix.lstrip('.').upper()}\n"
            f"크기: {image.width} x {image.height}\n"
            "이미지 내용 분석은 MVP 범위에 포함되지 않습니다."
        )
