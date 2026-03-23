"""MD 파일에서 콘텐츠를 파싱하는 모듈"""

import re
from pathlib import Path
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class PostContent:
    """파싱된 포스트 콘텐츠"""
    title: str
    category: str
    body: str
    style: str  # title_body, quote, minimal, image_overlay
    image_path: Optional[str] = None
    author: Optional[str] = None  # 인용구용
    memo: Optional[str] = None
    source_file: Optional[str] = None


def parse_md_file(file_path: Path) -> PostContent:
    """MD 파일을 파싱하여 PostContent 반환"""
    content = file_path.read_text(encoding='utf-8')

    def extract_section(name: str) -> str:
        """## 섹션명 아래 내용 추출"""
        pattern = rf'## {name}\s*\n(.*?)(?=\n## |\Z)'
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""

    return PostContent(
        title=extract_section("제목"),
        category=extract_section("카테고리"),
        body=extract_section("본문"),
        style=extract_section("스타일") or "title_body",
        image_path=extract_section("이미지") or None,
        author=extract_section("저자") or None,
        memo=extract_section("메모") or None,
        source_file=str(file_path)
    )


def load_all_contents(contents_dir: str = "data/contents") -> List[PostContent]:
    """폴더 내 모든 MD 파일 로드"""
    contents_path = Path(contents_dir)
    if not contents_path.exists():
        return []

    contents = []
    for md_file in sorted(contents_path.glob("*.md")):
        try:
            content = parse_md_file(md_file)
            if content.title:  # 제목이 있는 것만
                contents.append(content)
        except Exception as e:
            print(f"파싱 오류 ({md_file.name}): {e}")

    return contents
