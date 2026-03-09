# skincare_rag_system.py
# 护肤品垂类 - 完整RAG系统

import sys

sys.path.append('/mnt/user-data/outputs')

from rag_system import ProductRAGSystem
from skincare_knowledge_base import (
    get_skincare_knowledge_texts,
    USER_NEED_TO_ATTRIBUTES,
    ATTRIBUTE_TO_INGREDIENTS
)
import json
from pathlib import Path


class SkincareRAGSystem:
    """护肤品垂类RAG系统"""

    def __init__(self, api_key: str):
        """
        初始化护肤品RAG系统

        Args:
            api_key: 阿里云DashScope API Key
        """
        self.rag = ProductRAGSystem(api_key=api_key)
        self.category = "护肤品"
        print(f"✅ {self.category}垂类RAG系统初始化完成")

    def build_knowledge_base(self,
                             product_json_dir: str = None,
                             save_path: str = "skincare_kb.pkl"):
        """
        构建完整知识库

        Args:
            product_json_dir: 商品JSON文件目录（可选）
            save_path: 知识库保存路径
        """
        print(f"\n{'=' * 60}")
        print(f"开始构建{self.category}知识库")
        print(f"{'=' * 60}")

        # 1. 添加专业知识库
        print("\n📚 步骤1: 添加专业知识库")
        professional_texts = get_skincare_knowledge_texts()
        self.rag.add_industry_knowledge(
            professional_texts,
            source=f"{self.category}专业知识"
        )
        print(f"  ✓ 已添加 {len(professional_texts)} 条专业知识")

        # 2. 添加商品卖点库（如果有）
        if product_json_dir:
            print(f"\n🛍️  步骤2: 添加商品卖点库")
            product_files = list(Path(product_json_dir).glob("*.json"))
            if product_files:
                self.rag.build_knowledge_base_from_products(
                    [str(f) for f in product_files]
                )
                print(f"  ✓ 已处理 {len(product_files)} 个商品文件")
            else:
                print(f"  ⚠️  未找到商品JSON文件")

        # 3. 保存知识库
        print(f"\n💾 步骤3: 保存知识库")
        self.rag.save_knowledge_base(save_path)

        # 4. 统计信息
        total_docs = len(self.rag.vector_store.documents)
        professional_count = sum(1 for meta in self.rag.vector_store.metadatas
                                 if meta.get('source') == f"{self.category}专业知识")
        product_count = total_docs - professional_count

        print(f"\n{'=' * 60}")
        print(f"✅ {self.category}知识库构建完成！")
        print(f"{'=' * 60}")
        print(f"  专业知识：{professional_count} 条")
        print(f"  商品卖点：{product_count} 条")
        print(f"  总计：{total_docs} 条")
        print(f"  保存路径：{save_path}")
        print(f"{'=' * 60}")

    def load_knowledge_base(self, path: str = "skincare_kb.pkl"):
        """加载知识库"""
        self.rag.load_knowledge_base(path)
        print(f"✅ 已加载{self.category}知识库")

    def query(self, user_question: str, k: int = 5):
        """
        智能问答

        Args:
            user_question: 用户问题
            k: 检索文档数量

        Returns:
            dict: 包含answer, sources, faithfulness等
        """
        return self.rag.query(user_question, k=k)

    def query_with_products(self, user_need: str, k_knowledge: int = 3, k_product: int = 5):
        """
        基于用户需求的完整查询：专业建议 + 商品推荐

        Args:
            user_need: 用户需求描述
            k_knowledge: 检索专业知识数量
            k_product: 检索商品数量

        Returns:
            dict: 包含专业建议、推荐商品、属性分析
        """
        print(f"\n{'=' * 60}")
        print(f"处理用户需求：{user_need}")
        print(f"{'=' * 60}")

        # 1. 分析用户需求，提取关键词
        need_keywords = self._extract_need_keywords(user_need)
        print(f"\n📋 需求分析：{', '.join(need_keywords)}")

        # 2. 检索专业知识
        print(f"\n🔍 检索专业知识...")
        knowledge_result = self.rag.query(user_need, k=k_knowledge)

        # 3. 提取推荐属性
        attributes = self._extract_attributes(user_need, need_keywords)
        print(f"\n📊 推荐属性：{', '.join(attributes)}")

        # 4. 提取AVP
        avps = self._extract_avps(attributes)
        print(f"\n🧪 核心成分（AVP）：")
        for avp in avps[:5]:
            print(f"  - {avp['ingredient']} ({avp['concentration']}): {avp['function'][:30]}...")

        # 5. 检索推荐商品
        print(f"\n🛍️  检索推荐商品...")
        products = self._search_products(attributes, k=k_product)

        # 6. 组装结果
        result = {
            'user_need': user_need,
            'need_keywords': need_keywords,
            'professional_advice': knowledge_result['answer'],
            'attributes': attributes,
            'avps': avps,
            'recommended_products': products,
            'faithfulness': knowledge_result['faithfulness'],
            'sources': knowledge_result['sources']
        }

        return result

    def _extract_need_keywords(self, user_need: str):
        """从用户需求中提取关键词"""
        keywords = []

        # 简单关键词匹配（实际可以用LLM提取）
        need_map = {
            '保湿': ['保湿', '补水', '干燥', '缺水'],
            '美白': ['美白', '淡斑', '提亮', '暗沉'],
            '抗老': ['抗老', '抗衰', '细纹', '皱纹', '紧致'],
            '控油': ['控油', '出油', '油腻', 'T区'],
            '祛痘': ['祛痘', '痘痘', '粉刺', '痘印'],
            '敏感': ['敏感', '泛红', '刺激', '屏障']
        }

        for key, terms in need_map.items():
            if any(term in user_need for term in terms):
                keywords.append(key)

        return keywords if keywords else ['基础护理']

    def _extract_attributes(self, user_need: str, keywords: list):
        """根据需求提取属性"""
        attributes = []

        # 从知识库映射
        for need, info in USER_NEED_TO_ATTRIBUTES.items():
            if need in user_need or any(k in need for k in keywords):
                attributes.extend(info['attributes'])

        # 去重
        return list(set(attributes))

    def _extract_avps(self, attributes: list):
        """根据属性提取AVP"""
        avps = []

        for attr in attributes:
            if attr in ATTRIBUTE_TO_INGREDIENTS:
                ingredients_data = ATTRIBUTE_TO_INGREDIENTS[attr]
                for ing in ingredients_data.get('core_ingredients', [])[:3]:  # 每个属性取前3个
                    avp = {
                        'attribute': attr,
                        'ingredient': ing['name'],
                        'concentration': ing.get('concentration', ''),
                        'function': ing['function']
                    }
                    avps.append(avp)

        return avps

    def _search_products(self, attributes: list, k: int = 5):
        """根据属性搜索商品"""
        # 构建搜索查询
        query = f"推荐具有以下特点的护肤品：{', '.join(attributes)}"

        # 检索
        results = self.rag.vector_store.similarity_search(query, k=k * 2)

        # 过滤出商品类型
        products = []
        for result in results:
            meta = result['metadata']
            # 判断是否为商品（有item_id）
            if meta.get('item_id'):
                products.append({
                    'item_id': meta.get('item_id'),
                    'title': meta.get('title', ''),
                    'dimension': meta.get('dimension', ''),
                    'score': result['score'],
                    'content': result['content'][:100]  # 摘要
                })

                if len(products) >= k:
                    break

        return products

    def format_response(self, result: dict):
        """格式化输出结果"""
        print(f"\n{'=' * 80}")
        print(f"💬 专业建议")
        print(f"{'=' * 80}")
        print(result['professional_advice'])

        print(f"\n{'=' * 80}")
        print(f"🎯 属性分析")
        print(f"{'=' * 80}")
        print(f"推荐关注属性：{', '.join(result['attributes'])}")

        print(f"\n{'=' * 80}")
        print(f"🧪 核心成分（AVP）")
        print(f"{'=' * 80}")
        for i, avp in enumerate(result['avps'][:10], 1):
            print(f"{i}. {avp['ingredient']} ({avp['concentration']})")
            print(f"   作用：{avp['function']}")
            print()

        if result['recommended_products']:
            print(f"{'=' * 80}")
            print(f"🛍️  推荐商品")
            print(f"{'=' * 80}")
            for i, prod in enumerate(result['recommended_products'], 1):
                print(f"{i}. {prod['title']}")
                print(f"   商品ID: {prod['item_id']}")
                print(f"   匹配度: {prod['score']:.2%}")
                print()

        print(f"{'=' * 80}")
        print(f"📊 评估指标")
        print(f"{'=' * 80}")
        print(f"信息可靠率：{result['faithfulness']:.1%}")
        print(f"幻觉率：{(1 - result['faithfulness']):.1%}")


