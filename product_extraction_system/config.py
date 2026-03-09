"""
配置文件
=======
所有可配置的参数集中在这里
"""

# ==================== API配置 ====================
DASHSCOPE_API_KEY = "sk-d7859f1210fe4683af6fde7d40960a1f"

# ==================== 路径配置 ====================
# 核心知识库路径
CORE_KNOWLEDGE_PATH = "core_28_ingredients_knowledge_base.json"

# 原始数据目录
RAW_DATA_DIR = "raw_data"

# 处理后数据输出目录
PROCESSED_DATA_DIR_50 = "processed_data_50"
PROCESSED_DATA_DIR_500 = "processed_data_500"

# 详情图保存目录
DETAIL_IMAGES_DIR = "detail_images"

# ==================== 处理参数 ====================
# 批处理数量限制
MAX_FILES_TEST = 50      # 测试阶段
MAX_FILES_PRODUCTION = 500  # 正式阶段

# API调用间隔（秒）
API_SLEEP_INTERVAL = 10

# OCR置信度阈值
OCR_CONFIDENCE_THRESHOLD = 0.5

# ==================== 质量指标阈值 ====================
# 课题要求的指标
TARGET_OCR_COVERAGE = 0.90              # 信息获取覆盖度
TARGET_EXTRACTION_ACCURACY = 0.90       # 成分提取准确性
TARGET_KNOWLEDGE_MATCH_COVERAGE = 0.60  # 知识库匹配覆盖

# ==================== LLM参数 ====================
LLM_MODEL = "qwen-long-2025-01-25"
LLM_TEMPERATURE = 0.1

# ==================== OCR参数 ====================
OCR_LANG = 'ch'
OCR_USE_GPU = False

# ==================== 调试选项 ====================
DEBUG_MODE = False  # 是否打印详细调试信息
SAVE_OCR_TEXT = True  # 是否保存OCR原始文本
