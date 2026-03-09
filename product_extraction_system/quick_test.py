"""
快速开始指南
=============

这个脚本帮助你快速测试单个商品，验证整个流程是否正常工作。
"""

import json
from enhanced_product_extractor import EnhancedProductExtractor


def quick_test():
    """快速测试单个商品"""
    
    print("=" * 60)
    print("🚀 快速测试 - 处理单个商品")
    print("=" * 60 + "\n")
    
    # 配置
    DASHSCOPE_API_KEY = "sk-d7859f1210fe4683af6fde7d40960a1f"
    CORE_KNOWLEDGE_PATH = "core_28_ingredients_knowledge_base.json"
    
    # 测试文件
    TEST_INPUT = "17289238843.json"
    TEST_OUTPUT = "test_output.json"
    
    print(f"输入文件: {TEST_INPUT}")
    print(f"输出文件: {TEST_OUTPUT}")
    print(f"知识库: {CORE_KNOWLEDGE_PATH}\n")
    
    # 初始化
    print("正在初始化...")
    extractor = EnhancedProductExtractor(
        dashscope_api_key=DASHSCOPE_API_KEY,
        core_knowledge_path=CORE_KNOWLEDGE_PATH
    )
    
    # 加载测试数据
    print(f"\n正在加载测试数据...")
    with open(TEST_INPUT, 'r', encoding='utf-8') as f:
        test_data = json.load(f)
    
    # 处理
    print("\n开始处理...\n")
    result = extractor.process_product(test_data)
    
    # 保存结果
    with open(TEST_OUTPUT, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    # 打印关键结果
    print("\n" + "=" * 60)
    print("📋 处理结果摘要")
    print("=" * 60 + "\n")
    
    metadata = result.get('quality_metadata', {})
    ingredients = result.get('ingredients', {})
    
    print(f"商品ID: {result.get('item_id')}")
    print(f"标题: {result.get('title')}\n")
    
    print("【质量指标】")
    print(f"  OCR成功率: {metadata.get('ocr_success_rate', 0):.1%}")
    print(f"  成分提取: {'✓ 成功' if ingredients.get('extraction_success') else '✗ 失败'}")
    print(f"  提取置信度: {metadata.get('ingredient_extraction_confidence', 0):.2f}")
    print(f"  匹配核心成分: {ingredients.get('matched_core_count', 0)}个")
    print(f"  知识匹配分数: {metadata.get('knowledge_match_score', 0):.1%}\n")
    
    if ingredients.get('extraction_success'):
        print("【成分信息】")
        full_list = ingredients.get('full_ingredient_list', [])
        print(f"  总成分数: {len(full_list)}")
        print(f"  前5个成分: {', '.join(full_list[:5])}\n")
        
        key_actives = ingredients.get('key_actives', [])
        if key_actives:
            print("【匹配到的核心成分】")
            for active in key_actives:
                name = active.get('name')
                pos = active.get('position')
                conc = active.get('concentration', '未标注')
                knowledge = active.get('matched_knowledge', {})
                functions = knowledge.get('functions', [])
                
                print(f"  • {name} (位置{pos}, 浓度:{conc})")
                print(f"    功效: {', '.join(functions[:3])}")
    
    selling_points = result.get('selling_points', {})
    if selling_points:
        print("\n【商品卖点】")
        for dimension, points in selling_points.items():
            print(f"  【{dimension}】")
            for point in points[:3]:
                print(f"    - {point}")
    
    print(f"\n✅ 完整结果已保存到: {TEST_OUTPUT}")
    print("\n" + "=" * 60 + "\n")


if __name__ == "__main__":
    quick_test()
