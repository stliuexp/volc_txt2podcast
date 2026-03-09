。项目结构如下：

  txt2podcast_t1/
  ├── config.py           # 配置文件
  ├── main.py             # 主入口
  ├── tts_client.py       # TTS API 客户端
  ├── storage.py          # 存储模块（本地 + TOS）
  ├── text_processor.py   # 文本处理（分块）
  ├── cover_generator.py  # 封面生成（可选）
  ├── requirements.txt    # 依赖
  ├── .env.example        # 环境变量模板
  ├── project.md          # 需求文档
  └── CLAUDE.md           # 项目指南

  使用步骤

  1. 安装依赖
  python -m venv .venv
  .venv\Scripts\activate
  pip install -r requirements.txt

  2. 配置环境变量
  cp .env.example .env
  # 编辑 .env 文件，填入火山引擎凭证

  3. 运行转换
  # 基础用法
  python main.py input.txt

  # 指定输出名称
  python main.py input.txt -o mypodcast

  # 生成封面
  python main.py input.txt --cover

  # 使用云存储
  python main.py input.txt --storage volc

  # 本地和云存储
  python main.py input.txt --storage both

  配置说明 (config.py)

  ┌──────────────────┬───────────────────┬───────────────────────────┐
  │      配置项      │      默认值       │           说明            │
  ├──────────────────┼───────────────────┼───────────────────────────┤
  │ STORAGE_MODE     │ 'local'           │ 存储模式: local/volc/both │
  ├──────────────────┼───────────────────┼───────────────────────────┤
  │ ENABLE_COVER     │ False             │ 是否生成封面              │
  ├──────────────────┼───────────────────┼───────────────────────────┤
  │ TTS_VOICE_TYPE   │ 'BV700_streaming' │ 发音人                    │
  ├──────────────────┼───────────────────┼───────────────────────────┤
  │ TTS_AUDIO_FORMAT │ 'mp3'             │ 音频格式                  │
  ├──────────────────┼───────────────────┼───────────────────────────┤
  │ TEXT_CHUNK_SIZE  │ 1000              │ 文本分块大小              │
  └──────────────────┴───────────────────┴───────────────────────────┘

