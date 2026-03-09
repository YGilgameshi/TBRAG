"""
主程序入口
=========
提供友好的命令行界面来运行不同的任务
"""

import sys
from pathlib import Path
import config
from enhanced_product_extractor import EnhancedProductExtractor, batch_process, process_single_file
from quality_analyzer import analyze_directory


def print_menu():
    """打印菜单"""
    print("\n" + "=" * 60)
    print("🛍️  商品数据增强提取系统")
    print("=" * 60)
    print("\n请选择操作：")
    print("\n【测试阶段】")
    print("  1. 快速测试（处理单个商品）")
    print("  2. 批量处理50条（第一轮测试）")
    print("  3. 分析50条处理结果")
    print("\n【正式阶段】")
    print("  4. 批量处理500条")
    print("  5. 分析500条处理结果")
    print("\n【工具】")
    print("  6. 查看配置")
    print("  7. 检查环境")
    print("  0. 退出")
    print("\n" + "=" * 60)


def quick_test():
    """快速测试单个商品"""
    print("\n🚀 执行快速测试...\n")
    
    test_input = "17289238843.json"
    test_output = "test_output.json"
    
    if not Path(test_input).exists():
        print(f"❌ 测试文件不存在: {test_input}")
        print("请确保当前目录有 17289238843.json 文件")
        return
    
    extractor = EnhancedProductExtractor(
        dashscope_api_key=config.DASHSCOPE_API_KEY,
        core_knowledge_path=config.CORE_KNOWLEDGE_PATH
    )
    
    process_single_file(test_input, test_output, extractor)
    
    print(f"\n✅ 测试完成！请查看 {test_output}")


def batch_50():
    """批量处理50条"""
    print("\n📦 批量处理50条商品...\n")
    
    if not Path(config.RAW_DATA_DIR).exists():
        print(f"❌ 原始数据目录不存在: {config.RAW_DATA_DIR}")
        print("请创建该目录并放入商品JSON文件")
        return
    
    json_files = list(Path(config.RAW_DATA_DIR).glob("*.json"))
    if len(json_files) == 0:
        print(f"❌ {config.RAW_DATA_DIR} 目录中没有JSON文件")
        return
    
    print(f"找到 {len(json_files)} 个商品文件")
    confirm = input(f"\n确认处理前50个商品？(y/n): ")
    
    if confirm.lower() != 'y':
        print("已取消")
        return
    
    extractor = EnhancedProductExtractor(
        dashscope_api_key=config.DASHSCOPE_API_KEY,
        core_knowledge_path=config.CORE_KNOWLEDGE_PATH
    )
    
    batch_process(
        input_dir=config.RAW_DATA_DIR,
        output_dir=config.PROCESSED_DATA_DIR_50,
        extractor=extractor,
        max_files=config.MAX_FILES_TEST
    )
    
    print("\n✅ 批量处理完成！")
    print(f"结果保存在: {config.PROCESSED_DATA_DIR_50}")


def analyze_50():
    """分析50条结果"""
    print("\n📊 分析50条处理结果...\n")
    
    if not Path(config.PROCESSED_DATA_DIR_50).exists():
        print(f"❌ 处理结果目录不存在: {config.PROCESSED_DATA_DIR_50}")
        print("请先运行选项2（批量处理50条）")
        return
    
    analyze_directory(config.PROCESSED_DATA_DIR_50, save_report=True)
    
    print("\n✅ 分析完成！")
    print(f"报告保存在: {config.PROCESSED_DATA_DIR_50}/_quality_analysis_report.json")


def batch_500():
    """批量处理500条"""
    print("\n📦 批量处理500条商品...\n")
    
    if not Path(config.RAW_DATA_DIR).exists():
        print(f"❌ 原始数据目录不存在: {config.RAW_DATA_DIR}")
        return
    
    json_files = list(Path(config.RAW_DATA_DIR).glob("*.json"))
    print(f"找到 {len(json_files)} 个商品文件")
    
    if len(json_files) < 500:
        print(f"⚠️  文件数量不足500个")
    
    confirm = input(f"\n确认处理前500个商品？这将花费8-10小时 (y/n): ")
    
    if confirm.lower() != 'y':
        print("已取消")
        return
    
    extractor = EnhancedProductExtractor(
        dashscope_api_key=config.DASHSCOPE_API_KEY,
        core_knowledge_path=config.CORE_KNOWLEDGE_PATH
    )
    
    batch_process(
        input_dir=config.RAW_DATA_DIR,
        output_dir=config.PROCESSED_DATA_DIR_500,
        extractor=extractor,
        max_files=config.MAX_FILES_PRODUCTION
    )
    
    print("\n✅ 批量处理完成！")
    print(f"结果保存在: {config.PROCESSED_DATA_DIR_500}")


