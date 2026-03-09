"""
存储模块 - 支持本地存储和火山引擎 TOS 云存储
"""
import logging
import os
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, Tuple

import config

logger = logging.getLogger(__name__)


class BaseStorage(ABC):
    """存储基类"""

    @abstractmethod
    def save(self, data: bytes, filename: str, content_type: str = None) -> str:
        """
        保存数据

        Args:
            data: 要保存的数据
            filename: 文件名
            content_type: 内容类型

        Returns:
            文件路径或URL
        """
        pass

    @abstractmethod
    def exists(self, filename: str) -> bool:
        """
        检查文件是否存在

        Args:
            filename: 文件名

        Returns:
            是否存在
        """
        pass


class LocalStorage(BaseStorage):
    """本地存储"""

    def __init__(self, base_path: str = None):
        """
        初始化本地存储

        Args:
            base_path: 基础路径，默认使用配置
        """
        self.base_path = base_path or config.LOCAL_STORAGE_PATH
        os.makedirs(self.base_path, exist_ok=True)

    def save(
        self, data: bytes, filename: str, content_type: str = None
    ) -> Tuple[str, str]:
        """
        保存数据到本地

        Args:
            data: 要保存的数据
            filename: 文件名
            content_type: 内容类型（未使用）

        Returns:
            (本地路径, URL) - 本地存储返回文件路径，URL为空
        """
        file_path = os.path.join(self.base_path, filename)

        with open(file_path, "wb") as f:
            f.write(data)

        logger.info(f"文件已保存到: {file_path}")
        return file_path, ""

    def exists(self, filename: str) -> bool:
        """检查文件是否存在"""
        return os.path.exists(os.path.join(self.base_path, filename))

    def get_full_path(self, filename: str) -> str:
        """获取完整路径"""
        return os.path.join(self.base_path, filename)


class TOSStorage(BaseStorage):
    """火山引擎 TOS 云存储"""

    def __init__(
        self,
        access_key: str = None,
        secret_key: str = None,
        bucket: str = None,
        region: str = None,
        endpoint: str = None,
    ):
        """
        初始化 TOS 存储

        Args:
            access_key: TOS 访问密钥
            secret_key: TOS 密钥
            bucket: 存储桶名称
            region: 区域
            endpoint: 端点
        """
        self.access_key = access_key or os.getenv("TOS_ACCESS_KEY")
        self.secret_key = secret_key or os.getenv("TOS_SECRET_KEY")
        self.bucket = bucket or os.getenv("TOS_BUCKET")
        self.region = region or os.getenv("TOS_REGION", "cn-beijing")
        self.endpoint = endpoint or os.getenv(
            "TOS_ENDPOINT", f"tos-{self.region}.volces.com"
        )

        if not all([self.access_key, self.secret_key, self.bucket]):
            raise ValueError("缺少 TOS 配置: TOS_ACCESS_KEY, TOS_SECRET_KEY, TOS_BUCKET")

        self._client = None

    @property
    def client(self):
        """延迟初始化 TOS 客户端"""
        if self._client is None:
            try:
                import tos

                self._client = tos.TosClientV2(
                    ak=self.access_key,
                    sk=self.secret_key,
                    endpoint=self.endpoint,
                    region=self.region,
                )
            except ImportError:
                raise ImportError("请安装 tos 包: pip install tos")
        return self._client

    def save(
        self, data: bytes, filename: str, content_type: str = None
    ) -> Tuple[str, str]:
        """
        保存数据到 TOS

        Args:
            data: 要保存的数据
            filename: 文件名
            content_type: 内容类型

        Returns:
            (TOS key, URL)
        """
        if content_type is None:
            # 根据文件扩展名推断类型
            ext = os.path.splitext(filename)[1].lower()
            content_types = {
                ".mp3": "audio/mpeg",
                ".wav": "audio/wav",
                ".ogg": "audio/ogg",
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
            }
            content_type = content_types.get(ext, "application/octet-stream")

        # 构建 TOS key
        key = f"{config.TOS_PATH_PREFIX}{filename}"

        try:
            self.client.put_object(
                bucket=self.bucket,
                key=key,
                content=content_type,
                body=data,
            )

            # 构建访问 URL
            url = f"https://{self.bucket}.{self.endpoint}/{key}"

            logger.info(f"文件已上传到 TOS: {key}")
            return key, url

        except Exception as e:
            logger.error(f"TOS 上传失败: {e}")
            raise

    def exists(self, filename: str) -> bool:
        """检查文件是否存在"""
        key = f"{config.TOS_PATH_PREFIX}{filename}"
        try:
            self.client.head_object(bucket=self.bucket, key=key)
            return True
        except Exception:
            return False


class StorageManager:
    """存储管理器 - 根据配置选择存储方式"""

    def __init__(self, storage_mode: str = None):
        """
        初始化存储管理器

        Args:
            storage_mode: 存储模式，默认使用配置
        """
        self.storage_mode = storage_mode or config.STORAGE_MODE
        self._local_storage = None
        self._tos_storage = None

    @property
    def local_storage(self) -> LocalStorage:
        """获取本地存储实例"""
        if self._local_storage is None:
            self._local_storage = LocalStorage()
        return self._local_storage

    @property
    def tos_storage(self) -> Optional[TOSStorage]:
        """获取 TOS 存储实例"""
        if self._tos_storage is None and self.storage_mode in ("volc", "both"):
            try:
                self._tos_storage = TOSStorage()
            except ValueError as e:
                logger.warning(f"TOS 存储初始化失败: {e}")
                return None
        return self._tos_storage

    def save(
        self, data: bytes, filename: str, content_type: str = None
    ) -> dict:
        """
        保存数据

        Args:
            data: 要保存的数据
            filename: 文件名
            content_type: 内容类型

        Returns:
            包含路径和URL的字典
        """
        result = {
            "filename": filename,
            "local_path": None,
            "tos_key": None,
            "url": None,
        }

        if self.storage_mode in ("local", "both"):
            local_path, _ = self.local_storage.save(data, filename, content_type)
            result["local_path"] = local_path

        if self.storage_mode in ("volc", "both"):
            tos = self.tos_storage
            if tos:
                tos_key, url = tos.save(data, filename, content_type)
                result["tos_key"] = tos_key
                result["url"] = url

        return result

    def exists(self, filename: str) -> bool:
        """检查文件是否存在"""
        if self.storage_mode == "local":
            return self.local_storage.exists(filename)
        elif self.storage_mode == "volc":
            tos = self.tos_storage
            return tos.exists(filename) if tos else False
        else:  # both
            local_exists = self.local_storage.exists(filename)
            tos = self.tos_storage
            tos_exists = tos.exists(filename) if tos else False
            return local_exists or tos_exists


def generate_filename(base_name: str, extension: str) -> str:
    """
    生成带时间戳的文件名

    Args:
        base_name: 基础名称
        extension: 文件扩展名（不含点）

    Returns:
        文件名
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    # 清理基础名称
    safe_name = "".join(c if c.isalnum() or c in "_-" else "_" for c in base_name)
    safe_name = safe_name[:50]  # 限制长度
    return f"{safe_name}_{timestamp}.{extension}"
