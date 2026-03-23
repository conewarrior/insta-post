"""PDF에서 텍스트와 이미지를 추출하는 모듈"""

import fitz  # PyMuPDF
from pathlib import Path
from dataclasses import dataclass
from typing import Optional


@dataclass
class ExtractedContent:
    """추출된 콘텐츠를 담는 데이터 클래스"""
    page_number: int
    text: str
    images: list[bytes]


@dataclass
class ArticleContent:
    """기사/아티클 단위 콘텐츠"""
    title: str
    body: str
    source_page: int
    images: list[bytes]


class PDFExtractor:
    """CA 매거진 PDF에서 콘텐츠를 추출하는 클래스"""

    def __init__(self, pdf_path: str | Path):
        self.pdf_path = Path(pdf_path)
        if not self.pdf_path.exists():
            raise FileNotFoundError(f"PDF 파일을 찾을 수 없습니다: {pdf_path}")
        self.doc = fitz.open(str(self.pdf_path))

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def close(self):
        """PDF 문서 닫기"""
        if self.doc:
            self.doc.close()

    @property
    def page_count(self) -> int:
        """총 페이지 수"""
        return len(self.doc)

    def extract_page(self, page_num: int) -> ExtractedContent:
        """특정 페이지에서 텍스트와 이미지 추출

        Args:
            page_num: 페이지 번호 (0부터 시작)

        Returns:
            ExtractedContent: 추출된 텍스트와 이미지
        """
        if page_num < 0 or page_num >= self.page_count:
            raise ValueError(f"잘못된 페이지 번호: {page_num}")

        page = self.doc[page_num]

        # 텍스트 추출
        text = page.get_text("text")

        # 이미지 추출
        images = []
        image_list = page.get_images()
        for img_index, img in enumerate(image_list):
            xref = img[0]
            base_image = self.doc.extract_image(xref)
            if base_image:
                images.append(base_image["image"])

        return ExtractedContent(
            page_number=page_num,
            text=text.strip(),
            images=images
        )

    def extract_all_pages(self) -> list[ExtractedContent]:
        """모든 페이지에서 콘텐츠 추출"""
        return [self.extract_page(i) for i in range(self.page_count)]

    def extract_text_blocks(self, page_num: int) -> list[dict]:
        """페이지에서 텍스트 블록 단위로 추출 (위치 정보 포함)

        Args:
            page_num: 페이지 번호

        Returns:
            텍스트 블록 리스트 (각 블록은 텍스트, 위치, 폰트 정보 포함)
        """
        page = self.doc[page_num]
        blocks = page.get_text("dict")["blocks"]

        text_blocks = []
        for block in blocks:
            if block["type"] == 0:  # 텍스트 블록
                block_text = ""
                font_sizes = []

                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        block_text += span.get("text", "")
                        font_sizes.append(span.get("size", 0))
                    block_text += "\n"

                if block_text.strip():
                    text_blocks.append({
                        "text": block_text.strip(),
                        "bbox": block["bbox"],  # (x0, y0, x1, y1)
                        "avg_font_size": sum(font_sizes) / len(font_sizes) if font_sizes else 0
                    })

        return text_blocks

    def parse_articles(self,
                       title_min_font_size: float = 14.0,
                       start_page: int = 0,
                       end_page: Optional[int] = None) -> list[ArticleContent]:
        """PDF에서 아티클 단위로 파싱

        큰 폰트를 제목으로, 이어지는 텍스트를 본문으로 파싱합니다.
        CA 매거진 형식에 맞춰 조정이 필요할 수 있습니다.

        Args:
            title_min_font_size: 제목으로 인식할 최소 폰트 크기
            start_page: 시작 페이지
            end_page: 종료 페이지 (None이면 끝까지)

        Returns:
            파싱된 아티클 리스트
        """
        if end_page is None:
            end_page = self.page_count

        articles = []
        current_article = None

        for page_num in range(start_page, end_page):
            blocks = self.extract_text_blocks(page_num)
            page_content = self.extract_page(page_num)

            for block in blocks:
                # 큰 폰트는 제목으로 간주
                if block["avg_font_size"] >= title_min_font_size:
                    # 이전 아티클 저장
                    if current_article and current_article.body.strip():
                        articles.append(current_article)

                    # 새 아티클 시작
                    current_article = ArticleContent(
                        title=block["text"],
                        body="",
                        source_page=page_num,
                        images=page_content.images
                    )
                elif current_article:
                    # 본문 추가
                    current_article.body += block["text"] + "\n"

        # 마지막 아티클 저장
        if current_article and current_article.body.strip():
            articles.append(current_article)

        return articles

    def get_page_as_image(self, page_num: int, dpi: int = 150) -> bytes:
        """페이지 전체를 이미지로 변환

        Args:
            page_num: 페이지 번호
            dpi: 해상도 (기본 150)

        Returns:
            PNG 이미지 바이트
        """
        page = self.doc[page_num]
        mat = fitz.Matrix(dpi / 72, dpi / 72)
        pix = page.get_pixmap(matrix=mat)
        return pix.tobytes("png")
