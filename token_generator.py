"""
火山引擎 TTS Token 生成模块

使用 AK/SK 动态生成 TTS 服务所需的 Token
"""
import datetime
import hashlib
import hmac
import json
import logging
import os
import time
from typing import Optional
from urllib.parse import quote, urlencode

import requests

logger = logging.getLogger(__name__)

# TTS 服务配置
TTS_SERVICE_DOMAIN = "open.volcengineapi.com"
TTS_API_VERSION = "2024-02-29"
TTS_REGION = "cn-north-1"
TTS_SERVICE = "tts"


class TokenGenerator:
    """火山引擎 TTS Token 生成器"""

    def __init__(
        self,
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        app_id: Optional[str] = None,
    ):
        """
        初始化 Token 生成器

        Args:
            access_key: 火山引擎 Access Key ID
            secret_key: 火山引擎 Secret Access Key
            app_id: TTS 应用 ID
        """
        self.access_key = access_key or os.getenv("VOLC_ACCESS_KEY")
        self.secret_key = secret_key or os.getenv("VOLC_SECRET_KEY")
        self.app_id = app_id or os.getenv("VOLC_APP_ID")

        if not all([self.access_key, self.secret_key, self.app_id]):
            raise ValueError(
                "缺少必要的凭证: VOLC_ACCESS_KEY, VOLC_SECRET_KEY, VOLC_APP_ID"
            )

        self._token: Optional[str] = None
        self._token_expire_time: float = 0

    def _hmac_sha256(self, key: bytes, msg: str) -> bytes:
        """HMAC-SHA256 计算"""
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    def _get_signing_key(self, date: str) -> bytes:
        """生成签名密钥"""
        k_date = self._hmac_sha256(self.secret_key.encode("utf-8"), date)
        k_region = self._hmac_sha256(k_date, TTS_REGION)
        k_service = self._hmac_sha256(k_region, TTS_SERVICE)
        return self._hmac_sha256(k_service, "request")

    def _canonical_query(self, query: dict) -> str:
        """规范化查询字符串"""
        res = []
        for key in query:
            value = str(query[key])
            res.append((quote(key, safe="-_.~"), quote(value, safe="-_.~")))
        sorted_key_vals = []
        for key, value in sorted(res):
            sorted_key_vals.append("%s=%s" % (key, value))
        return "&".join(sorted_key_vals)

    def _sign_request(
        self, method: str, path: str, query: dict, body: str, headers: dict
    ) -> None:
        """对请求进行签名"""
        format_date = datetime.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        headers["X-Date"] = format_date

        body_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        headers["X-Content-Sha256"] = body_hash

        # 收集需要签名的 headers
        signed_headers = {}
        for key in headers:
            if key in ["Content-Type", "Host"] or key.startswith("X-"):
                signed_headers[key.lower()] = headers[key]

        # 构建签名头字符串
        signed_str = ""
        for key in sorted(signed_headers.keys()):
            signed_str += key + ":" + signed_headers[key] + "\n"

        signed_headers_string = ";".join(sorted(signed_headers.keys()))

        # 构建规范请求
        canonical_request = "\n".join(
            [
                method,
                path,
                self._canonical_query(query),
                signed_str,
                signed_headers_string,
                body_hash,
            ]
        )

        # 构建待签名字符串
        credential_scope = "/".join(
            [format_date[:8], TTS_REGION, TTS_SERVICE, "request"]
        )
        signing_str = "\n".join(
            [
                "HMAC-SHA256",
                format_date,
                credential_scope,
                hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
            ]
        )

        # 计算签名
        signing_key = self._get_signing_key(format_date[:8])
        signature = hmac.new(
            signing_key, signing_str.encode("utf-8"), hashlib.sha256
        ).hexdigest()

        # 构建 Authorization header
        credential = self.access_key + "/" + credential_scope
        headers["Authorization"] = (
            "HMAC-SHA256"
            + " Credential="
            + credential
            + ", SignedHeaders="
            + signed_headers_string
            + ", Signature="
            + signature
        )

    def generate_token(self, expires: int = 3600) -> str:
        """
        生成 TTS Token

        Args:
            expires: Token 有效期（秒），默认 1 小时，最大 24 小时

        Returns:
            生成的 Token 字符串
        """
        method = "POST"
        path = "/"

        # Action 和 Version 必须放在查询参数中
        query = {
            "Action": "CreateToken",
            "Version": TTS_API_VERSION,
        }

        body = json.dumps(
            {
                "AppId": int(self.app_id),
                "Expires": min(expires, 86400),
            }
        )

        headers = {
            "Host": TTS_SERVICE_DOMAIN,
            "Content-Type": "application/json",
        }

        # 签名请求
        self._sign_request(method, path, query, body, headers)

        # 发送请求
        query_str = self._canonical_query(query)
        url = f"https://{TTS_SERVICE_DOMAIN}{path}?{query_str}"
        response = requests.post(url, data=body, headers=headers, timeout=30)
        token_data = response.json()

        if "Result" in token_data and "Token" in token_data["Result"]:
            token = token_data["Result"]["Token"]
            logger.info("Token 生成成功")
            return token
        else:
            error_msg = token_data.get("ResponseMetadata", {}).get("Error", {}).get(
                "Message", str(token_data)
            )
            raise Exception(f"生成 Token 失败: {error_msg}")

    def get_token(self, expires: int = 3600) -> str:
        """
        获取 Token（带缓存）

        如果 Token 有效且未过期，直接返回缓存的 Token；
        否则重新生成新的 Token。

        Args:
            expires: Token 有效期（秒）

        Returns:
            Token 字符串
        """
        current_time = time.time()

        # 如果 Token 存在且未过期（提前 5 分钟刷新），直接返回
        if self._token and current_time < self._token_expire_time - 300:
            return self._token

        # 生成新 Token
        self._token = self.generate_token(expires)
        self._token_expire_time = current_time + expires

        return self._token


def get_tts_token(
    access_key: Optional[str] = None,
    secret_key: Optional[str] = None,
    app_id: Optional[str] = None,
    expires: int = 3600,
) -> str:
    """
    获取 TTS Token 的便捷函数

    Args:
        access_key: 火山引擎 Access Key ID
        secret_key: 火山引擎 Secret Access Key
        app_id: TTS 应用 ID
        expires: Token 有效期（秒）

    Returns:
        Token 字符串
    """
    generator = TokenGenerator(access_key, secret_key, app_id)
    return generator.get_token(expires)


if __name__ == "__main__":
    # 测试 Token 生成
    import sys

    logging.basicConfig(level=logging.INFO)

    try:
        token = get_tts_token()
        print(f"生成的 Token: {token}")
    except Exception as e:
        print(f"错误: {e}")
        sys.exit(1)
