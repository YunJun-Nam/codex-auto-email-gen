"""첨부파일 라우팅의 안전한 실패 동작을 검증합니다."""

import tempfile
import unittest
from pathlib import Path

from app.attachment_reader import read_attachment


class AttachmentReaderTests(unittest.TestCase):
    def test_missing_file_returns_failure_message(self) -> None:
        result = read_attachment("does-not-exist.pdf")
        self.assertIn("첨부파일 분석 실패", result)

    def test_unsupported_extension_returns_failure_message(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "sample.txt"
            path.write_text("fake test data", encoding="utf-8")
            result = read_attachment(str(path))
        self.assertIn("지원하지 않는", result)

    def test_reads_supported_sample_files(self) -> None:
        import fitz
        from openpyxl import Workbook
        from PIL import Image
        from pptx import Presentation

        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)

            pdf_path = root / "sample.pdf"
            document = fitz.open()
            page = document.new_page()
            page.insert_text((72, 72), "PDF test text")
            document.save(pdf_path)
            document.close()

            excel_path = root / "sample.xlsx"
            workbook = Workbook()
            workbook.active["A1"] = "Excel test text"
            workbook.save(excel_path)

            ppt_path = root / "sample.pptx"
            presentation = Presentation()
            slide = presentation.slides.add_slide(presentation.slide_layouts[1])
            slide.shapes.title.text = "PPT test text"
            presentation.save(ppt_path)

            image_path = root / "sample.png"
            Image.new("RGB", (20, 10), color="white").save(image_path)

            self.assertIn("PDF test text", read_attachment(str(pdf_path)))
            self.assertIn("Excel test text", read_attachment(str(excel_path)))
            self.assertIn("PPT test text", read_attachment(str(ppt_path)))
            self.assertIn("20 x 10", read_attachment(str(image_path)))


if __name__ == "__main__":
    unittest.main()