def analyze_500():
    """分析500条结果"""
    print("\n📊 分析500条处理结果...\n")
    
    if not Path(config.PROCESSED_DATA_DIR_500).exists():
        print(f"❌ 处理结果目录不存在: {config.PROCESSED_DATA_DIR_500}")
        print("请先运行选项4（批量处理500条）")
        return
    
    analyze_directory(config.PROCESSED_DATA_DIR_500, save_report=True)
    
    print("\n✅ 分析完成！")
    print(f"报告保存在: {config.PROCESSED_DATA_DIR_500}/_quality_analysis_report.json")


def show_config():
    """显示配置"""
    print("\n⚙️  当前配置\n")
    print(f"API密钥: {config.DASHSCOPE_API_KEY[:20]}...")
    print(f"LLM模型: {config.LLM_MODEL}")
    print(f"核心知识库: {config.CORE_KNOWLEDGE_PATH}")
    print(f"原始数据目录: {config.RAW_DATA_DIR}")
    print(f"测试输出目录: {config.PROCESSED_DATA_DIR_50}")
    print(f"正式输出目录: {config.PROCESSED_DATA_DIR_500}")
    print(f"\n质量指标要求:")
    print(f"  OCR覆盖度: ≥{config.TARGET_OCR_COVERAGE:.0%}")
    print(f"  提取准确性: ≥{config.TARGET_EXTRACTION_ACCURACY:.0%}")
    print(f"  知识匹配覆盖: ≥{config.TARGET_KNOWLEDGE_MATCH_COVERAGE:.0%}")


def check_environment():
    """检查环境"""
    print("\n🔍 检查环境...\n")
    
    issues = []
    
    # 检查核心知识库
    if Path(config.CORE_KNOWLEDGE_PATH).exists():
        print("✅ 核心知识库文件存在")
    else:
        print("❌ 核心知识库文件不存在")
        issues.append(f"缺失文件: {config.CORE_KNOWLEDGE_PATH}")
    
    # 检查原始数据目录
    if Path(config.RAW_DATA_DIR).exists():
        json_count = len(list(Path(config.RAW_DATA_DIR).glob("*.json")))
        print(f"✅ 原始数据目录存在 ({json_count}个JSON文件)")
        if json_count == 0:
            issues.append(f"{config.RAW_DATA_DIR} 目录为空")
    else:
        print(f"⚠️  原始数据目录不存在: {config.RAW_DATA_DIR}")
        issues.append(f"缺失目录: {config.RAW_DATA_DIR}")
    
    # 检查依赖包
    try:
        import paddleocr
        print("✅ PaddleOCR已安装")
    except ImportError:
        print("❌ PaddleOCR未安装")
        issues.append("需要安装: pip install paddleocr")
    
    try:
        import dashscope
        print("✅ DashScope已安装")
    except ImportError:
        print("❌ DashScope未安装")
        issues.append("需要安装: pip install dashscope")
    
    try:
        import requests
        print("✅ Requests已安装")
    except ImportError:
        print("❌ Requests未安装")
        issues.append("需要安装: pip install requests")
    
    if issues:
        print("\n⚠️  发现以下问题:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print("\n✅ 环境检查通过！")


def main():
    """主函数"""
    while True:
        print_menu()
        choice = input("\n请输入选项（0-7）: ").strip()
        
        if choice == '0':
            print("\n👋 再见！")
            sys.exit(0)
        elif choice == '1':
            quick_test()
        elif choice == '2':
            batch_50()
        elif choice == '3':
            analyze_50()
        elif choice == '4':
            batch_500()
        elif choice == '5':
            analyze_500()
        elif choice == '6':
            show_config()
        elif choice == '7':
            check_environment()
        else:
            print("\n❌ 无效选项，请重新选择")
        
        input("\n按回车键继续...")


if __name__ == "__main__":
    main()
