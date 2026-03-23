"""카드뉴스 스타일 이미지를 생성하는 모듈"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, Union
import textwrap
import io


@dataclass
class CardStyle:
    """카드뉴스 스타일 설정"""
    # 캔버스 설정
    width: int = 1080  # 인스타그램 정사각형
    height: int = 1080
    background_color: str = "#FFFFFF"

    # 텍스트 설정
    title_font_size: int = 72
    body_font_size: int = 36
    title_color: str = "#1A1A1A"
    body_color: str = "#333333"

    # 레이아웃
    padding: int = 80
    title_body_gap: int = 40
    line_spacing: float = 1.4

    # 폰트 (시스템 폰트 또는 커스텀 폰트 경로)
    title_font_path: Optional[str] = None
    body_font_path: Optional[str] = None

    # 장식 요소
    accent_color: str = "#FF6B35"
    show_accent_line: bool = True
    accent_line_width: int = 6


class CardNewsGenerator:
    """카드뉴스 이미지를 생성하는 클래스"""

    # macOS 기본 한글 폰트 경로들
    DEFAULT_FONTS = [
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/System/Library/Fonts/Supplemental/AppleGothic.ttf",
        "/Library/Fonts/Arial Unicode.ttf",
    ]

    def __init__(self, style: Optional[CardStyle] = None):
        self.style = style or CardStyle()
        self._title_font = None
        self._body_font = None
        self._load_fonts()

    def _load_fonts(self):
        """폰트 로드"""
        # 타이틀 폰트
        title_font_path = self.style.title_font_path
        if not title_font_path:
            title_font_path = self._find_available_font()

        try:
            self._title_font = ImageFont.truetype(
                title_font_path, self.style.title_font_size
            )
        except (OSError, IOError):
            self._title_font = ImageFont.load_default()

        # 본문 폰트
        body_font_path = self.style.body_font_path or title_font_path
        try:
            self._body_font = ImageFont.truetype(
                body_font_path, self.style.body_font_size
            )
        except (OSError, IOError):
            self._body_font = ImageFont.load_default()

    def _find_available_font(self) -> str:
        """사용 가능한 폰트 찾기"""
        for font_path in self.DEFAULT_FONTS:
            if Path(font_path).exists():
                return font_path
        return ""

    def _wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
        """텍스트를 주어진 너비에 맞게 줄바꿈"""
        lines = []
        for paragraph in text.split('\n'):
            if not paragraph.strip():
                lines.append("")
                continue

            # 한 글자씩 추가하면서 너비 체크
            current_line = ""
            for char in paragraph:
                test_line = current_line + char
                bbox = font.getbbox(test_line)
                if bbox[2] - bbox[0] <= max_width:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                    current_line = char

            if current_line:
                lines.append(current_line)

        return lines

    def generate_card(self,
                      title: str,
                      body: str,
                      background_image: Optional[bytes] = None) -> Image.Image:
        """카드뉴스 이미지 생성

        Args:
            title: 제목 텍스트
            body: 본문 텍스트
            background_image: 배경 이미지 (선택)

        Returns:
            생성된 PIL Image 객체
        """
        # 캔버스 생성
        if background_image:
            img = Image.open(io.BytesIO(background_image))
            img = img.resize((self.style.width, self.style.height))
            img = img.convert("RGBA")
            # 반투명 오버레이 추가
            overlay = Image.new("RGBA", img.size, (255, 255, 255, 200))
            img = Image.alpha_composite(img, overlay)
            img = img.convert("RGB")
        else:
            img = Image.new("RGB", (self.style.width, self.style.height),
                          self.style.background_color)

        draw = ImageDraw.Draw(img)

        # 사용 가능한 텍스트 영역
        content_width = self.style.width - (self.style.padding * 2)
        current_y = self.style.padding

        # 액센트 라인 그리기
        if self.style.show_accent_line:
            draw.rectangle(
                [self.style.padding, current_y,
                 self.style.padding + 60, current_y + self.style.accent_line_width],
                fill=self.style.accent_color
            )
            current_y += self.style.accent_line_width + 30

        # 제목 그리기
        title_lines = self._wrap_text(title, self._title_font, content_width)
        line_height = int(self.style.title_font_size * self.style.line_spacing)

        for line in title_lines:
            draw.text(
                (self.style.padding, current_y),
                line,
                font=self._title_font,
                fill=self.style.title_color
            )
            current_y += line_height

        current_y += self.style.title_body_gap

        # 본문 그리기
        body_lines = self._wrap_text(body, self._body_font, content_width)
        line_height = int(self.style.body_font_size * self.style.line_spacing)

        # 남은 공간 계산
        available_height = self.style.height - current_y - self.style.padding
        max_lines = int(available_height / line_height)

        for i, line in enumerate(body_lines[:max_lines]):
            if i == max_lines - 1 and len(body_lines) > max_lines:
                line = line[:-3] + "..." if len(line) > 3 else "..."

            draw.text(
                (self.style.padding, current_y),
                line,
                font=self._body_font,
                fill=self.style.body_color
            )
            current_y += line_height

        return img

    def generate_quote_card(self, quote: str, source: str = "") -> Image.Image:
        """인용구 스타일 카드 생성

        Args:
            quote: 인용구 텍스트
            source: 출처 (선택)

        Returns:
            생성된 PIL Image 객체
        """
        img = Image.new("RGB", (self.style.width, self.style.height),
                       self.style.background_color)
        draw = ImageDraw.Draw(img)

        content_width = self.style.width - (self.style.padding * 2)

        # 큰 따옴표 그리기
        quote_font = ImageFont.truetype(
            self._find_available_font(), 120
        ) if self._find_available_font() else ImageFont.load_default()

        draw.text(
            (self.style.padding, self.style.padding),
            '"',
            font=quote_font,
            fill=self.style.accent_color
        )

        # 인용구 텍스트
        current_y = self.style.padding + 100
        quote_lines = self._wrap_text(quote, self._title_font, content_width)
        line_height = int(self.style.title_font_size * self.style.line_spacing)

        for line in quote_lines:
            draw.text(
                (self.style.padding, current_y),
                line,
                font=self._title_font,
                fill=self.style.title_color
            )
            current_y += line_height

        # 출처
        if source:
            current_y += 40
            draw.text(
                (self.style.padding, current_y),
                f"— {source}",
                font=self._body_font,
                fill=self.style.body_color
            )

        return img

    def save_card(self, image: Image.Image, output_path: Union[str, Path], quality: int = 95):
        """카드 이미지 저장

        Args:
            image: PIL Image 객체
            output_path: 저장 경로
            quality: JPEG 품질 (1-100)
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if output_path.suffix.lower() in ['.jpg', '.jpeg']:
            image.save(output_path, "JPEG", quality=quality)
        else:
            image.save(output_path, "PNG")

    def card_to_bytes(self, image: Image.Image, format: str = "PNG") -> bytes:
        """카드 이미지를 바이트로 변환

        Args:
            image: PIL Image 객체
            format: 이미지 포맷 (PNG 또는 JPEG)

        Returns:
            이미지 바이트
        """
        buffer = io.BytesIO()
        image.save(buffer, format=format)
        return buffer.getvalue()