def demo_basic_usage(api_key: str):
    """演示1：基础使用"""
    print("\n" + "=" * 80)
    print("演示1: 基础使用 - 构建护肤品知识库")
    print("=" * 80)

    # 初始化系统
    skincare_rag = SkincareRAGSystem(api_key=api_key)

    # 构建知识库（只用专业知识，不加商品数据）
    skincare_rag.build_knowledge_base(
        product_json_dir=None,  # 暂时不加商品
        save_path="skincare_kb_demo.pkl"
    )

    # 测试问答
    print("\n" + "=" * 80)
    print("测试问答")
    print("=" * 80)

    questions = [
        "干性皮肤应该怎么护理？",
        "烟酰胺有什么作用？",
        "敏感肌可以用什么成分？"
    ]

    for q in questions:
        print(f"\n❓ 问题：{q}")
        result = skincare_rag.query(q)
        print(f"\n💬 回答：\n{result['answer']}")
        print(f"\n📊 信息可靠率：{result['faithfulness']:.1%}")


def demo_with_user_need(api_key: str):
    """演示2：完整的用户需求处理"""
    print("\n" + "=" * 80)
    print("演示2: 完整用户需求处理")
    print("=" * 80)

    # 加载已构建的知识库
    skincare_rag = SkincareRAGSystem(api_key=api_key)
    skincare_rag.load_knowledge_base("skincare_kb_demo.pkl")

    # 用户需求
    user_need = "我是干性敏感肌，最近换季皮肤很干还有点泛红，想找保湿舒缓的护肤品"

    # 完整查询
    result = skincare_rag.query_with_products(user_need)

    # 格式化输出
    skincare_rag.format_response(result)


