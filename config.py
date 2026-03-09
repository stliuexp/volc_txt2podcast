"""
txt2podcast 配置文件
"""

# ============ 存储配置 ============

# 存储模式: 'local' | 'volc' | 'both'
STORAGE_MODE = 'local'

# 本地存储路径
LOCAL_STORAGE_PATH = './output'

# ============ 封面配置 ============

# 是否生成封面图片
ENABLE_COVER = False

# 封面图片尺寸 (宽, 高)
COVER_SIZE = (1400, 1400)

# 封面背景色 (RGB)
COVER_BACKGROUND_COLOR = (45, 55, 72)

# 封面文字颜色 (RGB)
COVER_TEXT_COLOR = (255, 255, 255)

# ============ TTS 配置 ============

# 发音人: BV700_streaming (灿灿-超自然音色)
TTS_VOICE_TYPE = 'BV700_streaming'

# 集群
TTS_CLUSTER = 'volcano_tts'

# 音频格式: 'mp3' | 'wav' | 'ogg_opus' | 'pcm'
TTS_AUDIO_FORMAT = 'mp3'

# 语速比例 (0.5 - 2.0)
TTS_SPEED_RATIO = 1.0

# 音量比例 (0.5 - 2.0)
TTS_VOLUME_RATIO = 1.0

# 音高比例 (0.5 - 2.0)
TTS_PITCH_RATIO = 1.0

# ============ 文本处理配置 ============

# 文本分块大小（字节），API 限制 1024 字节
TEXT_CHUNK_SIZE = 1000

# ============ TOS 配置 ============

# TOS 存储路径前缀
TOS_PATH_PREFIX = 'podcasts/'
