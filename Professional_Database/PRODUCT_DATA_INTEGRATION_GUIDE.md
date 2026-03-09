# 商品数据接入指南

## 📖 概述

护肤品RAG系统已完成专业知识库构建（28个核心成分 + 31个AVP + 专业知识），现在需要接入商品数据以完成完整的推荐功能。

---

## 🎯 商品数据要求

### 必需字段

```json
{
  "item_id": "商品唯一ID",
  "title": "商品标题",
  "brand": "品牌名称",
  "category": "产品分类",  // 如：精华液、面霜、洁面乳
  "ingredients": ["成分1", "成分2", "..."],  // 核心成分列表
  "attributes": ["属性1", "属性2", "..."],   // 产品属性
  "price": 299.0,
  "rating": 4.8,
  "description": "商品描述"
}
```

### 推荐字段（可选但有助于提升推荐质量）

```json
{
  "sales": 10000,  // 销量
  "reviews_count": 5000,  // 评论数
  "image_url": "https://...",  // 商品图片
  "detail_url": "https://...",  // 详情页链接
  "specifications": {  // 规格参数
    "net_content": "30ml",
    "shelf_life": "3年",
    "适用肤质": "所有肤质"
  },
  "parsed_parameters": {  // 解析后的参数
    "参数名": "参数值"
  }
}
```

---

## 🔧 三种接入方式

### 方式1: 直接添加商品列表

适用于：已经有结构化的商品数据

```python
from Professional_Database.final_skincare_rag_system import SkincareRAGSystem

# 初始化系统
rag = SkincareRAGSystem()

# 准备商品数据
products = [
    {
        "item_id": "P001",
        "title": "某品牌玻尿酸保湿精华液",
        "brand": "某品牌",
        "category": "精华液",
        "ingredients": ["透明质酸", "烟酰胺", "甘油"],
        "attributes": ["深层保湿", "锁水能力", "提亮肤色"],
        "price": 299.0,
        "rating": 4.8,
        "description": "含高浓度玻尿酸，深层补水保湿"
    },
    # ... 更多商品
]

# 添加到系统
rag.kb.add_product_database(products)

# 重新构建知识库
rag.build_knowledge_base(
    core_ingredients_file="core_28_ingredients_knowledge_base.json",
    avp_mappings_file="avp_31_mappings_knowledge_base.json",
    product_json_dir=None,  # 不从文件加载
    save_path="skincare_kb_with_products.pkl"
)
```

### 方式2: 从JSON目录加载

适用于：商品数据已经存储为JSON文件

```python
from Professional_Database.final_skincare_rag_system import SkincareRAGSystem

rag = SkincareRAGSystem()

# 从JSON目录加载商品
# 目录结构：
# products_json/
#   ├── product_001.json
#   ├── product_002.json
#   └── ...

rag.build_knowledge_base(
    core_ingredients_file="core_28_ingredients_knowledge_base.json",
    avp_mappings_file="avp_31_mappings_knowledge_base.json",
    product_json_dir="products_json",  # 商品JSON目录
    save_path="skincare_kb_with_products.pkl"
)
```

每个JSON文件格式：

```json
{
  "item_id": "P001",
  "title": "...",
  "parameters": {
    "品牌": "某品牌",
    "规格": "30ml",
    "功效": "保湿"
  },
  "images": [
    "https://img1.jpg",
    "https://img2.jpg"
  ],
  "reviews": {
    "total": 5000,
    "positive_rate": 0.95
  },
  "parsed_data": {
    "ingredients": ["成分1", "成分2"],
    "attributes": ["属性1", "属性2"]
  }
}
```

### 方式3: 使用采集器自动采集（课题一）

适用于：需要从淘宝等平台采集商品数据

参考课题一的成果，使用八爪鱼API或自定义采集脚本。

---

## 📊 商品数据处理流程

### 步骤1: 原始数据采集

使用课题一的方法采集淘宝商品数据：

```python
# 使用八爪鱼API（参考Open_ApiSamples）
from Open_ApiSamples.main import Data_Collection_Related

collector = Data_Collection_Related()
data_list = collector.Get_unexported_data(token=token_str, taskId=task_id, size='100')

# 保存原始数据
import json
with open('raw_products.json', 'w', encoding='utf-8') as f:
    json.dump(data_list, f, ensure_ascii=False, indent=2)
```

### 步骤2: 数据清洗和解析

