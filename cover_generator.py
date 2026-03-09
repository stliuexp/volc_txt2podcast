"""
封面图片生成模块
"""
import logging
import textwrap
from datetime import datetime
from typing import Tuple

from PIL import Image, ImageDraw, ImageFont

import config

logger = logging.getLogger(__name__)


class CoverGenerator:
    """播客封面生成器"""

    def __init__(
        self,
        size: Tuple[int, int] = None,
        background_color: Tuple[int, int, int] = None,
        text_color: Tuple[int, int, int] = None,
    ):
        """
        初始化封面生成器

        Args:
            size: 封面尺寸
            background_color: 背景色
            text_color: 文字颜色
        """
        self.size = size or config.COVER_SIZE
        self.background_color = background_color or config.COVER_BACKGROUND_COLOR
        self.text_color = text_color or config.COVER_TEXT_COLOR

    def generate(
        self, title: str, subtitle: str = None, output_path: str = None
    ) -> bytes:
        """
        生成封面图片

        Args:
            title: 播客标题
            subtitle: 副标题（可选）
            output_path: 输出路径（可选，用于保存到文件）

        Returns:
            PNG 图片数据 (bytes)
        """
        # 创建图片
        img = Image.new("RGB", self.size, self.background_color)
        draw = ImageDraw.Draw(img)

        # 加载字体（使用默认字体，如需自定义可修改）
        try:
            # 尝试加载系统中文字体
            title_font = ImageFont.truetype("msyh.ttc", 80)  # 微软雅黑
            subtitle_font = ImageFont.truetype("msyh.ttc", 40)
            date_font = ImageFont.truetype("msyh.ttc", 30)
        except (OSError, IOError):
            # 使用默认字体
            logger.warning("无法加载中文字体，使用默认字体")
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
            date_font = ImageFont.load_default()

        width, height = self.size

        # 绘制标题（居中，自动换行）
        title_wrapped = textwrap.wrap(title, width=12)
        title_y = height // 3

        for line in title_wrapped[:3]:  # 最多3行
            bbox = draw.textbbox((0, 0), line, font=title_font)
            line_width = bbox[2] - bbox[0]
            x = (width - line_width) // 2
            draw.text((x, title_y), line, font=title_font, fill=self.text_color)
            title_y += 100

        # 绘制副标题
        if subtitle:
            subtitle_wrapped = textwrap.wrap(subtitle, width=20)
            subtitle_y = height // 2 + 50

            for line in subtitle_wrapped[:2]:  # 最多2行
                bbox = draw.textbbox((0, 0), line, font=subtitle_font)
                line_width = bbox[2] - bbox[0]
                x = (width - line_width) // 2
                draw.text((x, subtitle_y), line, font=subtitle_font, fill=self.text_color)
                subtitle_y += 50

        # 绘制日期
        date_str = datetime.now().strftime("%Y-%m-%d")
        bbox = draw.textbbox((0, 0), date_str, font=date_font)
        date_width = bbox[2] - bbox[0]
        date_x = (width - date_width) // 2
        date_y = height - 100
        draw.text((date_x, date_y), date_str, font=date_font, fill=self.text_color)

        # 添加装饰边框
        border_color = (
            min(255, self.text_color[0] + 50),
            min(255, self.text_color[1] + 50),
            min(255, self.text_color[2] + 50),
        )
        border_width = 20
        draw.rectangle(
            [border_width, border_width, width - border_width, height - border_width],
            outline=border_color,
            width=5,
        )

        # 转换为 bytes
        from io import BytesIO

        buffer = BytesIO()
        img.save(buffer, format="PNG")
        img_data = buffer.getvalue()

        # 如果指定了输出路径，保存到文件
        if output_path:
            img.save(output_path, format="PNG")
            logger.info(f"封面已保存到: {output_path}")

        return img_data


def generate_cover(
    title: str, subtitle: str = None, output_path: str = None
) -> bytes:
    """
    生成播客封面的便捷函数

    Args:
        title: 播客标题
        subtitle: 副标题
        output_path: 输出路径

    Returns:
        PNG 图片数据
    """
    generator = CoverGenerator()
    return generator.generate(title, subtitle, output_path)
