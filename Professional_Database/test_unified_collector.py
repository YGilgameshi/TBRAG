#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一知识采集器 - 快速测试
"""

from unified_knowledge_collector import UnifiedKnowledgeCollector, KnowledgeConfig
import json

def test_all_sources():
    """测试所有数据源"""
    print("\n" + "="*70)
    print("统一知识采集器 - 测试所有数据源")
    print("="*70)
    
    # 初始化
    collector = UnifiedKnowledgeCollector()
    
    # 测试单个成分
    print("\n测试成分: 透明质酸 (Hyaluronic acid)\n")
    
    knowledge = collector.collect_ingredient_full(
        ingredient_name_en="Hyaluronic acid",
        ingredient_name_zh="透明质酸",
        include_pubmed=True,
        include_wikipedia=True,
        include_local_rdf=True
    )
    
    # 显示结果
    print("\n" + "="*70)
    print("采集结果:")
    print("="*70)
    
    if 'sources' in knowledge:
        sources = knowledge['sources']
        
        # 本地RDF
        if 'local_rdf' in sources:
            print("\n✓ 本地RDF:")
            rdf = sources['local_rdf']
            print(f"  CAS号: {rdf.get('cas_number', 'N/A')}")
            print(f"  分子式: {rdf.get('molecular_formula', 'N/A')}")
            print(f"  SMILES: {rdf.get('smiles', 'N/A')[:50]}...")
        
        # Wikipedia
        if 'wikipedia' in sources:
            print("\n✓ Wikipedia:")
            wiki = sources['wikipedia']
            print(f"  标题: {wiki.get('title', 'N/A')}")
            print(f"  链接: {wiki.get('url', 'N/A')}")
            print(f"  摘要: {wiki.get('extract', '')[:100]}...")
        else:
            print("\n✗ Wikipedia: 未找到数据")
        
        # PubMed
        if 'pubmed' in sources:
            print(f"\n✓ PubMed: 找到 {len(sources['pubmed'])} 篇文献")
            for i, article in enumerate(sources['pubmed'][:2], 1):
                print(f"  {i}. {article['title'][:60]}...")
                print(f"     {article['url']}")
        else:
            print("\n✗ PubMed: 未找到文献")
    
    # 保存结果
    output_file = "test_unified_collector_result.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(knowledge, f, ensure_ascii=False, indent=2)
    
    print(f"\n完整结果已保存到: {output_file}")
    print()


def test_batch_enhance():
    """测试批量增强"""
    print("\n" + "="*70)
    print("批量增强知识库测试")
    print("="*70)
    
    collector = UnifiedKnowledgeCollector()
    
    print("\n开始批量增强...")
    print("提示: 这会为28个成分添加数据，预计需要5-10分钟")
    print("      可以按Ctrl+C中断，进度会自动保存\n")
    
    try:
        collector.enrich_knowledge_base(
            knowledge_base_file="core_28_ingredients_knowledge_base.json",
            output_file="enhanced_knowledge_base.json",
            include_pubmed=True,      # 添加最新研究
            include_wikipedia=False,  # 跳过Wikipedia加快速度
            include_local_rdf=True    # 添加化学属性
        )
    except KeyboardInterrupt:
        print("\n\n用户中断，进度已保存到 enhanced_knowledge_base.json")
    except FileNotFoundError:
        print("\n✗ 错误: 找不到 core_28_ingredients_knowledge_base.json")
        print("   请确保文件在当前目录")


def main():
    """主菜单"""
    print("\n" + "="*70)
    print("统一知识采集器 - 测试菜单")
    print("="*70)
    print("\n请选择:")
    print("  1. 测试所有数据源（采集单个成分）")
    print("  2. 批量增强知识库（28个成分）")
    print("  0. 退出")
    
    choice = input("\n请输入选项 (0-2): ").strip()
    
    if choice == "1":
        test_all_sources()
    elif choice == "2":
        test_batch_enhance()
    elif choice == "0":
        print("退出")
    else:
        print("无效选项")


if __name__ == "__main__":
    main()