```python
def parse_product_data(raw_data: dict) -> dict:
    """
    解析原始商品数据
    
    Args:
        raw_data: 八爪鱼采集的原始数据
        
    Returns:
        标准化的商品数据
    """
    # 提取基础信息
    product = {
        "item_id": raw_data.get('商品ID', ''),
        "title": raw_data.get('标题', ''),
        "brand": extract_brand(raw_data),  # 自定义提取函数
        "category": extract_category(raw_data),
        "price": float(raw_data.get('价格', 0)),
        "rating": float(raw_data.get('评分', 0)),
        "sales": int(raw_data.get('销量', 0))
    }
    
    # 解析参数表（从参数解析结果）
    parameters = raw_data.get('参数解析', {})
    product['ingredients'] = extract_ingredients(parameters)
    
    # 解析详情图（从详情图特征提取结果）
    detail_features = raw_data.get('详情图特征提取结果', {})
    product['attributes'] = extract_attributes(detail_features)
    
    # 商品描述
    product['description'] = generate_description(product)
    
    return product


def extract_ingredients(parameters: dict) -> list:
    """从参数中提取成分列表"""
    ingredients = []
    
    # 查找"成分"相关字段
    for key, value in parameters.items():
        if '成分' in key or '配方' in key:
            # 解析成分字符串
            ingredients.extend(parse_ingredient_string(value))
    
    return list(set(ingredients))  # 去重


def extract_attributes(detail_features: dict) -> list:
    """从详情图特征中提取属性"""
    attributes = []
    
    # 根据关键词映射属性
    keyword_to_attr = {
        '保湿': '深层保湿',
        '补水': '深层保湿',
        '美白': '美白提亮',
        '淡斑': '淡化色斑',
        '控油': '控油清爽',
        '祛痘': '祛痘消炎',
        '舒缓': '舒缓镇静',
        '修护': '修护皮肤屏障'
    }
    
    # 从特征中匹配
    feature_text = str(detail_features)
    for keyword, attr in keyword_to_attr.items():
        if keyword in feature_text:
            attributes.append(attr)
    
    return list(set(attributes))


# 批量处理
with open('raw_products.json', 'r', encoding='utf-8') as f:
    raw_products = json.load(f)

parsed_products = []
for raw in raw_products:
    try:
        product = parse_product_data(raw)
        parsed_products.append(product)
    except Exception as e:
        print(f"解析失败: {e}")
        continue

# 保存解析后的数据
with open('parsed_products.json', 'w', encoding='utf-8') as f:
    json.dump(parsed_products, f, ensure_ascii=False, indent=2)
```

### 步骤3: 数据验证

```python
def validate_product(product: dict) -> tuple[bool, str]:
    """
    验证商品数据完整性
    
    Returns:
        (是否有效, 错误信息)
    """
    # 检查必需字段
    required_fields = ['item_id', 'title', 'ingredients', 'attributes']
    
    for field in required_fields:
        if field not in product or not product[field]:
            return False, f"缺少必需字段: {field}"
    
    # 检查数据类型
    if not isinstance(product['ingredients'], list):
        return False, "ingredients必须是列表"
    
    if not isinstance(product['attributes'], list):
        return False, "attributes必须是列表"
    
    # 检查数据质量
    if len(product['ingredients']) == 0:
        return False, "成分列表为空"
    
    if len(product['attributes']) == 0:
        return False, "属性列表为空"
    
    return True, ""


# 验证所有商品
valid_products = []
invalid_count = 0

for product in parsed_products:
    is_valid, error = validate_product(product)
    if is_valid:
        valid_products.append(product)
    else:
        print(f"无效商品: {product.get('title', 'N/A')} - {error}")
        invalid_count += 1

print(f"\n验证完成:")
print(f"  有效商品: {len(valid_products)}")
print(f"  无效商品: {invalid_count}")
print(f"  有效率: {len(valid_products)/(len(valid_products)+invalid_count):.1%}")
```

### 步骤4: 接入RAG系统

```python
from Professional_Database.final_skincare_rag_system import SkincareRAGSystem

# 加载有效商品
with open('parsed_products.json', 'r', encoding='utf-8') as f:
    valid_products = json.load(f)

# 初始化RAG系统并添加商品
rag = SkincareRAGSystem()

rag.build_knowledge_base(
    core_ingredients_file="core_28_ingredients_knowledge_base.json",
    avp_mappings_file="avp_31_mappings_knowledge_base.json",
    product_json_dir=None,
    save_path="skincare_kb_temp.pkl"
)

# 添加商品数据
rag.kb.add_product_database(valid_products)

# 重新构建包含商品的知识库
all_texts = rag.kb.export_for_rag()
rag.vector_store = SimpleVectorStore()

metadatas = []
for text in all_texts:
    if '【商品】' in text:
        source_type = '商品数据库'
    elif '【成分】' in text:
        source_type = '核心成分知识库'
    elif '【AVP映射】' in text:
        source_type = 'AVP知识库'
    else:
        source_type = '专业知识库'

    metadatas.append({'source': source_type})

rag.vector_store.add_texts(all_texts, metadatas)
rag.save_knowledge_base("skincare_kb_complete.pkl")

print(f"✅ 完整知识库构建完成！")
print(f"   总文档数: {len(all_texts)}")
print(f"   商品数: {len(valid_products)}")
```

---

## 🎯 推荐的商品数量

根据课题要求和实际需求：

| 类别 | 推荐数量 | 说明 |
|------|---------|------|
| 最小可用 | 50-100个 | 能够演示基本功能 |
| **推荐数量** | **300-500个** | 覆盖主要品类和品牌 |
| 理想数量 | 1000+个 | 全面覆盖市场 |

### 采集策略建议

