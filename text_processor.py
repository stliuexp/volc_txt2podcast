"""
文本处理模块 - 负责文本分块处理
"""
import re
from typing import List

import config


def split_into_sentences(text: str) -> List[str]:
    """
    将文本按句子分割

    Args:
        text: 输入文本

    Returns:
        句子列表
    """
    # 匹配中英文句子结束符号
    sentence_endings = re.compile(r'([。！？.!?]+)')
    parts = sentence_endings.split(text)

    sentences = []
    current = ""

    for part in parts:
        current += part
        # 如果是句子结束符号，完成当前句子
        if sentence_endings.match(part):
            if current.strip():
                sentences.append(current.strip())
            current = ""

    # 处理剩余文本
    if current.strip():
        sentences.append(current.strip())

    return sentences


def get_text_size(text: str) -> int:
    """
    获取文本的字节大小（UTF-8编码）

    Args:
        text: 输入文本

    Returns:
        字节大小
    """
    return len(text.encode('utf-8'))


def chunk_text(text: str, max_size: int = None) -> List[str]:
    """
    将长文本分块，确保每块不超过最大字节数

    Args:
        text: 输入文本
        max_size: 每块最大字节数，默认使用配置值

    Returns:
        文本块列表
    """
    if max_size is None:
        max_size = config.TEXT_CHUNK_SIZE

    # 如果文本本身不超过限制，直接返回
    if get_text_size(text) <= max_size:
        return [text] if text.strip() else []

    # 按句子分割
    sentences = split_into_sentences(text)

    chunks = []
    current_chunk = ""

    for sentence in sentences:
        sentence_size = get_text_size(sentence)
        current_size = get_text_size(current_chunk)

        # 如果单个句子就超过限制，需要进一步分割
        if sentence_size > max_size:
            # 先保存当前块
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
                current_chunk = ""

            # 按字/词分割超长句子
            sub_chunks = _split_long_sentence(sentence, max_size)
            chunks.extend(sub_chunks)
            continue

        # 如果添加这个句子会超过限制，保存当前块并开始新块
        if current_size + sentence_size > max_size:
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = sentence
        else:
            current_chunk += sentence

    # 处理最后一块
    if current_chunk.strip():
        chunks.append(current_chunk.strip())

    return chunks


def _split_long_sentence(sentence: str, max_size: int) -> List[str]:
    """
    分割超长句子（按字符分割）

    Args:
        sentence: 超长句子
        max_size: 每块最大字节数

    Returns:
        分割后的文本块列表
    """
    chunks = []
    current = ""

    for char in sentence:
        test = current + char
        if get_text_size(test) > max_size:
            if current:
                chunks.append(current)
            current = char
        else:
            current = test

    if current:
        chunks.append(current)

    return chunks


def clean_text(text: str) -> str:
    """
    清理文本，移除多余空白

    Args:
        text: 输入文本

    Returns:
        清理后的文本
    """
    # 移除多余空白
    text = re.sub(r'\s+', ' ', text)
    # 移除行首行尾空白
    text = text.strip()
    return text


def read_text_file(file_path: str) -> str:
    """
    读取文本文件

    Args:
        file_path: 文件路径

    Returns:
        文件内容
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()
