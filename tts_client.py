"""
火山引擎 TTS API 客户端
"""
import json
import logging
import os
import uuid
from typing import List, Optional

import requests

import config

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# TTS API 端点
TTS_API_URL = "https://openspeech.bytedance.com/api/v1/tts"


class TTSClient:
    """火山引擎 TTS 客户端"""

    def __init__(
        self,
        app_id: Optional[str] = None,
        access_token: Optional[str] = None,
        voice_type: Optional[str] = None,
        cluster: Optional[str] = None,
        audio_format: Optional[str] = None,
    ):
        """
        初始化 TTS 客户端

        Args:
            app_id: 应用ID，默认从环境变量读取
            access_token: 访问令牌，默认从环境变量读取
            voice_type: 发音人，默认使用配置
            cluster: 集群，默认使用配置
            audio_format: 音频格式，默认使用配置
        """
        self.app_id = app_id or os.getenv("VOLC_APP_ID")
        self.access_token = access_token or os.getenv("VOLC_ACCESS_TOKEN")
        self.voice_type = voice_type or config.TTS_VOICE_TYPE
        self.cluster = cluster or config.TTS_CLUSTER
        self.audio_format = audio_format or config.TTS_AUDIO_FORMAT

        if not self.app_id or not self.access_token:
            raise ValueError("缺少必要的环境变量: VOLC_APP_ID 或 VOLC_ACCESS_TOKEN")

    def synthesize(self, text: str, req_id: Optional[str] = None) -> bytes:
        """
        将文本合成为语音

        Args:
            text: 要合成的文本
            req_id: 请求ID，可选

        Returns:
            音频数据 (bytes)

        Raises:
            TTSError: TTS API 错误
        """
        if not req_id:
            req_id = str(uuid.uuid4())

        headers = {
            "Authorization": f"Bearer;{self.access_token}",
            "Content-Type": "application/json",
        }

        payload = {
            "app": {
                "appid": self.app_id,
                "token": self.access_token,
                "cluster": self.cluster,
            },
            "user": {"uid": "txt2podcast"},
            "audio": {
                "voice_type": self.voice_type,
                "encoding": self.audio_format,
                "speed_ratio": config.TTS_SPEED_RATIO,
                "volume_ratio": config.TTS_VOLUME_RATIO,
                "pitch_ratio": config.TTS_PITCH_RATIO,
            },
            "request": {"reqid": req_id, "text": text, "operation": "query"},
        }

        logger.debug(f"TTS 请求: {json.dumps(payload, ensure_ascii=False)}")

        response = requests.post(
            TTS_API_URL, json=payload, headers=headers, timeout=60
        )

        if response.status_code != 200:
            raise TTSError(f"HTTP 错误: {response.status_code} - {response.text}")

        # 解析响应
        resp_data = response.json()

        # 检查响应状态码
        code = resp_data.get("code")
        if code != 3000:
            message = resp_data.get("message", "未知错误")
            raise TTSError(f"TTS 错误 [{code}]: {message}")

        # 返回音频数据
        audio_data = resp_data.get("data")
        if not audio_data:
            raise TTSError("响应中没有音频数据")

        # 解码 base64 音频数据
        import base64

        return base64.b64decode(audio_data)

    def synthesize_chunks(
        self, text_chunks: List[str], progress_callback=None
    ) -> List[bytes]:
        """
        合成多个文本块的音频

        Args:
            text_chunks: 文本块列表
            progress_callback: 进度回调函数 (current, total)

        Returns:
            音频数据列表
        """
        audio_chunks = []
        total = len(text_chunks)

        for i, chunk in enumerate(text_chunks):
            logger.info(f"正在合成音频 {i + 1}/{total}...")
            try:
                audio = self.synthesize(chunk)
                audio_chunks.append(audio)

                if progress_callback:
                    progress_callback(i + 1, total)
            except TTSError as e:
                logger.error(f"合成第 {i + 1} 块失败: {e}")
                raise

        return audio_chunks


class TTSError(Exception):
    """TTS 错误"""

    pass


def merge_audio_files(audio_chunks: List[bytes], output_format: str = None) -> bytes:
    """
    合并多个音频块

    对于 mp3 格式，可以直接拼接字节流
    对于其他格式可能需要更复杂的处理

    Args:
        audio_chunks: 音频数据列表
        output_format: 输出格式

    Returns:
        合并后的音频数据
    """
    if not audio_chunks:
        return b""

    if output_format is None:
        output_format = config.TTS_AUDIO_FORMAT

    # MP3 和 PCM 可以直接拼接
    if output_format in ("mp3", "pcm"):
        return b"".join(audio_chunks)

    # 其他格式需要特殊处理（简化处理，直接拼接）
    logger.warning(f"格式 {output_format} 可能不支持直接拼接，尝试直接合并")
    return b"".join(audio_chunks)
