# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

基于火山引擎 API 的文本转播客工具。核心功能：
- 读取文本文件，转换为播客音频（TTS）
- 可选生成播客封面图片
- 支持本地存储和火山引擎云存储
- 生成播客链接

## 开发环境

- Python 3.10+
- 使用 `venv` 管理虚拟环境

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境 (Windows)
.venv\Scripts\activate

# 激活虚拟环境 (Linux/macOS)
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

## 配置管理

配置通过 `config.py` 管理，支持：
- `ENABLE_COVER`: 是否生成封面图片（默认 False）
- `STORAGE_MODE`: 存储模式 - `local` / `volc` / `both`
- `LOCAL_STORAGE_PATH`: 本地存储路径（默认当前目录）
- 火山引擎 API 凭证通过环境变量配置

## 技术实现要点

### 核心功能模块

1. **文本转语音 (TTS)** - 将文本转换为播客音频
   - 火山引擎 TTS API（需查找正确的 TTS 文档，project.md 中的链接指向 ASR）
   - 注意：豆包语音产品线包含 ASR（语音识别）和 TTS（语音合成），本项目需使用 TTS

2. **封面图片生成**（可选，`config.py` 控制）
   - 可使用 AI 图像生成 API

3. **文件存储**
   - 本地存储：`LOCAL_STORAGE_PATH` 配置
   - 火山引擎云存储：需配置 TOS（对象存储）凭证

### 环境变量配置

```bash
# 火山引擎 TTS 服务
VOLC_ACCESS_KEY=your_access_key
VOLC_APP_ID=your_app_id

# 火山引擎对象存储 (TOS) - 如需云存储
TOS_ACCESS_KEY=your_tos_access_key
TOS_SECRET_KEY=your_tos_secret_key
TOS_BUCKET=your_bucket_name
TOS_REGION=cn-beijing
```

## 参考文档

- 豆包语音合成2.0：https://www.volcengine.com/docs/6561/1871062
- 支持功能：语音指令（情绪/方言/语气）、引用上文、语音标签