def demo_evaluation(api_key: str):
    """演示3：评估功能"""
    print("\n" + "=" * 80)
    print("演示3: 评估功能演示")
    print("=" * 80)

    skincare_rag = SkincareRAGSystem(api_key=api_key)
    skincare_rag.load_knowledge_base("skincare_kb_demo.pkl")

    # 模拟验证集
    test_cases = [
        {
            "user_need": "油性皮肤控油",
            "ground_truth_attributes": ["控油清爽", "收缩毛孔"],
            "ground_truth_avps": [
                {"ingredient": "烟酰胺", "concentration": "4-5%"},
                {"ingredient": "水杨酸", "concentration": "2%"}
            ]
        },
        {
            "user_need": "美白淡斑",
            "ground_truth_attributes": ["美白提亮", "淡化色斑"],
            "ground_truth_avps": [
                {"ingredient": "烟酰胺", "concentration": "≥3%"},
                {"ingredient": "维生素C", "concentration": "5-20%"}
            ]
        }
    ]

    print("\n开始评估...")

    for i, test in enumerate(test_cases, 1):
        print(f"\n{'=' * 60}")
        print(f"测试用例 {i}")
        print(f"{'=' * 60}")

        result = skincare_rag.query_with_products(test['user_need'])

        # 计算属性准确率和召回率
        predicted_attrs = set(result['attributes'])
        ground_truth_attrs = set(test['ground_truth_attributes'])

        correct_attrs = predicted_attrs & ground_truth_attrs
        attr_precision = len(correct_attrs) / len(predicted_attrs) if predicted_attrs else 0
        attr_recall = len(correct_attrs) / len(ground_truth_attrs) if ground_truth_attrs else 0

        print(f"\n属性评估：")
        print(f"  预测属性：{predicted_attrs}")
        print(f"  标注属性：{ground_truth_attrs}")
        print(f"  准确率：{attr_precision:.1%}")
        print(f"  召回率：{attr_recall:.1%}")

        # AVP评估（简化版）
        predicted_ingredients = {avp['ingredient'] for avp in result['avps']}
        ground_truth_ingredients = {avp['ingredient'] for avp in test['ground_truth_avps']}

        correct_ingredients = predicted_ingredients & ground_truth_ingredients
        avp_precision = len(correct_ingredients) / len(predicted_ingredients) if predicted_ingredients else 0
        avp_recall = len(correct_ingredients) / len(ground_truth_ingredients) if ground_truth_ingredients else 0

        print(f"\nAVP评估：")
        print(f"  预测成分：{predicted_ingredients}")
        print(f"  标注成分：{ground_truth_ingredients}")
        print(f"  准确率：{avp_precision:.1%}")
        print(f"  召回率：{avp_recall:.1%}")

        print(f"\n信息可靠率：{result['faithfulness']:.1%}")
        print(f"幻觉率：{(1 - result['faithfulness']):.1%}")


if __name__ == "__main__":
    # 配置API Key
    API_KEY = "sk-your-dashscope-api-key"

    print("护肤品垂类RAG系统演示")
    print("=" * 80)
    print("请选择演示：")
    print("1. 基础使用 - 构建知识库并问答")
    print("2. 完整流程 - 用户需求分析+商品推荐")
    print("3. 评估功能 - 验收指标测试")
    print("=" * 80)

    # 运行演示（取消注释想要运行的部分）

    # 演示1: 基础使用
    # demo_basic_usage(API_KEY)

    # 演示2: 完整用户需求处理
    # demo_with_user_need(API_KEY)

    # 演示3: 评估功能
    # demo_evaluation(API_KEY)

    print("\n使用方法：")
    print("1. 替换API_KEY为你的阿里云DashScope密钥")
    print("2. 取消注释想要运行的演示")
    print("3. 运行脚本: python skincare_rag_system.py")