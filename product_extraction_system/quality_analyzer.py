"""
质量评估工具
用于分析处理后的商品数据质量
"""

import json
from pathlib import Path
from typing import List, Dict, Any
import statistics


class QualityAnalyzer:
    def __init__(self, processed_dir: str):
        """初始化分析器
        
        Args:
            processed_dir: 处理后的数据目录
        """
        self.processed_dir = Path(processed_dir)
        self.report_data = None
        self.json_files = []
        
    def load_data(self):
        """加载所有处理后的数据"""
        self.json_files = list(self.processed_dir.glob("*.json"))
        
        # 排除报告文件
        self.json_files = [f for f in self.json_files if not f.name.startswith("_")]
        
        print(f"加载了 {len(self.json_files)} 个商品数据文件")
        
        # 尝试加载处理报告
        report_path = self.processed_dir / "_processing_report.json"
        if report_path.exists():
            with open(report_path, 'r', encoding='utf-8') as f:
                self.report_data = json.load(f)
            print(f"加载了处理报告（{len(self.report_data)}条记录）")
    
    def analyze(self) -> Dict[str, Any]:
        """执行完整分析"""
        if not self.json_files:
            print("没有数据文件！")
            return {}
        
        print("\n" + "=" * 60)
        print("开始质量分析...")
        print("=" * 60 + "\n")
        
        # 收集统计数据
        stats = {
            "total_count": len(self.json_files),
            "ocr_rates": [],
            "ingredient_extractions": [],
            "matched_counts": [],
            "match_rates": [],
            "confidence_scores": [],
            "successful_products": []
        }
        
        for json_file in self.json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                metadata = data.get('quality_metadata', {})
                ingredients = data.get('ingredients', {})
                
                # OCR成功率
                stats['ocr_rates'].append(metadata.get('ocr_success_rate', 0))
                
                # 成分提取成功
                if ingredients.get('extraction_success'):
                    stats['ingredient_extractions'].append(1)
                    stats['confidence_scores'].append(
                        metadata.get('ingredient_extraction_confidence', 0)
                    )
                else:
                    stats['ingredient_extractions'].append(0)
                
                # 匹配数量
                matched_count = ingredients.get('matched_core_count', 0)
                stats['matched_counts'].append(matched_count)
                
                # 匹配率
                stats['match_rates'].append(metadata.get('knowledge_match_score', 0))
                
                # 成功案例
                if ingredients.get('extraction_success') and matched_count > 0:
                    stats['successful_products'].append({
                        "item_id": data.get('item_id'),
                        "title": data.get('title'),
                        "matched_count": matched_count,
                        "ingredients": [ing['name'] for ing in ingredients.get('key_actives', [])]
                    })
                
            except Exception as e:
                print(f"读取文件失败 {json_file.name}: {e}")
                continue
        
        # 计算汇总统计
        analysis_result = self._calculate_summary(stats)
        
        # 打印报告
        self._print_report(analysis_result)
        
        return analysis_result
    
    def _calculate_summary(self, stats: Dict) -> Dict:
        """计算汇总统计"""
        total = stats['total_count']
        
        # OCR统计
        avg_ocr_rate = statistics.mean(stats['ocr_rates']) if stats['ocr_rates'] else 0
        ocr_success_90_plus = sum(1 for r in stats['ocr_rates'] if r >= 0.9)
        
        # 成分提取统计
        ingredient_success_count = sum(stats['ingredient_extractions'])
        ingredient_success_rate = ingredient_success_count / total if total > 0 else 0
        avg_confidence = statistics.mean(stats['confidence_scores']) if stats['confidence_scores'] else 0
        
        # 知识库匹配统计
        avg_matched_count = statistics.mean(stats['matched_counts']) if stats['matched_counts'] else 0
        products_with_match = sum(1 for c in stats['matched_counts'] if c > 0)
        match_coverage = products_with_match / total if total > 0 else 0
        
        avg_match_rate = statistics.mean([r for r in stats['match_rates'] if r > 0]) if stats['match_rates'] else 0
        
        # 匹配数量分布
        match_distribution = {
            "0个": sum(1 for c in stats['matched_counts'] if c == 0),
            "1-2个": sum(1 for c in stats['matched_counts'] if 1 <= c <= 2),
            "3-5个": sum(1 for c in stats['matched_counts'] if 3 <= c <= 5),
            "6个以上": sum(1 for c in stats['matched_counts'] if c >= 6)
        }
        
        return {
            "总商品数": total,
            "OCR统计": {
                "平均成功率": avg_ocr_rate,
                "成功率≥90%的商品数": ocr_success_90_plus,
                "覆盖率": ocr_success_90_plus / total if total > 0 else 0
            },
            "成分提取统计": {
                "成功数": ingredient_success_count,
                "成功率": ingredient_success_rate,
                "平均置信度": avg_confidence
            },
            "知识库匹配统计": {
                "有匹配的商品数": products_with_match,
                "匹配覆盖率": match_coverage,
                "平均匹配数量": avg_matched_count,
                "平均匹配率": avg_match_rate,
                "匹配分布": match_distribution
            },
            "成功案例": stats['successful_products'][:10]  # 只显示前10个
        }
    
    def _print_report(self, result: Dict):
        """打印分析报告"""
        print("\n" + "=" * 60)
        print("📊 质量分析报告")
        print("=" * 60 + "\n")
        
        print(f"总商品数: {result['总商品数']}\n")
        
        # OCR统计
        ocr = result['OCR统计']
        print("【OCR识别质量】")
        print(f"  平均成功率: {ocr['平均成功率']:.1%}")
        print(f"  成功率≥90%: {ocr['成功率≥90%的商品数']}/{result['总商品数']} ({ocr['覆盖率']:.1%})")
        
        # 成分提取
        ing = result['成分提取统计']
        print(f"\n【成分提取质量】")
        print(f"  提取成功: {ing['成功数']}/{result['总商品数']} ({ing['成功率']:.1%})")
        print(f"  平均置信度: {ing['平均置信度']:.2f}")
        
        # 知识库匹配
        match = result['知识库匹配统计']
        print(f"\n【知识库匹配质量】")
        print(f"  有匹配的商品: {match['有匹配的商品数']}/{result['总商品数']} ({match['匹配覆盖率']:.1%})")
        print(f"  平均匹配数: {match['平均匹配数量']:.2f}个核心成分")
        print(f"  平均匹配率: {match['平均匹配率']:.1%}")
        
        print(f"\n  匹配分布:")
        for key, value in match['匹配分布'].items():
            print(f"    {key}: {value}个商品")
        
        # 成功案例
        if result['成功案例']:
            print(f"\n【成功案例（前10个）】")
            for idx, case in enumerate(result['成功案例'][:10], 1):
                print(f"\n  {idx}. {case['title']}")
                print(f"     ID: {case['item_id']}")
                print(f"     匹配到{case['matched_count']}个核心成分: {', '.join(case['ingredients'][:5])}")
        
        print("\n" + "=" * 60 + "\n")
        
        # 评估是否达标
        self._evaluate_criteria(result)
    
    def _evaluate_criteria(self, result: Dict):
        """评估是否达到课题指标"""
        print("【课题指标评估】\n")
        
        criteria = [
            {
                "name": "信息获取覆盖度",
                "target": 0.90,
                "actual": result['OCR统计']['覆盖率'],
                "unit": "%"
            },
            {
                "name": "成分提取准确性",
                "target": 0.90,
                "actual": result['成分提取统计']['平均置信度'],
                "unit": ""
            },
            {
                "name": "知识库匹配覆盖",
                "target": 0.60,
                "actual": result['知识库匹配统计']['匹配覆盖率'],
                "unit": "%"
            }
        ]
        
        for criterion in criteria:
            status = "✅ 达标" if criterion['actual'] >= criterion['target'] else "⚠️  未达标"
            if criterion['unit'] == "%":
                print(f"{criterion['name']}: {criterion['actual']:.1%} / {criterion['target']:.0%} {status}")
            else:
                print(f"{criterion['name']}: {criterion['actual']:.2f} / {criterion['target']:.2f} {status}")
        
        print()
    
    def save_report(self, output_path: str):
        """保存分析报告为JSON"""
        analysis_result = self.analyze()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(analysis_result, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 详细报告已保存: {output_path}")


def analyze_directory(processed_dir: str, save_report: bool = True):
    """分析指定目录的处理结果
    
    Args:
        processed_dir: 处理后数据的目录
        save_report: 是否保存报告
    """
    analyzer = QualityAnalyzer(processed_dir)
    analyzer.load_data()
    result = analyzer.analyze()
    
    if save_report:
        report_path = Path(processed_dir) / "_quality_analysis_report.json"
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 详细报告已保存: {report_path}")
    
    return result


if __name__ == "__main__":
    # 分析处理后的数据
    analyze_directory("processed_data_50", save_report=True)
