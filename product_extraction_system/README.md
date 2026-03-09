# 商品数据增强提取系统

## 📋 系统概述

这是一个完整的商品数据增强提取系统，用于从电商平台商品详情中：
1. OCR识别详情图文字
2. 提取完整成分列表
3. 匹配核心护肤知识库（28个成分）
4. 提取结构化卖点
5. 生成质量评估报告

## 🗂️ 文件结构

```
.
├── enhanced_product_extractor.py  # 核心提取器
├── quality_analyzer.py            # 质量分析工具
├── quick_test.py                  # 快速测试脚本
├── core_28_ingredients_knowledge_base.json  # 核心知识库
├── README.md                      # 本文档
│
├── raw_data/                      # 原始商品JSON（2000条）
│   ├── 17289238843.json
│   ├── ...
│
├── processed_data_50/             # 处理后的数据（50条测试）
│   ├── 17289238843.json
│   ├── ...
│   ├── _processing_report.json
│   └── _quality_analysis_report.json
│
└── detail_images/                 # 下载的详情图
    ├── 17289238843/
    │   ├── 17289238843_00.jpg
    │   ├── 17289238843_01.jpg
    │   └── ...
```

## 🚀 快速开始

### 1. 测试单个商品（推荐先做）

```bash
python quick_test.py
```

这会处理 `17289238843.json` 并输出到 `test_output.json`，验证整个流程是否正常。

### 2. 批量处理50条（第一轮测试）

```python
from enhanced_product_extractor import EnhancedProductExtractor, batch_process

# 初始化
extractor = EnhancedProductExtractor(
    dashscope_api_key="你的API_KEY",
    core_knowledge_path="core_28_ingredients_knowledge_base.json"
)

# 处理前50条
batch_process(
    input_dir="raw_data",
    output_dir="processed_data_50",
    extractor=extractor,
    max_files=50
)
```

**预计时间**: 3-4小时（包含下载图片、OCR、LLM调用）

### 3. 质量分析

```bash
python quality_analyzer.py
```

或在代码中：

```python
from quality_analyzer import analyze_directory

result = analyze_directory("processed_data_50", save_report=True)
```

会生成详细的质量报告，包括：
- OCR成功率
- 成分提取成功率
- 知识库匹配统计
- 课题指标评估

### 4. 根据分析结果调整

查看报告，如果某些指标不达标：
- OCR成功率低 → 检查图片质量、调整OCR参数
- 成分提取失败 → 优化提示词
- 匹配率低 → 扩展别名映射表

### 5. 正式批量处理500条

```python
batch_process(
    input_dir="raw_data",
    output_dir="processed_data_500",
    extractor=extractor,
    max_files=500
)
```

**预计时间**: 8-10小时

## 📊 输出数据格式

处理后的JSON格式：

```json
{
  "item_id": "17289238843",
  "title": "薇诺娜第二代特护霜...",
  "url": "https://...",
  
  "item_dict": {...},  // 原始参数
  "evaluate_dict": {...},
  
  "images": {
    "urls": [...],
    "local_paths": [...],
    "ocr_raw_texts": [...]
  },
  
  "ingredients": {
    "extraction_success": true,
    "full_ingredient_list": ["水", "甘油", "烟酰胺", ...],
    "key_actives": [
      {
        "name": "烟酰胺",
        "position": 3,
        "concentration": "5%",
        "matched_knowledge": {
          "ingredient_id": "ing_002",
          "name_zh": "烟酰胺",
          "category": "多功能活性成分",
          "functions": ["美白", "抗衰老", "控油"],
          "effective_concentration": {"美白": "≥2%", "抗衰老": "≥5%"},
          "quality_score": 0.96
        },
        "confidence": 1.0
      }
    ],
    "matched_core_count": 2,
    "unmatched_ingredients": [...]
  },
  
  "selling_points": {
    "核心功能": ["舒缓敏感", "修护屏障"],
    "成分配方": ["青刺果油", "马齿苋提取物"],
    "技术创新": [...]
  },
  
  "quality_metadata": {
    "ocr_success_rate": 0.8,
    "ingredient_extraction_confidence": 0.9,
    "knowledge_match_score": 0.75
  }
}
```

## 🎯 课题指标对应

