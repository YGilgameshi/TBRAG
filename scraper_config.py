# scraper_config.py
# 淘宝爬虫配置文件

# ========== 访问策略配置 ==========
ACCESS_STRATEGIES = {
    "conservative": {  # 保守策略 - 最安全
        "search_ratio": 0.8,      # 80% 搜索入口
        "direct_ratio": 0.2,      # 20% 直达
        "wait_time": (10, 20),    # 商品间等待10-20秒
        "dwell_time": (5, 12),    # 页面停留5-12秒
    },
    "balanced": {  # 平衡策略 - 推荐
        "search_ratio": 0.7,
        "direct_ratio": 0.3,
        "wait_time": (5, 10),
        "dwell_time": (3, 8),
    },
    "aggressive": {  # 激进策略 - 快速但风险高
        "search_ratio": 0.5,
        "direct_ratio": 0.5,
        "wait_time": (3, 6),
        "dwell_time": (2, 5),
    }
}

# 当前使用的策略
CURRENT_STRATEGY = "balanced"

# ========== 行为模拟配置 ==========
BEHAVIOR_CONFIG = {
    # 打字速度
    "typing_speed": {
        "slow": (100, 300),     # 慢速: 100-300ms/字
        "normal": (50, 150),    # 正常: 50-150ms/字
        "fast": (20, 80),       # 快速: 20-80ms/字
    },
    
    # 滚动行为概率
    "scroll_probability": {
        "natural": 0.5,         # 50% 自然浏览
        "quick_scan": 0.3,      # 30% 快速扫描
        "detail_read": 0.15,    # 15% 仔细阅读
        "back_check": 0.05,     # 5% 回看检查
    },
    
    # 随机点击概率
    "random_click_prob": 0.3,   # 30% 执行随机点击
    
    # 图片交互概率
    "image_interaction_prob": 0.2,  # 20% 与图片交互
}

# ========== 浏览器配置 ==========
BROWSER_CONFIG = {
    "headless": False,  # 是否无头模式
    "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "viewport": {
        "width": 1920,
        "height": 1080,
    },
    "locale": "zh-CN",
    "timezone": "Asia/Shanghai",
}

# ========== 重试配置 ==========
RETRY_CONFIG = {
    "max_retries": 2,           # 最大重试次数
    "retry_wait": (5, 10),      # 重试前等待5-10秒
    "timeout": 30000,           # 页面加载超时(毫秒)
}

# ========== 输出配置 ==========
OUTPUT_CONFIG = {
    "save_images": False,       # 是否下载图片
    "output_dir": "output",     # 输出目录
    "json_indent": 2,           # JSON缩进
}

# ========== 参数标准化映射 ==========
PARAM_MAPPING = {
    # 通用字段
    "品牌": ["品牌", "Brand", "牌子", "厂牌"],
    "规格": ["规格", "净含量", "容量", "重量", "尺寸"],
    "产地": ["产地", "制造商", "生产地", "原产地", "生产商"],
    "颜色": ["颜色", "颜色分类", "色彩", "颜色系"],
    "尺码": ["尺码", "码数", "大小", "Size"],
    "材质": ["材质", "面料", "材料", "成分"],
    "适用人群": ["适用人群", "适用对象", "人群"],
    "保质期": ["保质期", "有效期"],
    
    # 奶粉品类
    "段位": ["段位", "阶段", "分段"],
    "奶源": ["奶源", "奶源地"],
    
    # 鞋类
    "鞋跟高": ["鞋跟高", "跟高"],
    "闭合方式": ["闭合方式", "系带方式"],
    
    # 服装类
    "版型": ["版型", "裁剪", "版式"],
    "领型": ["领型", "领子"],
    
    # 可以根据需要继续添加...
}

# ========== 调试配置 ==========
DEBUG_CONFIG = {
    "verbose": True,            # 是否打印详细日志
    "save_html": False,         # 是否保存页面HTML
    "save_screenshot": False,   # 是否保存截图
}
