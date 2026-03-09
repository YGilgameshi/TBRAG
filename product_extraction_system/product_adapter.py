"""
商品数据适配器
将enhanced_product_extractor输出的数据转换为RAG系统所需格式
"""

import json
from pathlib import Path
from typing import List, Dict, Optional, Set
from tqdm import tqdm


class ProductAdapter:
    """商品数据适配器"""

    # 属性标准化映射表
    ATTRIBUTE_MAPPING = {
        # 保湿类
        "保湿": "深层保湿",
        "补水": "深层保湿",
        "锁水": "锁水能力",
        "滋润": "深层保湿",

        # 修护类
        "修护": "修护屏障",
        "修复": "修护屏障",
        "屏障修护": "修护屏障",

        # 舒缓类
        "舒缓": "舒缓抗敏",
        "抗敏": "舒缓抗敏",
        "敏感": "舒缓抗敏",
        "镇静": "舒缓抗敏",

        # 美白类
        "美白": "美白提亮",
        "提亮": "美白提亮",
        "亮肤": "美白提亮",
        "淡斑": "淡化色斑",
        "祛斑": "淡化色斑",

        # 抗衰老类
        "抗衰老": "抗衰老",
        "抗老": "抗衰老",
        "紧致": "紧致肌肤",
        "抗皱": "抗衰老",
        "淡化细纹": "抗衰老",

        # 控油祛痘类
        "控油": "控油平衡",
        "祛痘": "祛痘消炎",
        "抗痘": "祛痘消炎",
        "消炎": "祛痘消炎",
        "去痘印": "淡化色斑",

        # 其他
        "去角质": "去角质",
        "防晒": "防晒保护",
        "抗氧化": "抗氧化"
    }

    # 标准属性列表
    STANDARD_ATTRIBUTES = {
        "深层保湿", "锁水能力", "修护屏障", "舒缓抗敏",
        "美白提亮", "淡化色斑", "抗衰老", "紧致肌肤",
        "控油平衡", "祛痘消炎", "去角质", "防晒保护",
        "抗氧化"
    }

    def __init__(self):
        """初始化适配器"""
        self.conversion_stats = {
            "total": 0,
            "success": 0,
            "failed": 0,
            "low_quality": 0
        }

    def extract_attributes(self, extracted_product: Dict) -> List[str]:
        """综合提取属性（从卖点、参数、成分）"""
        all_attributes = set()

        # 来源1: 卖点
        selling_points = extracted_product.get("selling_points", {})
        for points in selling_points.values():
            if isinstance(points, list):
                for point in points:
                    for keyword, std_attr in self.ATTRIBUTE_MAPPING.items():
                        if keyword in point:
                            all_attributes.add(std_attr)

        # 来源2: item_dict
        item_dict = extracted_product.get("item_dict", {})
        for key, value in item_dict.items():
            if value in ["核心功效", "功效", "产品功效"]:
                words = key.split()
                for word in words:
                    if word in self.ATTRIBUTE_MAPPING:
                        all_attributes.add(self.ATTRIBUTE_MAPPING[word])

        # 来源3: 成分功效
        key_actives = extracted_product.get("ingredients", {}).get("key_actives", [])
        for active in key_actives:
            functions = active.get("matched_knowledge", {}).get("functions", [])
            for func in functions:
                if func in self.ATTRIBUTE_MAPPING:
                    all_attributes.add(self.ATTRIBUTE_MAPPING[func])
                elif func in self.STANDARD_ATTRIBUTES:
                    all_attributes.add(func)

        return list(all_attributes & self.STANDARD_ATTRIBUTES)

    def calculate_quality_score(self, extracted_product: Dict) -> float:
        """计算质量分数"""
        metadata = extracted_product.get("quality_metadata", {})
        return (metadata.get("ocr_success_rate", 0) * 0.3 +
                metadata.get("ingredient_extraction_confidence", 0) * 0.5 +
                metadata.get("knowledge_match_score", 0) * 0.2)

    def convert_single(self, extracted_product: Dict,
                       min_quality_score: float = 0.5) -> Optional[Dict]:
        """转换单个商品"""
        self.conversion_stats["total"] += 1

        try:
            quality_score = self.calculate_quality_score(extracted_product)
            if quality_score < min_quality_score:
                self.conversion_stats["low_quality"] += 1
                return None

            item_dict = extracted_product.get("item_dict", {})
            ingredients_data = extracted_product.get("ingredients", {})

            # 提取品牌
            brand = "未知品牌"
            for key, value in item_dict.items():
                if value == "品牌":
                    brand = key.split('/')[0] if '/' in key else key
                    break

            rag_product = {
                "item_id": extracted_product.get("item_id"),
                "title": extracted_product.get("title"),
                "brand": brand,
                "category": "护肤品",
                "ingredients": ingredients_data.get("full_ingredient_list", []),
                "key_actives": ingredients_data.get("key_actives", []),
                "attributes": self.extract_attributes(extracted_product),
                "rating": float(extracted_product.get("evaluate_dict", {}).get("宝贝质量", 0)),
                "quality_score": quality_score,
                "url": extracted_product.get("url")
            }

            self.conversion_stats["success"] += 1
            return rag_product

        except Exception as e:
            print(f"✗ 转换失败: {e}")
            self.conversion_stats["failed"] += 1
            return None

    def convert_batch(self, input_dir: str, output_file: str,
                      min_quality_score: float = 0.5) -> Dict:
        """批量转换"""
        input_path = Path(input_dir)

        if not input_path.exists():
            print(f"❌ 目录不存在: {input_dir}")
            print(f"请检查你的数据目录名称")
            return {"total_products": 0}

        json_files = [f for f in input_path.glob("*.json")
                      if not f.name.startswith("_")]

        print(f"\n{'=' * 60}")
        print(f"批量转换商品数据")
        print(f"{'=' * 60}")
        print(f"输入目录: {input_dir}")
        print(f"输出文件: {output_file}")
        print(f"质量阈值: {min_quality_score}")
        print(f"待处理: {len(json_files)}个文件\n")

        rag_products = []

        for json_file in tqdm(json_files, desc="转换进度"):
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    extracted = json.load(f)
                rag_product = self.convert_single(extracted, min_quality_score)
                if rag_product:
                    rag_products.append(rag_product)
            except:
                continue

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(rag_products, f, ensure_ascii=False, indent=2)

        print(f"\n{'=' * 60}")
        print("✅ 转换完成!")
        print(f"{'=' * 60}")
        print(f"总文件数: {self.conversion_stats['total']}")
        print(f"成功转换: {self.conversion_stats['success']}")
        print(f"质量过低: {self.conversion_stats['low_quality']}")
        print(f"转换失败: {self.conversion_stats['failed']}")
        print(f"\n输出文件: {output_file}")
        print(f"商品数量: {len(rag_products)}\n")

        # 统计属性分布
        if rag_products:
            attr_count = {}
            for p in rag_products:
                for attr in p.get("attributes", []):
                    attr_count[attr] = attr_count.get(attr, 0) + 1

            print(f"属性分布统计:")
            for attr, count in sorted(attr_count.items(), key=lambda x: x[1], reverse=True):
                print(f"  {attr}: {count}个商品 ({count / len(rag_products) * 100:.1f}%)")

        return {"total_products": len(rag_products), "output_file": output_file}


if __name__ == "__main__":
    adapter = ProductAdapter()

    # 🔥 重要：修改这里的目录名为你的实际目录
    # 可能是：processed_data_50, processed_data_300, 或其他
    adapter.convert_batch(
        input_dir="processed_data_300",  # 👈 改成你的目录名
        output_file="products_for_rag.json",
        min_quality_score=0.5
    )