| 课题指标 | 系统指标 | 目标值 |
|---------|---------|--------|
| 信息获取覆盖度 | OCR成功率≥90%的商品占比 | ≥90% |
| 信息获取准确性 | 成分提取置信度 | ≥90% |
| 知识库匹配覆盖 | 有匹配成分的商品占比 | ≥60% |

## ⚙️ 核心配置

### API配置

```python
DASHSCOPE_API_KEY = "你的密钥"  # 阿里云Qwen-Long
```

### 提取器参数

```python
EnhancedProductExtractor(
    dashscope_api_key="...",
    core_knowledge_path="core_28_ingredients_knowledge_base.json"
)
```

### 批处理参数

```python
batch_process(
    input_dir="raw_data",      # 输入目录
    output_dir="output",       # 输出目录
    extractor=extractor,
    max_files=50               # 限制处理数量，None=全部
)
```

## 🔍 核心功能说明

### 1. 成分提取逻辑

使用LLM从OCR文本中识别：
- 完整成分列表（按添加顺序）
- 标注了浓度的成分
- 提取置信度评分

**提示词策略**：
- 要求只从OCR文本提取，不编造
- 识别"全成分表"关键区域
- 提取浓度信息（如"烟酰胺5%"）

### 2. 知识库匹配逻辑

**多层匹配策略**：
1. 精确匹配：中文名完全一致
2. 别名匹配：INCI名、英文名
3. 大小写不敏感

**匹配置信度**：
- 精确匹配：1.0
- 别名匹配：0.95

### 3. 防幻觉机制

- ✅ 只从OCR文本提取，不允许编造
- ✅ LLM返回置信度<0.7时标记"需人工核查"
- ✅ 所有信息来源可追溯（OCR文本、知识库）

## 📈 质量监控

### 实时监控

每个商品处理完会打印：
```
✓ 成分提取完成
  - 总成分数: 25
  - 标注浓度: 3个
  - 置信度: 0.92

✓ 匹配完成
  - 匹配到核心成分: 4个
  - 匹配率: 16.0%
  - 匹配成分: 烟酰胺, 透明质酸, 甘油, 神经酰胺
```

### 批量报告

处理完成后自动生成：
- `_processing_report.json`：每个文件的处理状态
- `_quality_analysis_report.json`：汇总质量分析

## ⚠️ 常见问题

### Q1: OCR识别失败？
**原因**：图片下载失败、文件损坏、图片中无文字  
**解决**：检查网络、验证图片URL有效性

### Q2: 成分提取失败？
**原因**：OCR文本中没有成分表、格式不规范  
**解决**：查看`ocr_raw_texts`，确认是否有成分信息

### Q3: 匹配率低？
**原因**：商品成分与核心28个成分重叠少  
**这是正常的**！不是所有商品都含有核心成分。

### Q4: API调用超时？
**原因**：网络问题、API限流  
**解决**：增加`time.sleep()`间隔、检查API额度

## 🔧 高级用法

### 只处理指定商品ID

```python
specific_ids = ["17289238843", "12345678"]

for json_file in Path("raw_data").glob("*.json"):
    with open(json_file) as f:
        data = json.load(f)
    
    if data['item_id'] in specific_ids:
        result = extractor.process_product(data)
        # 保存...
```

### 跳过已处理的文件

```python
processed_ids = set()
for f in Path("processed_data_50").glob("*.json"):
    with open(f) as file:
        data = json.load(file)
        processed_ids.add(data['item_id'])

# 只处理未处理的
for json_file in Path("raw_data").glob("*.json"):
    with open(json_file) as f:
        data = json.load(f)
    
    if data['item_id'] not in processed_ids:
        # 处理...
```

### 自定义成分提取提示词

修改 `enhanced_product_extractor.py` 中的 `extract_ingredients()` 方法中的 `prompt` 变量。

## 📞 支持

如有问题，检查：
1. API密钥是否有效
2. 知识库文件是否存在
3. 输入JSON格式是否正确
4. 网络连接是否正常

## 🎉 下一步

完成50条测试后：
1. 查看质量报告
2. 抽检5-10个样本，验证准确性
3. 如果达标，继续处理500条
4. 如果不达标，调整参数后重新测试
