#!/usr/bin/env python3
"""
CA 매거진 PDF → 인스타그램 자동 포스팅 메인 스크립트

사용법:
    # 기본 실행 (dry run - 실제 포스팅 안 함)
    python main.py path/to/magazine.pdf

    # 특정 페이지 범위
    python main.py path/to/magazine.pdf --start 5 --end 10

    # 실제 포스팅
    python main.py path/to/magazine.pdf --post

    # 카드 스타일 커스터마이징
    python main.py path/to/magazine.pdf --bg-color "#F5F5F5" --accent "#FF6B35"
"""

import argparse
from pathlib import Path
from dotenv import load_dotenv

from src.pipeline import InstaPostPipeline
from src.image_generator.card_generator import CardStyle


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="CA 매거진 PDF를 인스타그램 포스트로 자동 변환"
    )
    parser.add_argument(
        "pdf_path",
        type=str,
        help="PDF 파일 경로"
    )
    parser.add_argument(
        "--start",
        type=int,
        default=0,
        help="시작 페이지 (0부터, 기본: 0)"
    )
    parser.add_argument(
        "--end",
        type=int,
        default=None,
        help="종료 페이지 (기본: 마지막까지)"
    )
    parser.add_argument(
        "--post",
        action="store_true",
        help="실제로 인스타그램에 포스팅 (기본: dry run)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="./output/images",
        help="이미지 출력 디렉토리 (기본: ./output/images)"
    )
    parser.add_argument(
        "--bg-color",
        type=str,
        default="#FFFFFF",
        help="카드 배경색 (기본: #FFFFFF)"
    )
    parser.add_argument(
        "--accent",
        type=str,
        default="#FF6B35",
        help="액센트 색상 (기본: #FF6B35)"
    )
    parser.add_argument(
        "--title-size",
        type=int,
        default=72,
        help="제목 폰트 크기 (기본: 72)"
    )
    parser.add_argument(
        "--body-size",
        type=int,
        default=36,
        help="본문 폰트 크기 (기본: 36)"
    )

    args = parser.parse_args()

    # PDF 파일 확인
    pdf_path = Path(args.pdf_path)
    if not pdf_path.exists():
        print(f"오류: PDF 파일을 찾을 수 없습니다: {pdf_path}")
        return 1

    # 카드 스타일 설정
    style = CardStyle(
        background_color=args.bg_color,
        accent_color=args.accent,
        title_font_size=args.title_size,
        body_font_size=args.body_size
    )

    # 파이프라인 실행
    pipeline = InstaPostPipeline(
        output_dir=args.output,
        card_style=style
    )

    results = pipeline.run(
        pdf_path=pdf_path,
        start_page=args.start,
        end_page=args.end,
        dry_run=not args.post
    )

    # 결과 요약
    success_count = sum(1 for r in results if r.get("success"))
    print(f"\n📊 결과: {success_count}/{len(results)} 성공")

    if not args.post:
        print("\n💡 실제 포스팅하려면 --post 옵션을 추가하세요")
        print(f"   생성된 이미지: {args.output}")

    return 0


if __name__ == "__main__":
    exit(main())
