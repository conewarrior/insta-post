#!/usr/bin/env python3
"""
MD 파일에서 카드뉴스 이미지 생성

사용법:
    # 모든 콘텐츠 처리
    python generate.py

    # 특정 파일만 처리
    python generate.py data/contents/001_example.md
"""

import sys
from pathlib import Path

from src.content_parser import load_all_contents, parse_md_file, PostContent
from src.image_generator.magazine_style import MagazineCardGenerator, MagazineStyle


def generate_card(content: PostContent, generator: MagazineCardGenerator, output_dir: Path) -> str:
    """콘텐츠에서 카드 이미지 생성"""

    # 스타일에 따라 카드 생성
    if content.style == "quote":
        card = generator.create_quote_card(
            quote=content.body,
            author=content.author or "",
            category=content.category
        )
    elif content.style == "minimal":
        card = generator.create_minimal_card(
            title=content.title
        )
    elif content.style == "image_overlay" and content.image_path:
        with open(content.image_path, 'rb') as f:
            image_data = f.read()
        card = generator.create_image_overlay_card(
            image_data=image_data,
            title=content.title,
            subtitle=content.category
        )
    else:  # title_body (기본)
        card = generator.create_title_body_card(
            title=content.title,
            body=content.body,
            category=content.category
        )

    # 파일명 생성
    source_name = Path(content.source_file).stem if content.source_file else "card"
    output_path = output_dir / f"{source_name}.png"

    generator.save(card, output_path)
    return str(output_path)


def main():
    # 스타일 설정
    style = MagazineStyle(
        accent_color='#E63946',
        watermark_text='CA Magazine'
    )
    generator = MagazineCardGenerator(style)
    output_dir = Path("output/images")
    output_dir.mkdir(parents=True, exist_ok=True)

    # 특정 파일 또는 전체 처리
    if len(sys.argv) > 1:
        # 특정 파일만
        file_path = Path(sys.argv[1])
        if not file_path.exists():
            print(f"파일을 찾을 수 없습니다: {file_path}")
            return 1

        content = parse_md_file(file_path)
        output_path = generate_card(content, generator, output_dir)
        print(f"생성 완료: {output_path}")

    else:
        # 전체 처리
        contents = load_all_contents()

        if not contents:
            print("data/contents/ 폴더에 MD 파일이 없습니다.")
            print("예시 파일을 참고해서 콘텐츠를 추가하세요.")
            return 1

        print(f"총 {len(contents)}개 콘텐츠 처리 중...\n")

        for content in contents:
            try:
                output_path = generate_card(content, generator, output_dir)
                print(f"✓ {content.title[:30]}... → {output_path}")
            except Exception as e:
                print(f"✗ {content.title[:30]}... 오류: {e}")

        print(f"\n완료! output/images/ 폴더를 확인하세요.")

    return 0


if __name__ == "__main__":
    exit(main())
