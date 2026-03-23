"""PDF에서 인스타그램 포스팅까지의 전체 파이프라인"""

from pathlib import Path
from dataclasses import dataclass
from typing import Optional
import logging

from .pdf_processor import PDFExtractor
from .image_generator import CardNewsGenerator
from .image_generator.card_generator import CardStyle
from .instagram_api import InstagramPoster, ImgBBUploader


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class PostContent:
    """포스팅 콘텐츠"""
    title: str
    body: str
    caption: str
    image_path: Optional[Path] = None
    image_url: Optional[str] = None


class InstaPostPipeline:
    """PDF → 카드뉴스 → 인스타그램 자동화 파이프라인"""

    def __init__(self,
                 output_dir: str | Path = "./output/images",
                 card_style: Optional[CardStyle] = None):
        """
        Args:
            output_dir: 생성된 이미지 저장 디렉토리
            card_style: 카드뉴스 스타일 설정
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.card_generator = CardNewsGenerator(style=card_style)
        self._image_uploader = None
        self._instagram_poster = None

    @property
    def image_uploader(self) -> ImgBBUploader:
        """이미지 업로더 (지연 초기화)"""
        if self._image_uploader is None:
            self._image_uploader = ImgBBUploader()
        return self._image_uploader

    @property
    def instagram_poster(self) -> InstagramPoster:
        """인스타그램 포스터 (지연 초기화)"""
        if self._instagram_poster is None:
            self._instagram_poster = InstagramPoster()
        return self._instagram_poster

    def extract_from_pdf(self,
                         pdf_path: str | Path,
                         start_page: int = 0,
                         end_page: Optional[int] = None,
                         title_font_size: float = 14.0) -> list[PostContent]:
        """PDF에서 포스팅 콘텐츠 추출

        Args:
            pdf_path: PDF 파일 경로
            start_page: 시작 페이지 (0부터)
            end_page: 종료 페이지
            title_font_size: 제목으로 인식할 최소 폰트 크기

        Returns:
            추출된 콘텐츠 리스트
        """
        logger.info(f"PDF 처리 시작: {pdf_path}")

        with PDFExtractor(pdf_path) as extractor:
            articles = extractor.parse_articles(
                title_min_font_size=title_font_size,
                start_page=start_page,
                end_page=end_page
            )

        contents = []
        for article in articles:
            # 본문을 적절히 줄여서 캡션으로 사용
            caption = self._create_caption(article.title, article.body)

            contents.append(PostContent(
                title=article.title,
                body=article.body,
                caption=caption
            ))

        logger.info(f"총 {len(contents)}개의 콘텐츠 추출 완료")
        return contents

    def _create_caption(self, title: str, body: str, max_length: int = 2000) -> str:
        """인스타그램 캡션 생성

        Args:
            title: 제목
            body: 본문
            max_length: 최대 길이 (인스타그램 제한 2200자)

        Returns:
            캡션 텍스트
        """
        # 기본 해시태그
        hashtags = "\n\n#디자인 #CA매거진 #디자인영감 #크리에이티브"

        caption = f"📌 {title}\n\n{body}"

        # 길이 제한
        available_length = max_length - len(hashtags)
        if len(caption) > available_length:
            caption = caption[:available_length - 3] + "..."

        return caption + hashtags

    def generate_cards(self,
                       contents: list[PostContent],
                       prefix: str = "card") -> list[PostContent]:
        """카드뉴스 이미지 생성

        Args:
            contents: 포스팅 콘텐츠 리스트
            prefix: 파일명 접두사

        Returns:
            이미지 경로가 추가된 콘텐츠 리스트
        """
        logger.info(f"카드 이미지 생성 시작: {len(contents)}개")

        for i, content in enumerate(contents):
            # 카드 이미지 생성
            card_image = self.card_generator.generate_card(
                title=content.title,
                body=content.body[:500]  # 이미지에는 본문 일부만
            )

            # 저장
            output_path = self.output_dir / f"{prefix}_{i:03d}.png"
            self.card_generator.save_card(card_image, output_path)
            content.image_path = output_path

            logger.info(f"카드 생성 완료: {output_path}")

        return contents

    def upload_images(self, contents: list[PostContent]) -> list[PostContent]:
        """이미지를 호스팅 서비스에 업로드

        Args:
            contents: 이미지 경로가 있는 콘텐츠 리스트

        Returns:
            이미지 URL이 추가된 콘텐츠 리스트
        """
        logger.info("이미지 업로드 시작")

        for content in contents:
            if content.image_path and content.image_path.exists():
                url = self.image_uploader.upload(content.image_path)
                content.image_url = url
                logger.info(f"업로드 완료: {url}")

        return contents

    def post_to_instagram(self,
                          contents: list[PostContent],
                          dry_run: bool = False) -> list[dict]:
        """인스타그램에 포스팅

        Args:
            contents: 업로드된 이미지 URL이 있는 콘텐츠 리스트
            dry_run: True면 실제 포스팅하지 않고 시뮬레이션만

        Returns:
            포스팅 결과 리스트
        """
        results = []

        for i, content in enumerate(contents):
            if not content.image_url:
                logger.warning(f"콘텐츠 #{i}: 이미지 URL이 없어 스킵")
                results.append({"success": False, "error": "이미지 URL 없음"})
                continue

            if dry_run:
                logger.info(f"[DRY RUN] 콘텐츠 #{i}: {content.title[:30]}...")
                results.append({"success": True, "dry_run": True})
                continue

            result = self.instagram_poster.post_single_image(
                image_url=content.image_url,
                caption=content.caption
            )

            if result.success:
                logger.info(f"포스팅 성공: {result.post_id}")
            else:
                logger.error(f"포스팅 실패: {result.error_message}")

            results.append({
                "success": result.success,
                "post_id": result.post_id,
                "error": result.error_message
            })

        return results

    def run(self,
            pdf_path: str | Path,
            start_page: int = 0,
            end_page: Optional[int] = None,
            dry_run: bool = True) -> list[dict]:
        """전체 파이프라인 실행

        Args:
            pdf_path: PDF 파일 경로
            start_page: 시작 페이지
            end_page: 종료 페이지
            dry_run: True면 실제 포스팅하지 않음

        Returns:
            각 콘텐츠의 처리 결과
        """
        logger.info("=" * 50)
        logger.info("인스타그램 자동 포스팅 파이프라인 시작")
        logger.info("=" * 50)

        # 1. PDF에서 콘텐츠 추출
        contents = self.extract_from_pdf(pdf_path, start_page, end_page)

        if not contents:
            logger.warning("추출된 콘텐츠가 없습니다")
            return []

        # 2. 카드뉴스 이미지 생성
        contents = self.generate_cards(contents)

        # 3. 이미지 업로드 (dry_run이 아닐 때만)
        if not dry_run:
            contents = self.upload_images(contents)

        # 4. 인스타그램 포스팅
        results = self.post_to_instagram(contents, dry_run=dry_run)

        logger.info("=" * 50)
        logger.info("파이프라인 완료")
        logger.info("=" * 50)

        return results
