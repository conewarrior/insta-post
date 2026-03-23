"""디자인 매거진 스타일 카드뉴스 생성 모듈"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Union
from enum import Enum
import io


class LayoutType(Enum):
    """레이아웃 타입"""
    TITLE_BODY = "title_body"           # 제목 + 본문
    QUOTE = "quote"                      # 인용구 스타일
    IMAGE_OVERLAY = "image_overlay"      # 이미지 위 텍스트
    SPLIT = "split"                      # 좌우 분할
    MINIMAL = "minimal"                  # 미니멀 (제목만)


@dataclass
class MagazineStyle:
    """디자인 매거진 스타일 설정"""
    # 캔버스
    width: int = 1080
    height: int = 1080

    # 컬러 팔레트 (모던 디자인 매거진 스타일)
    background_color: str = "#FAFAFA"
    primary_color: str = "#1A1A1A"       # 메인 텍스트
    secondary_color: str = "#666666"     # 서브 텍스트
    accent_color: str = "#E63946"        # 포인트 컬러 (레드 계열)

    # 타이포그래피
    title_size: int = 64
    subtitle_size: int = 32
    body_size: int = 28
    caption_size: int = 20

    # 레이아웃
    margin: int = 80
    content_gap: int = 32

    # 폰트 경로 (None이면 시스템 폰트 사용)
    font_path: Optional[str] = None

    # 스타일 옵션
    show_category_tag: bool = True
    show_source_watermark: bool = True
    watermark_text: str = "CA Magazine"


class MagazineCardGenerator:
    """디자인 매거진 스타일 카드 생성기"""

    SYSTEM_FONTS = [
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/Library/Fonts/SF-Pro-Display-Regular.otf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]

    def __init__(self, style: Optional[MagazineStyle] = None):
        self.style = style or MagazineStyle()
        self._fonts = {}
        self._load_fonts()

    def _load_fonts(self):
        """폰트 로드"""
        font_path = self.style.font_path or self._find_system_font()

        sizes = {
            'title': self.style.title_size,
            'subtitle': self.style.subtitle_size,
            'body': self.style.body_size,
            'caption': self.style.caption_size,
        }

        for name, size in sizes.items():
            try:
                self._fonts[name] = ImageFont.truetype(font_path, size)
            except (OSError, IOError):
                self._fonts[name] = ImageFont.load_default()

        # Bold 폰트 (title용)
        try:
            bold_path = font_path.replace('.ttc', '.ttc')  # 같은 폰트 사용
            self._fonts['title_bold'] = ImageFont.truetype(bold_path, self.style.title_size)
        except:
            self._fonts['title_bold'] = self._fonts['title']

    def _find_system_font(self) -> str:
        """시스템 폰트 찾기"""
        for font in self.SYSTEM_FONTS:
            if Path(font).exists():
                return font
        return ""

    def _wrap_text(self, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
        """텍스트 줄바꿈"""
        lines = []
        for paragraph in text.split('\n'):
            if not paragraph.strip():
                lines.append("")
                continue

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

    def _hex_to_rgb(self, hex_color: str) -> tuple:
        """HEX 색상을 RGB 튜플로 변환"""
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def create_title_body_card(self,
                                title: str,
                                body: str,
                                category: str = "",
                                background_image: Optional[bytes] = None) -> Image.Image:
        """제목 + 본문 스타일 카드 생성"""
        # 캔버스 생성
        if background_image:
            img = self._create_image_background(background_image)
        else:
            img = Image.new("RGB", (self.style.width, self.style.height),
                          self.style.background_color)

        draw = ImageDraw.Draw(img)
        content_width = self.style.width - (self.style.margin * 2)
        y = self.style.margin

        # 카테고리 태그
        if category and self.style.show_category_tag:
            y = self._draw_category_tag(draw, category, y)
            y += self.style.content_gap

        # 제목
        title_lines = self._wrap_text(title, self._fonts['title'], content_width)
        line_height = int(self.style.title_size * 1.3)

        for line in title_lines[:3]:  # 최대 3줄
            draw.text(
                (self.style.margin, y),
                line,
                font=self._fonts['title'],
                fill=self.style.primary_color
            )
            y += line_height

        y += self.style.content_gap

        # 구분선
        draw.rectangle(
            [self.style.margin, y, self.style.margin + 40, y + 3],
            fill=self.style.accent_color
        )
        y += 30

        # 본문
        body_lines = self._wrap_text(body, self._fonts['body'], content_width)
        line_height = int(self.style.body_size * 1.6)

        max_lines = (self.style.height - y - self.style.margin - 60) // line_height

        for i, line in enumerate(body_lines[:max_lines]):
            draw.text(
                (self.style.margin, y),
                line,
                font=self._fonts['body'],
                fill=self.style.secondary_color
            )
            y += line_height

        # 워터마크
        if self.style.show_source_watermark:
            self._draw_watermark(draw)

        return img

    def create_quote_card(self,
                          quote: str,
                          author: str = "",
                          category: str = "") -> Image.Image:
        """인용구 스타일 카드"""
        img = Image.new("RGB", (self.style.width, self.style.height),
                       self.style.background_color)
        draw = ImageDraw.Draw(img)

        content_width = self.style.width - (self.style.margin * 2)

        # 큰 따옴표
        quote_mark_font = ImageFont.truetype(
            self._find_system_font(), 200
        ) if self._find_system_font() else ImageFont.load_default()

        draw.text(
            (self.style.margin - 20, self.style.margin),
            '"',
            font=quote_mark_font,
            fill=self._hex_to_rgb(self.style.accent_color) + (60,)  # 투명도
        )

        # 인용문 (중앙 정렬 영역)
        y = self.style.height // 3

        quote_lines = self._wrap_text(quote, self._fonts['title'], content_width - 40)
        line_height = int(self.style.title_size * 1.4)

        for line in quote_lines[:5]:
            draw.text(
                (self.style.margin + 20, y),
                line,
                font=self._fonts['title'],
                fill=self.style.primary_color
            )
            y += line_height

        # 저자
        if author:
            y += self.style.content_gap
            draw.text(
                (self.style.margin + 20, y),
                f"— {author}",
                font=self._fonts['subtitle'],
                fill=self.style.secondary_color
            )

        if self.style.show_source_watermark:
            self._draw_watermark(draw)

        return img

    def create_image_overlay_card(self,
                                   image_data: bytes,
                                   title: str,
                                   subtitle: str = "") -> Image.Image:
        """이미지 위 텍스트 오버레이 카드"""
        # 배경 이미지
        img = Image.open(io.BytesIO(image_data))
        img = img.resize((self.style.width, self.style.height))
        img = img.convert("RGB")

        # 그라데이션 오버레이 (하단에서 상단으로)
        overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay)

        for y in range(self.style.height // 2, self.style.height):
            alpha = int(200 * (y - self.style.height // 2) / (self.style.height // 2))
            overlay_draw.line([(0, y), (self.style.width, y)], fill=(0, 0, 0, alpha))

        img = img.convert("RGBA")
        img = Image.alpha_composite(img, overlay)
        img = img.convert("RGB")

        draw = ImageDraw.Draw(img)
        content_width = self.style.width - (self.style.margin * 2)

        # 제목 (하단)
        y = self.style.height - self.style.margin - 150

        title_lines = self._wrap_text(title, self._fonts['title'], content_width)
        line_height = int(self.style.title_size * 1.3)

        for line in title_lines[:2]:
            draw.text(
                (self.style.margin, y),
                line,
                font=self._fonts['title'],
                fill="#FFFFFF"
            )
            y += line_height

        # 서브타이틀
        if subtitle:
            y += 10
            draw.text(
                (self.style.margin, y),
                subtitle,
                font=self._fonts['subtitle'],
                fill="#CCCCCC"
            )

        return img

    def create_minimal_card(self,
                            title: str,
                            accent_word: str = "") -> Image.Image:
        """미니멀 스타일 (큰 타이틀만)"""
        img = Image.new("RGB", (self.style.width, self.style.height),
                       self.style.background_color)
        draw = ImageDraw.Draw(img)

        # 큰 폰트
        try:
            big_font = ImageFont.truetype(self._find_system_font(), 100)
        except:
            big_font = self._fonts['title']

        content_width = self.style.width - (self.style.margin * 2)

        # 중앙 배치
        title_lines = self._wrap_text(title, big_font, content_width)
        line_height = 120

        total_height = len(title_lines[:3]) * line_height
        y = (self.style.height - total_height) // 2

        for line in title_lines[:3]:
            # 액센트 단어가 있으면 해당 단어만 색상 변경
            if accent_word and accent_word in line:
                # 단어 위치 찾기 (간단 구현)
                draw.text(
                    (self.style.margin, y),
                    line,
                    font=big_font,
                    fill=self.style.primary_color
                )
            else:
                draw.text(
                    (self.style.margin, y),
                    line,
                    font=big_font,
                    fill=self.style.primary_color
                )
            y += line_height

        # 액센트 라인
        draw.rectangle(
            [self.style.margin, self.style.height - self.style.margin - 10,
             self.style.margin + 60, self.style.height - self.style.margin - 4],
            fill=self.style.accent_color
        )

        if self.style.show_source_watermark:
            self._draw_watermark(draw)

        return img

    def _create_image_background(self, image_data: bytes, blur: int = 5, opacity: int = 180) -> Image.Image:
        """이미지 배경 생성 (블러 + 오버레이)"""
        img = Image.open(io.BytesIO(image_data))
        img = img.resize((self.style.width, self.style.height))
        img = img.convert("RGBA")

        # 블러 적용
        if blur > 0:
            img = img.filter(ImageFilter.GaussianBlur(blur))

        # 흰색 오버레이
        overlay = Image.new("RGBA", img.size, (255, 255, 255, opacity))
        img = Image.alpha_composite(img, overlay)

        return img.convert("RGB")

    def _draw_category_tag(self, draw: ImageDraw.Draw, category: str, y: int) -> int:
        """카테고리 태그 그리기"""
        # 태그 배경
        bbox = self._fonts['caption'].getbbox(category)
        tag_width = bbox[2] - bbox[0] + 24
        tag_height = bbox[3] - bbox[1] + 12

        draw.rectangle(
            [self.style.margin, y, self.style.margin + tag_width, y + tag_height],
            fill=self.style.accent_color
        )

        draw.text(
            (self.style.margin + 12, y + 4),
            category,
            font=self._fonts['caption'],
            fill="#FFFFFF"
        )

        return y + tag_height

    def _draw_watermark(self, draw: ImageDraw.Draw):
        """워터마크 그리기"""
        draw.text(
            (self.style.width - self.style.margin, self.style.height - self.style.margin),
            self.style.watermark_text,
            font=self._fonts['caption'],
            fill=self.style.secondary_color,
            anchor="rd"  # right-descender
        )

    def save(self, image: Image.Image, path: Union[str, Path], quality: int = 95):
        """이미지 저장"""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if path.suffix.lower() in ['.jpg', '.jpeg']:
            image.save(path, "JPEG", quality=quality)
        else:
            image.save(path, "PNG")

    def to_bytes(self, image: Image.Image, format: str = "PNG") -> bytes:
        """이미지를 바이트로 변환"""
        buffer = io.BytesIO()
        image.save(buffer, format=format)
        return buffer.getvalue()
