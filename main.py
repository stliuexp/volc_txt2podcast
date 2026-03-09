#!/usr/bin/env python
"""
txt2podcast - 文本转播客工具

将文本文件转换为播客音频文件，支持生成封面图片和云存储上传。
"""
import argparse
import logging
import os
import sys
from typing import Optional

from dotenv import load_dotenv

import config
from cover_generator import generate_cover
from storage import StorageManager, generate_filename
from text_processor import chunk_text, clean_text, read_text_file
from tts_client import TTSClient, TTSError, merge_audio_files

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def convert_text_to_podcast(
    input_file: str,
    output_name: Optional[str] = None,
    enable_cover: Optional[bool] = None,
    storage_mode: Optional[str] = None,
) -> dict:
    """
    将文本文件转换为播客

    Args:
        input_file: 输入文本文件路径
        output_name: 输出文件名（不含扩展名）
        enable_cover: 是否生成封面（None 使用配置）
        storage_mode: 存储模式（None 使用配置）

    Returns:
        结果字典，包含文件路径和URL
    """
    # 加载环境变量
    load_dotenv()

    # 使用参数或配置值
    enable_cover = enable_cover if enable_cover is not None else config.ENABLE_COVER
    storage_mode = storage_mode or config.STORAGE_MODE

    logger.info(f"开始处理文件: {input_file}")
    logger.info(f"存储模式: {storage_mode}")
    logger.info(f"生成封面: {enable_cover}")

    # 读取文本文件
    try:
        text = read_text_file(input_file)
        text = clean_text(text)
    except FileNotFoundError:
        logger.error(f"文件不存在: {input_file}")
        raise
    except Exception as e:
        logger.error(f"读取文件失败: {e}")
        raise

    if not text.strip():
        logger.error("文本文件为空")
        raise ValueError("文本文件为空")

    # 确定输出名称
    if not output_name:
        output_name = os.path.splitext(os.path.basename(input_file))[0]

    # 分块处理文本
    logger.info("正在分块处理文本...")
    chunks = chunk_text(text)
    logger.info(f"文本已分为 {len(chunks)} 块")

    # 初始化 TTS 客户端
    try:
        tts_client = TTSClient()
    except ValueError as e:
        logger.error(f"TTS 客户端初始化失败: {e}")
        logger.error("请确保设置了 VOLC_APP_ID 和 VOLC_ACCESS_TOKEN 环境变量")
        raise

    # 合成音频
    logger.info("正在合成音频...")

    def progress_callback(current: int, total: int):
        percent = (current / total) * 100
        logger.info(f"音频合成进度: {current}/{total} ({percent:.1f}%)")

    try:
        audio_chunks = tts_client.synthesize_chunks(chunks, progress_callback)
    except TTSError as e:
        logger.error(f"音频合成失败: {e}")
        raise

    # 合并音频
    logger.info("正在合并音频...")
    audio_data = merge_audio_files(audio_chunks)
    logger.info(f"音频合并完成，总大小: {len(audio_data) / 1024:.1f} KB")

    # 初始化存储管理器
    storage = StorageManager(storage_mode)

    # 生成文件名
    audio_filename = generate_filename(output_name, config.TTS_AUDIO_FORMAT)

    # 保存音频文件
    logger.info("正在保存音频文件...")
    audio_result = storage.save(
        audio_data, audio_filename, content_type=f"audio/{config.TTS_AUDIO_FORMAT}"
    )

    result = {
        "audio": audio_result,
        "cover": None,
    }

    # 生成封面（可选）
    if enable_cover:
        logger.info("正在生成封面...")
        try:
            # 使用文本前100个字符作为副标题
            subtitle = text[:100] + "..." if len(text) > 100 else text
            cover_data = generate_cover(output_name, subtitle)

            cover_filename = generate_filename(output_name, "png")
            cover_result = storage.save(cover_data, cover_filename, content_type="image/png")

            result["cover"] = cover_result
            logger.info("封面生成完成")
        except Exception as e:
            logger.warning(f"封面生成失败: {e}")

    # 输出结果
    logger.info("=" * 50)
    logger.info("播客生成完成!")
    logger.info("=" * 50)

    if audio_result.get("local_path"):
        logger.info(f"本地音频: {audio_result['local_path']}")
    if audio_result.get("url"):
        logger.info(f"音频链接: {audio_result['url']}")

    if result["cover"]:
        cover = result["cover"]
        if cover.get("local_path"):
            logger.info(f"本地封面: {cover['local_path']}")
        if cover.get("url"):
            logger.info(f"封面链接: {cover['url']}")

    return result


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="文本转播客工具 - 将文本文件转换为播客音频",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s input.txt                    # 使用默认配置转换
  %(prog)s input.txt -o mypodcast       # 指定输出名称
  %(prog)s input.txt --cover            # 生成封面
  %(prog)s input.txt --storage volc     # 仅上传到云存储
  %(prog)s input.txt --storage both     # 本地和云存储
        """,
    )

    parser.add_argument("input", help="输入文本文件路径")
    parser.add_argument("-o", "--output", help="输出文件名（不含扩展名）")
    parser.add_argument(
        "--cover",
        action="store_true",
        help="生成播客封面图片",
    )
    parser.add_argument(
        "--no-cover",
        action="store_true",
        help="不生成播客封面图片",
    )
    parser.add_argument(
        "--storage",
        choices=["local", "volc", "both"],
        help="存储模式: local(本地), volc(云存储), both(两者)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="显示详细日志",
    )

    args = parser.parse_args()

    # 设置日志级别
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # 确定是否生成封面
    enable_cover = None
    if args.cover:
        enable_cover = True
    elif args.no_cover:
        enable_cover = False

    # 执行转换
    try:
        convert_text_to_podcast(
            input_file=args.input,
            output_name=args.output,
            enable_cover=enable_cover,
            storage_mode=args.storage,
        )
        return 0
    except FileNotFoundError:
        logger.error(f"文件不存在: {args.input}")
        return 1
    except ValueError as e:
        logger.error(str(e))
        return 1
    except TTSError as e:
        logger.error(f"TTS 错误: {e}")
        return 1
    except Exception as e:
        logger.exception(f"未知错误: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
