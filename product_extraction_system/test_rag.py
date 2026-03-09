"""
测试RAG系统完整流程
"""
import json
from pathlib import Path


def test_basic_flow():
    """测试基础流程"""
    print("\n" + "="*80)
    print("🚀 开始测试RAG系统")
    print("="*80)
    
    # 步骤1: 检查必要文件
    print("\n[检查] 验证必要文件...")
    
    required_files = {
        "products_for_rag.json": "转换后的商品数据",
        "core_28_ingredients_knowledge_base.json": "核心知识库",
        "final_skincare_rag_system.py": "RAG系统代码"
    }
    
    missing_files = []
    for file, desc in required_files.items():
        if Path(file).exists():
            print(f"  ✓ {file} ({desc})")
        else:
            print(f"  ✗ {file} ({desc}) - 缺失！")
            missing_files.append(file)
    
    if missing_files:
        print(f"\n❌ 缺少必要文件，无法继续测试")
        print(f"缺失文件: {', '.join(missing_files)}")
        return
    
    # 步骤2: 导入RAG系统
    print("\n[1/4] 导入RAG系统...")
    try:
        from final_skincare_rag_system import SkincareRAGSystem
        print("  ✓ 导入成功")
    except Exception as e:
        print(f"  ✗ 导入失败: {e}")
        print("\n可能的原因:")
        print("  1. final_skincare_rag_system.py 不在当前目录")
        print("  2. 缺少依赖文件（如 skincare_knowledge_base.py）")
        print("  3. 代码有语法错误")
        return
    
    # 步骤3: 初始化并构建知识库
    print("\n[2/4] 初始化RAG系统...")
    try:
        rag = SkincareRAGSystem()
        print("  ✓ 系统初始化成功")
    except Exception as e:
        print(f"  ✗ 初始化失败: {e}")
        return
    
    print("\n[3/4] 构建知识库...")
    try:
        rag.build_knowledge_base(
            core_ingredients_file="core_28_ingredients_knowledge_base.json",
            avp_mappings_file=None,  # 如果你有AVP映射文件，改成文件名
            product_json_dir=None,
            save_path="skincare_kb.pkl"
        )
        print("  ✓ 知识库构建成功")
    except Exception as e:
        print(f"  ✗ 知识库构建失败: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 步骤4: 加载商品数据
    print("\n[4/4] 加载商品数据...")
    
    try:
        # 方式1: 尝试使用专门的方法
        if hasattr(rag.kb, 'load_products_from_json'):
            success = rag.kb.load_products_from_json("products_for_rag.json")
        else:
            # 方式2: 直接加载
            print("  使用直接加载方式...")
            with open('products_for_rag.json', 'r', encoding='utf-8') as f:
                products = json.load(f)
            rag.kb.add_product_database(products)
            success = True
            print(f"  ✓ 成功加载 {len(products)} 个商品")
        
        if not success:
            print("  ✗ 商品加载失败！")
            return
        
    except Exception as e:
        print(f"  ✗ 加载商品出错: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # 检查商品数据质量
    print("\n[数据检查] 商品数据质量...")
    total = len(rag.kb.product_database)
    has_attrs = sum(1 for p in rag.kb.product_database if p.get('attributes'))
    has_ingredients = sum(1 for p in rag.kb.product_database if p.get('ingredients'))
    
    print(f"  总商品数: {total}")
    print(f"  有属性的商品: {has_attrs} ({has_attrs/total*100:.1f}%)")
    print(f"  有成分的商品: {has_ingredients} ({has_ingredients/total*100:.1f}%)")
    
    if has_attrs == 0:
        print("\n  ⚠️  警告: 所有商品都没有属性！")
        print("  这会导致无法推荐商品")
        print("  建议检查 product_adapter.py 的属性提取逻辑")
    
    # 查看属性分布
    if has_attrs > 0:
        from collections import Counter
        all_attrs = []
        for p in rag.kb.product_database:
            all_attrs.extend(p.get('attributes', []))
        
        attr_count = Counter(all_attrs)
        print(f"\n  属性分布（Top 5）:")
        for attr, count in attr_count.most_common(5):
            print(f"    {attr}: {count}个商品")
    
    # 步骤5: 测试推荐
    print("\n" + "="*80)
    print("🧪 开始测试推荐功能")
    print("="*80)
    
    test_cases = [
        "油性皮肤，想要控油祛痘",
        "干性敏感肌，需要保湿修护",
        "想要美白淡斑的产品"
    ]
    
    success_count = 0
    
    for i, user_need in enumerate(test_cases, 1):
        print(f"\n{'─'*80}")
        print(f"测试场景 {i}: {user_need}")
        print(f"{'─'*80}")
        
        try:
            result = rag.query_with_products(user_need, k_product=5)
            
            print(f"✓ 查询成功")
            print(f"  识别属性: {', '.join(result['analysis']['attributes']) if result['analysis']['attributes'] else '未识别到'}")
            print(f"  推荐商品数: {len(result['recommended_products'])}")
            
            if result['recommended_products']:
                success_count += 1
                print(f"\n  TOP 3 推荐:")
                for j, item in enumerate(result['recommended_products'][:3], 1):
                    product = item['product']
                    print(f"\n  {j}. {product['title'][:50]}...")
                    print(f"     匹配度: {item['score']:.1%}")
                    print(f"     匹配属性: {', '.join(item['matched_attributes'])}")
                    if product.get('key_actives'):
                        ingredients = [a['name'] for a in product['key_actives'][:3]]
                        print(f"     核心成分: {', '.join(ingredients)}")
            else:
                print(f"\n  ⚠️  没有找到匹配的商品")
                print(f"  可能原因:")
                print(f"    - 识别的属性({result['analysis']['attributes']})在商品中不存在")
                print(f"    - 商品数据的属性字段为空")
        
        except Exception as e:
            print(f"✗ 查询出错: {e}")
            import traceback
            traceback.print_exc()
    
    # 总结
    print("\n" + "="*80)
    print("📊 测试总结")
    print("="*80)
    print(f"总测试场景: {len(test_cases)}")
    print(f"成功推荐: {success_count}/{len(test_cases)}")
    
    if success_count == len(test_cases):
        print("\n🎉 恭喜！所有测试场景都成功了！")
        print("✅ RAG系统基本流程已跑通")
    elif success_count > 0:
        print(f"\n⚠️  部分测试成功（{success_count}/{len(test_cases)}）")
        print("建议检查失败的场景，优化属性提取")
    else:
        print("\n❌ 所有测试都失败了")
        print("\n可能的问题:")
        print("  1. 商品的 attributes 字段为空")
        print("  2. 需求分析识别的属性与商品属性不匹配")
        print("  3. 属性标准化不一致")
        
        print("\n建议:")
        print("  1. 检查 products_for_rag.json 中的商品是否有 attributes")
        print("  2. 查看需求分析提取的属性是否合理")
        print("  3. 检查属性映射表是否完整")


def quick_test():
    """快速测试（不依赖RAG系统）"""
    print("\n" + "="*80)
    print("🔍 快速数据验证")
    print("="*80)
    
    # 检查商品数据
    try:
        with open('products_for_rag.json', 'r', encoding='utf-8') as f:
            products = json.load(f)
        
        print(f"\n✓ 成功加载 {len(products)} 个商品")
        
        # 统计
        has_attrs = sum(1 for p in products if p.get('attributes'))
        has_ingredients = sum(1 for p in products if p.get('ingredients'))
        has_key_actives = sum(1 for p in products if p.get('key_actives'))
        
        print(f"\n数据质量:")
        print(f"  有属性: {has_attrs}/{len(products)} ({has_attrs/len(products)*100:.1f}%)")
        print(f"  有成分: {has_ingredients}/{len(products)} ({has_ingredients/len(products)*100:.1f}%)")
        print(f"  有核心成分: {has_key_actives}/{len(products)} ({has_key_actives/len(products)*100:.1f}%)")
        
        # 查看样例
        print(f"\n前3个商品样例:")
        for i, p in enumerate(products[:3], 1):
            print(f"\n{i}. {p['title'][:50]}...")
            print(f"   品牌: {p.get('brand', 'N/A')}")
            print(f"   属性: {p.get('attributes', [])}")
            print(f"   成分数: {len(p.get('ingredients', []))}")
            print(f"   核心成分数: {len(p.get('key_actives', []))}")
        
        # 属性分布
        from collections import Counter
        all_attrs = []
        for p in products:
            all_attrs.extend(p.get('attributes', []))
        
        if all_attrs:
            attr_count = Counter(all_attrs)
            print(f"\n属性分布:")
            for attr, count in attr_count.most_common(10):
                print(f"  {attr}: {count}个商品 ({count/len(products)*100:.1f}%)")
        else:
            print(f"\n⚠️  警告: 没有任何商品有属性！")
    
    except FileNotFoundError:
        print(f"\n❌ 找不到 products_for_rag.json")
        print(f"请先运行 python product_adapter.py 转换数据")
    except Exception as e:
        print(f"\n❌ 加载失败: {e}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "quick":
        # 快速测试模式：只验证数据，不需要RAG系统
        quick_test()
    else:
        # 完整测试模式
        test_basic_flow()
    
    print("\n" + "="*80)
    print("提示:")
    print("  - 运行 'python test_rag.py' 进行完整测试")
    print("  - 运行 'python test_rag.py quick' 快速验证数据")
    print("="*80 + "\n")
