"""
增强版提取器 - 带API限流保护
解决Throttling.RateQuota问题
"""

import time
from enhanced_product_extractor import EnhancedProductExtractor, batch_process
from pathlib import Path


def batch_with_rate_limit_protection(
    input_dir: str = "raw_data",
    output_dir: str = "processed_data_50",
    total_files: int = 50,
    batch_size: int = 5,      # 每批处理5个
    batch_interval: int = 90  # 每批间隔90秒
):
    """
    分批处理，自动避免API限流
    
    Args:
        input_dir: 输入目录
        output_dir: 输出目录
        total_files: 总共处理数量
        batch_size: 每批数量
        batch_interval: 批次间隔（秒）
    
    时间估算：
        50个商品，每批5个 = 10批
        每批间隔90秒 = 15分钟
        每批处理时间约3分钟
        总计：约30-40分钟
    """
    
    print("\n" + "=" * 80)
    print("🚀 分批处理模式（避免API限流）")
    print("=" * 80)
    print(f"总数量: {total_files}")
    print(f"每批: {batch_size}个")
    print(f"批次间隔: {batch_interval}秒")
    
    num_batches = (total_files + batch_size - 1) // batch_size
    print(f"总批次: {num_batches}")
    print(f"预计时间: {num_batches * (batch_interval + 180) // 60}分钟")
    print("=" * 80)
    
    confirm = input("\n确认开始？(y/n): ")
    if confirm.lower() != 'y':
        print("已取消")
        return
    
    # 初始化提取器（只初始化一次）
    DASHSCOPE_API_KEY = "sk-d7859f1210fe4683af6fde7d40960a1f"
    CORE_KNOWLEDGE_PATH = "core_28_ingredients_knowledge_base.json"
    
    extractor = EnhancedProductExtractor(
        dashscope_api_key=DASHSCOPE_API_KEY,
        core_knowledge_path=CORE_KNOWLEDGE_PATH
    )
    
    # 获取所有文件
    input_path = Path(input_dir)
    all_files = [f for f in input_path.glob("*.json") if not f.name.startswith("_")]
    all_files = all_files[:total_files]
    
    # 检查已处理的文件
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    processed_files = {f.name for f in output_path.glob("*.json") if not f.name.startswith("_")}
    
    # 过滤出未处理的
    files_to_process = [f for f in all_files if f.name not in processed_files]
    
    print(f"\n已处理: {len(processed_files)}个")
    print(f"待处理: {len(files_to_process)}个\n")
    
    if not files_to_process:
        print("✅ 所有文件已处理完成！")
        return
    
    # 分批处理
    for batch_num in range(num_batches):
        start_idx = batch_num * batch_size
        end_idx = min(start_idx + batch_size, len(files_to_process))
        
        if start_idx >= len(files_to_process):
            break
        
        batch_files = files_to_process[start_idx:end_idx]
        
        print("\n" + "━" * 80)
        print(f"📦 批次 {batch_num + 1}/{num_batches}")
        print(f"处理: {start_idx + 1}-{end_idx} / {len(files_to_process)}")
        print("━" * 80)
        
        # 处理本批
        for idx, json_file in enumerate(batch_files, start_idx + 1):
            print(f"\n[{idx}/{len(files_to_process)}] {json_file.name}")
            
            try:
                import json
                
                # 读取数据
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # 处理商品（包含重试逻辑）
                result = process_with_retry(extractor, data, max_retries=3)
                
                # 保存结果
                output_file = output_path / json_file.name
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                
                print(f"  ✓ 处理成功")
                
                # 每个商品间隔15秒
                if idx < len(files_to_process):
                    time.sleep(15)
                
            except Exception as e:
                print(f"  ✗ 处理失败: {e}")
                continue
        
        # 批次间隔
        if batch_num < num_batches - 1:
            print(f"\n⏳ 批次完成，等待{batch_interval}秒避免限流...")
            print(f"   已完成: {end_idx}/{len(files_to_process)} ({end_idx/len(files_to_process)*100:.1f}%)")
            time.sleep(batch_interval)
    
    print("\n" + "=" * 80)
    print("✅ 全部处理完成！")
    print("=" * 80)
    
    # 生成报告
    generate_report(output_dir)


def process_with_retry(extractor, data, max_retries=3):
    """带重试的商品处理"""
    for attempt in range(max_retries):
        try:
            result = extractor.process_product(data)
            return result
        
        except Exception as e:
            error_msg = str(e)
            
            # 如果是限流错误
            if 'Throttling' in error_msg or 'RateQuota' in error_msg:
                wait_time = 60 * (attempt + 1)
                print(f"  ⚠ 遇到限流，等待{wait_time}秒后重试...")
                time.sleep(wait_time)
            
            # 如果是最后一次尝试
            elif attempt == max_retries - 1:
                print(f"  ✗ 重试{max_retries}次后仍失败: {e}")
                # 返回空结果
                return extractor._create_empty_result(data)
            
            # 其他错误，短暂等待后重试
            else:
                print(f"  ⚠ 错误，30秒后重试: {e}")
                time.sleep(30)


def generate_report(output_dir):
    """生成处理报告"""
    from quality_analyzer import analyze_directory
    
    print("\n📊 生成质量报告...")
    try:
        analyze_directory(output_dir, save_report=True)
    except Exception as e:
        print(f"报告生成失败: {e}")


if __name__ == "__main__":
    import sys
    
    # 可以通过命令行参数指定数量
    total = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    
    batch_with_rate_limit_protection(
        input_dir="raw_data",
        output_dir=f"processed_data_{total}",
        total_files=total,
        batch_size=5,
        batch_interval=90
    )
