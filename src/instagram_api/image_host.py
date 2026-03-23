"""이미지 호스팅 유틸리티

Instagram Graph API는 이미지를 URL로 받기 때문에
로컬 이미지를 임시로 호스팅해야 합니다.
"""

import requests
from pathlib import Path
from typing import Optional
import base64
import os


class ImageHostingError(Exception):
    """이미지 호스팅 관련 오류"""
    pass


class ImgBBUploader:
    """ImgBB 무료 이미지 호스팅 서비스 업로더

    https://api.imgbb.com/ 에서 API 키를 발급받으세요.
    무료 플랜: 월 32MB 업로드 제한
    """

    UPLOAD_URL = "https://api.imgbb.com/1/upload"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("IMGBB_API_KEY")
        if not self.api_key:
            raise ValueError(
                "ImgBB API 키가 필요합니다. "
                "https://api.imgbb.com/ 에서 발급받으세요."
            )

    def upload(self, image_path: str | Path) -> str:
        """이미지 업로드

        Args:
            image_path: 로컬 이미지 파일 경로

        Returns:
            업로드된 이미지 URL
        """
        image_path = Path(image_path)
        if not image_path.exists():
            raise FileNotFoundError(f"이미지 파일을 찾을 수 없습니다: {image_path}")

        with open(image_path, "rb") as f:
            image_data = base64.b64encode(f.read()).decode("utf-8")

        response = requests.post(
            self.UPLOAD_URL,
            data={
                "key": self.api_key,
                "image": image_data,
                "name": image_path.stem
            }
        )

        if response.status_code != 200:
            raise ImageHostingError(f"업로드 실패: {response.text}")

        data = response.json()
        if not data.get("success"):
            raise ImageHostingError(f"업로드 실패: {data}")

        return data["data"]["url"]

    def upload_bytes(self, image_bytes: bytes, name: str = "image") -> str:
        """바이트 데이터로 이미지 업로드

        Args:
            image_bytes: 이미지 바이트 데이터
            name: 파일 이름 (확장자 제외)

        Returns:
            업로드된 이미지 URL
        """
        image_data = base64.b64encode(image_bytes).decode("utf-8")

        response = requests.post(
            self.UPLOAD_URL,
            data={
                "key": self.api_key,
                "image": image_data,
                "name": name
            }
        )

        if response.status_code != 200:
            raise ImageHostingError(f"업로드 실패: {response.text}")

        data = response.json()
        if not data.get("success"):
            raise ImageHostingError(f"업로드 실패: {data}")

        return data["data"]["url"]


class CloudinaryUploader:
    """Cloudinary 이미지 호스팅 서비스 업로더

    https://cloudinary.com/ 에서 계정을 만드세요.
    무료 플랜: 월 25 크레딧 (약 25GB 저장공간 또는 25GB 대역폭)
    """

    def __init__(self,
                 cloud_name: Optional[str] = None,
                 api_key: Optional[str] = None,
                 api_secret: Optional[str] = None):
        self.cloud_name = cloud_name or os.getenv("CLOUDINARY_CLOUD_NAME")
        self.api_key = api_key or os.getenv("CLOUDINARY_API_KEY")
        self.api_secret = api_secret or os.getenv("CLOUDINARY_API_SECRET")

        if not all([self.cloud_name, self.api_key, self.api_secret]):
            raise ValueError(
                "Cloudinary 인증 정보가 필요합니다. "
                "환경변수 CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET을 설정하세요."
            )

    @property
    def upload_url(self) -> str:
        return f"https://api.cloudinary.com/v1_1/{self.cloud_name}/image/upload"

    def upload(self, image_path: str | Path) -> str:
        """이미지 업로드

        Args:
            image_path: 로컬 이미지 파일 경로

        Returns:
            업로드된 이미지 URL
        """
        image_path = Path(image_path)
        if not image_path.exists():
            raise FileNotFoundError(f"이미지 파일을 찾을 수 없습니다: {image_path}")

        import hashlib
        import time

        timestamp = str(int(time.time()))
        to_sign = f"timestamp={timestamp}{self.api_secret}"
        signature = hashlib.sha1(to_sign.encode()).hexdigest()

        with open(image_path, "rb") as f:
            response = requests.post(
                self.upload_url,
                data={
                    "api_key": self.api_key,
                    "timestamp": timestamp,
                    "signature": signature
                },
                files={"file": f}
            )

        if response.status_code != 200:
            raise ImageHostingError(f"업로드 실패: {response.text}")

        return response.json()["secure_url"]

    def upload_bytes(self, image_bytes: bytes, name: str = "image") -> str:
        """바이트 데이터로 이미지 업로드"""
        import hashlib
        import time
        import io

        timestamp = str(int(time.time()))
        to_sign = f"timestamp={timestamp}{self.api_secret}"
        signature = hashlib.sha1(to_sign.encode()).hexdigest()

        response = requests.post(
            self.upload_url,
            data={
                "api_key": self.api_key,
                "timestamp": timestamp,
                "signature": signature
            },
            files={"file": (f"{name}.png", io.BytesIO(image_bytes), "image/png")}
        )

        if response.status_code != 200:
            raise ImageHostingError(f"업로드 실패: {response.text}")

        return response.json()["secure_url"]