1. **按品类采集**：
   - 洁面乳：50个
   - 化妆水：50个
   - 精华液：100个
   - 面霜/乳液：100个
   - 面膜：50个
   - 其他：50个

2. **按价格区间**：
   - 平价（<100元）：40%
   - 中端（100-300元）：40%
   - 高端（>300元）：20%

3. **按品牌类型**：
   - 国际大牌：30%
   - 药妆品牌：30%
   - 国货品牌：30%
   - 小众品牌：10%

---

## 📈 数据质量评估

```python
def evaluate_product_data_quality(products: list) -> dict:
    """评估商品数据质量"""
    
    stats = {
        "total": len(products),
        "with_ingredients": 0,
        "with_attributes": 0,
        "with_brand": 0,
        "avg_ingredient_count": 0,
        "avg_attribute_count": 0
    }
    
    ingredient_counts = []
    attribute_counts = []
    
    for product in products:
        if product.get('ingredients'):
            stats['with_ingredients'] += 1
            ingredient_counts.append(len(product['ingredients']))
        
        if product.get('attributes'):
            stats['with_attributes'] += 1
            attribute_counts.append(len(product['attributes']))
        
        if product.get('brand'):
            stats['with_brand'] += 1
    
    stats['avg_ingredient_count'] = np.mean(ingredient_counts) if ingredient_counts else 0
    stats['avg_attribute_count'] = np.mean(attribute_counts) if attribute_counts else 0
    
    stats['ingredient_completeness'] = stats['with_ingredients'] / stats['total']
    stats['attribute_completeness'] = stats['with_attributes'] / stats['total']
    stats['brand_completeness'] = stats['with_brand'] / stats['total']
    
    return stats


# 使用示例
stats = evaluate_product_data_quality(valid_products)

print("商品数据质量评估:")
print(f"  总商品数: {stats['total']}")
print(f"  成分完整率: {stats['ingredient_completeness']:.1%}")
print(f"  属性完整率: {stats['attribute_completeness']:.1%}")
print(f"  品牌完整率: {stats['brand_completeness']:.1%}")
print(f"  平均成分数: {stats['avg_ingredient_count']:.1f}")
print(f"  平均属性数: {stats['avg_attribute_count']:.1f}")
```

---

## 🚨 常见问题

### Q1: 成分名称不统一怎么办？

**问题**：同一成分有多种叫法，如"透明质酸" vs "玻尿酸"

**解决方案**：建立成分别名映射表

```python
INGREDIENT_ALIASES = {
    "透明质酸": ["玻尿酸", "Hyaluronic Acid", "HA"],
    "烟酰胺": ["维生素B3", "Niacinamide", "VB3"],
    "视黄醇": ["A醇", "Retinol", "维A醇"],
    # ... 更多
}

def normalize_ingredient(ingredient: str) -> str:
    """标准化成分名称"""
    for standard_name, aliases in INGREDIENT_ALIASES.items():
        if ingredient in aliases:
            return standard_name
    return ingredient
```

### Q2: 如何从商品标题/描述中提取成分？

**解决方案**：使用LLM或正则表达式

```python
def extract_ingredients_from_text(text: str) -> list:
    """从文本中提取成分"""
    # 方法1: 关键词匹配
    known_ingredients = [
        "玻尿酸", "烟酰胺", "维生素C", "神经酰胺",
        "视黄醇", "水杨酸", "果酸", "熊果苷"
        # ... 从28个核心成分扩展
    ]
    
    found_ingredients = []
    for ingredient in known_ingredients:
        if ingredient in text:
            found_ingredients.append(ingredient)
    
    return found_ingredients

# 方法2: 使用LLM提取（更准确但需要API调用）
def extract_with_llm(text: str, api_key: str) -> list:
    """使用LLM提取成分"""
    # TODO: 调用阿里云DashScope等LLM
    pass
```

### Q3: 属性和成分的对应关系如何建立？

**解决方案**：利用已有的AVP映射

```python
def map_ingredients_to_attributes(ingredients: list) -> list:
    """根据成分推断属性"""
    attributes = set()
    
    for ingredient in ingredients:
        # 查找该成分对应的属性
        for attr, data in ATTRIBUTE_TO_INGREDIENTS.items():
            ingredient_names = [ing['name'] for ing in data.get('core_ingredients', [])]
            if ingredient in ingredient_names:
                attributes.add(attr)
    
    return list(attributes)
```

---

## ✅ 验收清单

接入商品数据后，需要验证：

- [ ] 商品数量达到300个以上
- [ ] 成分完整率 ≥ 80%
- [ ] 属性完整率 ≥ 80%
- [ ] 能够正常推荐商品
- [ ] 推荐结果与用户需求匹配
- [ ] 系统性能可接受（查询<2秒）

---

## 📚 参考资料

- 课题一成果：商品数据采集系统
- AVP知识库：`avp_31_mappings_knowledge_base.json`
- 核心成分：`core_28_ingredients_knowledge_base.json`
- 专业知识：`skincare_knowledge_base.py`

---

**最后更新**: 2025-02-08
**适用系统**: final_skincare_rag_system.py
