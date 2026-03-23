"""Instagram Graph API를 통한 포스팅 모듈"""

import requests
import time
from pathlib import Path
from dataclasses import dataclass
from typing import Optional
import os


@dataclass
class PostResult:
    """포스팅 결과"""
    success: bool
    post_id: Optional[str] = None
    error_message: Optional[str] = None


class InstagramPoster:
    """Instagram Graph API를 사용한 포스팅 클래스

    사전 요구사항:
    1. Facebook 비즈니스 페이지와 연결된 Instagram 비즈니스/크리에이터 계정
    2. Facebook 개발자 앱 (https://developers.facebook.com/)
    3. 다음 권한이 있는 액세스 토큰:
       - instagram_basic
       - instagram_content_publish
       - pages_read_engagement
    """

    BASE_URL = "https://graph.facebook.com/v19.0"

    def __init__(self,
                 instagram_account_id: Optional[str] = None,
                 access_token: Optional[str] = None):
        """
        Args:
            instagram_account_id: Instagram 비즈니스 계정 ID
            access_token: Facebook Graph API 액세스 토큰
        """
        self.instagram_account_id = instagram_account_id or os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID")
        self.access_token = access_token or os.getenv("FACEBOOK_ACCESS_TOKEN")

        if not self.instagram_account_id or not self.access_token:
            raise ValueError(
                "Instagram 계정 ID와 액세스 토큰이 필요합니다. "
                "환경변수 INSTAGRAM_BUSINESS_ACCOUNT_ID, FACEBOOK_ACCESS_TOKEN을 설정하거나 "
                "생성자에 직접 전달하세요."
            )

    def _make_request(self, method: str, endpoint: str, **kwargs) -> dict:
        """API 요청 실행"""
        url = f"{self.BASE_URL}/{endpoint}"
        params = kwargs.get("params", {})
        params["access_token"] = self.access_token
        kwargs["params"] = params

        response = requests.request(method, url, **kwargs)

        if response.status_code != 200:
            error_data = response.json().get("error", {})
            raise Exception(
                f"API 오류: {error_data.get('message', response.text)}"
            )

        return response.json()

    def post_single_image(self,
                          image_url: str,
                          caption: str = "") -> PostResult:
        """단일 이미지 포스트 게시

        주의: Instagram Graph API는 이미지를 URL로 받습니다.
        로컬 파일을 사용하려면 먼저 이미지 호스팅 서비스에 업로드해야 합니다.

        Args:
            image_url: 공개 접근 가능한 이미지 URL
            caption: 포스트 캡션

        Returns:
            PostResult: 게시 결과
        """
        try:
            # 1단계: 미디어 컨테이너 생성
            container_response = self._make_request(
                "POST",
                f"{self.instagram_account_id}/media",
                params={
                    "image_url": image_url,
                    "caption": caption
                }
            )
            container_id = container_response["id"]

            # 2단계: 컨테이너 상태 확인 (처리 대기)
            self._wait_for_container(container_id)

            # 3단계: 미디어 게시
            publish_response = self._make_request(
                "POST",
                f"{self.instagram_account_id}/media_publish",
                params={"creation_id": container_id}
            )

            return PostResult(
                success=True,
                post_id=publish_response.get("id")
            )

        except Exception as e:
            return PostResult(
                success=False,
                error_message=str(e)
            )

    def post_carousel(self,
                      image_urls: list[str],
                      caption: str = "") -> PostResult:
        """캐러셀(다중 이미지) 포스트 게시

        Args:
            image_urls: 공개 접근 가능한 이미지 URL 리스트 (2-10개)
            caption: 포스트 캡션

        Returns:
            PostResult: 게시 결과
        """
        if len(image_urls) < 2 or len(image_urls) > 10:
            return PostResult(
                success=False,
                error_message="캐러셀은 2-10개의 이미지가 필요합니다"
            )

        try:
            # 1단계: 각 이미지의 미디어 컨테이너 생성
            children_ids = []
            for image_url in image_urls:
                response = self._make_request(
                    "POST",
                    f"{self.instagram_account_id}/media",
                    params={
                        "image_url": image_url,
                        "is_carousel_item": "true"
                    }
                )
                children_ids.append(response["id"])

            # 각 컨테이너 처리 대기
            for container_id in children_ids:
                self._wait_for_container(container_id)

            # 2단계: 캐러셀 컨테이너 생성
            carousel_response = self._make_request(
                "POST",
                f"{self.instagram_account_id}/media",
                params={
                    "media_type": "CAROUSEL",
                    "caption": caption,
                    "children": ",".join(children_ids)
                }
            )
            carousel_id = carousel_response["id"]

            # 캐러셀 컨테이너 처리 대기
            self._wait_for_container(carousel_id)

            # 3단계: 캐러셀 게시
            publish_response = self._make_request(
                "POST",
                f"{self.instagram_account_id}/media_publish",
                params={"creation_id": carousel_id}
            )

            return PostResult(
                success=True,
                post_id=publish_response.get("id")
            )

        except Exception as e:
            return PostResult(
                success=False,
                error_message=str(e)
            )

    def _wait_for_container(self,
                            container_id: str,
                            max_attempts: int = 30,
                            delay: float = 2.0):
        """미디어 컨테이너 처리 완료 대기

        Args:
            container_id: 컨테이너 ID
            max_attempts: 최대 시도 횟수
            delay: 시도 간 대기 시간(초)
        """
        for _ in range(max_attempts):
            response = self._make_request(
                "GET",
                container_id,
                params={"fields": "status_code"}
            )

            status = response.get("status_code")
            if status == "FINISHED":
                return
            elif status == "ERROR":
                raise Exception("미디어 처리 중 오류 발생")

            time.sleep(delay)

        raise Exception("미디어 처리 시간 초과")

    def get_account_info(self) -> dict:
        """Instagram 계정 정보 조회"""
        return self._make_request(
            "GET",
            self.instagram_account_id,
            params={
                "fields": "id,username,account_type,media_count,followers_count,follows_count"
            }
        )

    def get_recent_media(self, limit: int = 10) -> list[dict]:
        """최근 미디어 조회

        Args:
            limit: 조회할 미디어 수

        Returns:
            미디어 리스트
        """
        response = self._make_request(
            "GET",
            f"{self.instagram_account_id}/media",
            params={
                "fields": "id,caption,media_type,timestamp,permalink",
                "limit": limit
            }
        )
        return response.get("data", [])
