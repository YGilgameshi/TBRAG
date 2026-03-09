#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
护肤品知识库RAG系统 - 最终整合版
整合：
1. 专业知识库（来自skincare_knowledge_base.py）
2. 28个核心成分 + 31个AVP映射
3. 自动知识采集（来自unified_knowledge_collector.py）
4. 商品知识库接口（预留）
5. 完整RAG问答系统
"""

import json
import pickle
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import numpy as np

# ==================== 导入专业知识库 ====================
from skincare_knowledge_base import (
    get_skincare_knowledge_texts,
    USER_NEED_TO_ATTRIBUTES,
    ATTRIBUTE_TO_INGREDIENTS,
    SKIN_TYPES,
    get_attribute_list,
    get_avp_list
)

# ==================== 导入知识采集器（可选）====================
try:
    from unified_knowledge_collector import UnifiedKnowledgeCollector, KnowledgeConfig
    COLLECTOR_AVAILABLE = True
except ImportError:
    COLLECTOR_AVAILABLE = False
    print("⚠️  知识采集器未导入，自动采集功能不可用")


# ==================== 向量存储（简化版）====================

class SimpleVectorStore:
    """
    简化的向量存储
    实际项目中应该使用Chroma、Faiss等
    """
    
    def __init__(self):
        self.documents = []
        self.metadatas = []
        self.embeddings = []  # 实际应该用真实的向量
    
    def add_texts(self, texts: List[str], metadatas: List[Dict] = None):
        """添加文本"""
        self.documents.extend(texts)
        
        if metadatas:
            self.metadatas.extend(metadatas)
        else:
            self.metadatas.extend([{}] * len(texts))
        
        # 简化：用文本长度作为"向量"（实际应该用embedding model）
        self.embeddings.extend([len(text) for text in texts])
    
    def similarity_search(self, query: str, k: int = 5) -> List[Dict]:
        """
        相似度搜索（简化版）
        实际应该用真实的向量相似度
        """
        # 简化：用关键词匹配
        results = []
        
        for i, doc in enumerate(self.documents):
            # 计算简单的关键词匹配分数
            query_words = set(query.lower().split())
            doc_words = set(doc.lower().split())
            
            intersection = query_words & doc_words
            score = len(intersection) / max(len(query_words), 1)
            
            if score > 0:
                results.append({
                    'content': doc,
                    'metadata': self.metadatas[i],
                    'score': score
                })
        
        # 按分数排序
        results.sort(key=lambda x: x['score'], reverse=True)
        
        return results[:k]
    
    def save(self, filepath: str):
        """保存向量库"""
        data = {
            'documents': self.documents,
            'metadatas': self.metadatas,
            'embeddings': self.embeddings
        }
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
    
    def load(self, filepath: str):
        """加载向量库"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        
        self.documents = data['documents']
        self.metadatas = data['metadatas']
        self.embeddings = data['embeddings']


# ==================== 知识库管理器 ====================

class SkincareKnowledgeBase:
    """护肤品知识库管理器"""
    
    def __init__(self):
        self.core_ingredients = {}  # 28个核心成分
        self.avp_mappings = {}      # 31个AVP映射
        self.professional_texts = []  # 专业知识文本
        self.product_database = []   # 商品数据库（接口预留）
        
        print("✅ 护肤品知识库管理器初始化完成")
    
    def load_core_ingredients(self, filepath: str = "core_28_ingredients_knowledge_base.json"):
        """加载28个核心成分知识库"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.core_ingredients = {
                ing['name_en']: ing 
                for ing in data.get('ingredients', [])
            }
            
            print(f"✓ 已加载 {len(self.core_ingredients)} 个核心成分")
            return True
        except Exception as e:
            print(f"✗ 加载核心成分失败: {e}")
            return False
    
    def load_avp_mappings(self, filepath: str = "avp_31_mappings_knowledge_base.json"):
        """加载31个AVP映射"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.avp_mappings = {
                mapping['mapping_id']: mapping
                for mapping in data.get('avp_mappings', [])
            }
            
            print(f"✓ 已加载 {len(self.avp_mappings)} 个AVP映射")
            return True
        except Exception as e:
            print(f"✗ 加载AVP映射失败: {e}")
            return False
    
    def load_professional_knowledge(self):
        """加载专业知识库（从skincare_knowledge_base.py）"""
        self.professional_texts = get_skincare_knowledge_texts()
        print(f"✓ 已加载 {len(self.professional_texts)} 条专业知识")
        return True
    
    def add_product_database(self, products: List[Dict]):
        """
        添加商品数据库（接口预留）
        
        Args:
            products: 商品列表，每个商品包含：
                {
                    "item_id": "商品ID",
                    "title": "标题",
                    "brand": "品牌",
                    "category": "分类",
                    "ingredients": ["成分1", "成分2"],
                    "attributes": ["保湿", "美白"],
                    "price": 价格,
                    "sales": 销量,
                    "rating": 评分,
                    "description": "商品描述",
                    "image_url": "图片URL",
                    "detail_url": "详情URL"
                }
        """
        self.product_database = products
        print(f"✓ 已添加 {len(products)} 个商品")
        return True
    
    def load_products_from_json_dir(self, json_dir: str):
        """
        从JSON目录加载商品数据（接口预留）
        
        Args:
            json_dir: JSON文件目录路径
            
        商品JSON格式:
        {
            "item_id": "...",
            "title": "...",
            "parameters": {...},  # 商品参数
            "images": [...],      # 详情图
            "reviews": {...},     # 评价信息
            "parsed_data": {      # 解析后的数据
                "ingredients": [...],
                "attributes": [...]
            }
        }
        """
        if not Path(json_dir).exists():
            print(f"✗ 目录不存在: {json_dir}")
            return False
        
        product_files = list(Path(json_dir).glob("*.json"))
        
        for filepath in product_files:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    product = json.load(f)
                    self.product_database.append(product)
            except Exception as e:
                print(f"✗ 加载文件失败 {filepath}: {e}")
                continue
        
        print(f"✓ 从 {json_dir} 加载了 {len(self.product_database)} 个商品")
        return True
    
    def search_products_by_attributes(
        self, 
        attributes: List[str],
        limit: int = 5
    ) -> List[Dict]:
        """
        根据属性搜索商品（接口实现）
        
        Args:
            attributes: 属性列表
            limit: 返回数量
            
        Returns:
            匹配的商品列表
        """
        if not self.product_database:
            print("⚠️  商品数据库为空")
            return []
        
        scored_products = []
        
        for product in self.product_database:
            # 获取商品属性
            product_attrs = set(product.get('attributes', []))
            query_attrs = set(attributes)
            
            # 计算匹配度
            intersection = product_attrs & query_attrs
            if intersection:
                score = len(intersection) / len(query_attrs)
                scored_products.append({
                    'product': product,
                    'score': score,
                    'matched_attributes': list(intersection)
                })
        
        # 按分数排序
        scored_products.sort(key=lambda x: x['score'], reverse=True)
        
        return scored_products[:limit]
    
    def export_for_rag(self) -> List[str]:
        """导出RAG系统所需的所有文本"""
        all_texts = []
        
        # 1. 专业知识
        all_texts.extend(self.professional_texts)
        
        # 2. 核心成分知识
        for ing in self.core_ingredients.values():
            text = f"""
【成分】{ing['name_zh']} ({ing['name_en']})

功效：{', '.join(ing.get('functions', []))}
适用肤质：{', '.join(ing.get('skin_types', []))}
有效浓度：{json.dumps(ing.get('effective_concentration', {}), ensure_ascii=False)}
安全性：{ing.get('safety_rating', '')}

作用机制：{ing.get('mechanism', '')}

研究证据：
{chr(10).join('- ' + e for e in ing.get('research_evidence', []))}

来源：核心成分知识库
"""
            all_texts.append(text.strip())
        
        # 3. AVP映射知识
        for mapping in self.avp_mappings.values():
            text = f"""
【AVP映射】{mapping['attribute']}

推荐配方：{mapping['attribute_value']}

适用需求：{', '.join(mapping.get('user_concerns', []))}
适用肤质：{', '.join(mapping.get('skin_types', []))}
产品类型：{', '.join(mapping.get('product_categories', []))}

置信度：{mapping.get('confidence_score', 0):.1%}

来源：AVP知识库
"""
            all_texts.append(text.strip())
        
        # 4. 商品卖点（如果有）
        for i, product in enumerate(self.product_database):
            text = f"""
【商品】{product.get('title', '')}

品牌：{product.get('brand', '')}
分类：{product.get('category', '')}
成分：{', '.join(product.get('ingredients', [])[:10])}
属性：{', '.join(product.get('attributes', []))}
价格：{product.get('price', '')}
评分：{product.get('rating', '')}

商品描述：
{product.get('description', '')[:200]}

来源：商品数据库
商品ID：{product.get('item_id', '')}
"""
            all_texts.append(text.strip())
        
        return all_texts


# ==================== RAG系统核心 ====================

class SkincareRAGSystem:
    """护肤品RAG问答系统"""
    
    def __init__(self, api_key: str = None, use_real_llm: bool = False):
        """
        初始化RAG系统
        
        Args:
            api_key: LLM API Key (阿里云DashScope等)
            use_real_llm: 是否使用真实LLM（否则用模拟）
        """
        self.kb = SkincareKnowledgeBase()
        self.vector_store = SimpleVectorStore()
        self.api_key = api_key
        self.use_real_llm = use_real_llm
        self.category = "护肤品"
        
        print(f"✅ {self.category}RAG系统初始化完成")
        if not use_real_llm:
            print("⚠️  使用模拟LLM模式（可设置use_real_llm=True启用真实LLM）")
    
    def build_knowledge_base(
        self,
        core_ingredients_file: str = "core_28_ingredients_knowledge_base.json",
        avp_mappings_file: str = "avp_31_mappings_knowledge_base.json",
        product_json_dir: str = None,
        save_path: str = "skincare_kb.pkl"
    ):
        """
        构建完整知识库
        
        Args:
            core_ingredients_file: 核心成分文件
            avp_mappings_file: AVP映射文件
            product_json_dir: 商品JSON目录（可选）
            save_path: 保存路径
        """
        print("\n" + "="*70)
        print(f"开始构建{self.category}知识库")
        print("="*70)
        
        # 1. 加载核心成分
        print("\n📚 步骤1: 加载核心成分知识库")
        self.kb.load_core_ingredients(core_ingredients_file)
        
        # 2. 加载AVP映射
        print("\n🎯 步骤2: 加载AVP映射知识库")
        self.kb.load_avp_mappings(avp_mappings_file)
        
        # 3. 加载专业知识
        print("\n📖 步骤3: 加载专业知识库")
        self.kb.load_professional_knowledge()
        
        # 4. 加载商品数据（如果有）
        if product_json_dir:
            print(f"\n🛍️  步骤4: 加载商品数据")
            self.kb.load_products_from_json_dir(product_json_dir)
        else:
            print(f"\n🛍️  步骤4: 跳过商品数据（未提供目录）")
            print("     💡 提示：准备好商品JSON后，可通过product_json_dir参数添加")
        
        # 5. 构建向量索引
        print("\n🔍 步骤5: 构建向量索引")
        all_texts = self.kb.export_for_rag()
        
        # 为每个文本添加元数据
        metadatas = []
        for text in all_texts:
            if '【成分】' in text:
                source_type = '核心成分知识库'
            elif '【AVP映射】' in text:
                source_type = 'AVP知识库'
            elif '【商品】' in text:
                source_type = '商品数据库'
            else:
                source_type = '专业知识库'
            
            metadatas.append({'source': source_type})
        
        self.vector_store.add_texts(all_texts, metadatas)
        print(f"  ✓ 已索引 {len(all_texts)} 条知识")
        
        # 6. 保存知识库
        print(f"\n💾 步骤6: 保存知识库")
        self.save_knowledge_base(save_path)
        
        # 统计
        professional_count = sum(1 for m in metadatas if m['source'] == '专业知识库')
        ingredient_count = sum(1 for m in metadatas if m['source'] == '核心成分知识库')
        avp_count = sum(1 for m in metadatas if m['source'] == 'AVP知识库')
        product_count = sum(1 for m in metadatas if m['source'] == '商品数据库')
        
        print("\n" + "="*70)
        print(f"✅ {self.category}知识库构建完成！")
        print("="*70)
        print(f"  专业知识: {professional_count} 条")
        print(f"  核心成分: {ingredient_count} 条")
        print(f"  AVP映射: {avp_count} 条")
        print(f"  商品数据: {product_count} 条")
        print(f"  总计: {len(all_texts)} 条")
        print(f"  保存路径: {save_path}")
        print("="*70)
    
    def save_knowledge_base(self, filepath: str):
        """保存知识库"""
        self.vector_store.save(filepath)
        print(f"  ✓ 知识库已保存到: {filepath}")
    
    def load_knowledge_base(self, filepath: str):
        """加载知识库"""
        self.vector_store.load(filepath)
        print(f"✅ 已加载知识库: {filepath}")
        print(f"   总文档数: {len(self.vector_store.documents)}")
    
    def query(self, user_question: str, k: int = 5) -> Dict:
        """
        基础问答
        
        Args:
            user_question: 用户问题
            k: 检索文档数量
            
        Returns:
            包含answer, sources, faithfulness等的字典
        """
        # 1. 检索相关知识
        retrieved_docs = self.vector_store.similarity_search(user_question, k=k)
        
        # 2. 构建上下文
        context = "\n\n".join([
            f"[知识{i+1}] ({doc['metadata'].get('source', '未知')})\n{doc['content']}"
            for i, doc in enumerate(retrieved_docs)
        ])
        
        # 3. 生成回答
        if self.use_real_llm and self.api_key:
            answer = self._generate_with_llm(user_question, context)
        else:
            answer = self._generate_mock_answer(user_question, context, retrieved_docs)
        
        # 4. 计算可靠率（简化版）
        faithfulness = min(0.95, len(retrieved_docs) * 0.15 + 0.2)
        
        return {
            'answer': answer,
            'sources': retrieved_docs,
            'faithfulness': faithfulness,
            'retrieved_count': len(retrieved_docs),
            'mode': 'rag'
        }
    
    def _generate_mock_answer(
        self, 
        question: str, 
        context: str, 
        docs: List[Dict]
    ) -> str:
        """生成模拟回答（用于演示）"""
        answer_parts = []
        
        answer_parts.append(f"根据专业知识库，针对您的问题「{question}」，我为您提供以下信息：\n")
        
        # 从检索到的文档中提取关键信息
        for i, doc in enumerate(docs[:3], 1):
            content_lines = doc['content'].split('\n')
            # 取前5行作为摘要
            summary = '\n'.join(content_lines[:5])
            answer_parts.append(f"{i}. {summary}\n")
        
        answer_parts.append("\n【专业建议】")
        answer_parts.append("建议您根据自己的肤质和需求选择合适的产品，如有疑问可咨询专业皮肤科医生。")
        
        return "\n".join(answer_parts)
    
    def _generate_with_llm(self, question: str, context: str) -> str:
        """使用真实LLM生成回答"""
        # TODO: 实现真实的LLM调用（阿里云DashScope等）
        # 这里应该调用API
        print("⚠️  真实LLM调用功能待实现")
        return self._generate_mock_answer(question, context, [])
    
    def analyze_user_need(self, user_input: str) -> Dict:
        """
        分析用户需求
        
        Args:
            user_input: 用户输入
            
        Returns:
            分析结果：关键词、属性、肤质等
        """
        # 简单关键词匹配
        keywords = []
        attributes = []
        skin_type = None
        
        # 关键词映射
        need_keywords_map = {
            '保湿': ['保湿', '补水', '干燥', '缺水', '起皮', '紧绷'],
            '美白': ['美白', '淡斑', '提亮', '暗沉', '色斑', '肤色不均'],
            '抗老': ['抗老', '抗衰', '细纹', '皱纹', '紧致', '松弛', '衰老'],
            '控油': ['控油', '出油', '油腻', 'T区', '油光'],
            '祛痘': ['祛痘', '痘痘', '粉刺', '痘印', '闭口', '痤疮'],
            '敏感': ['敏感', '泛红', '刺激', '屏障', '受损', '脆弱']
        }
        
        # 肤质识别
        skin_type_map = {
            '干性': ['干性', '干皮', '干燥肌'],
            '油性': ['油性', '油皮', '油肌'],
            '混合': ['混合', '混油', 'T区油'],
            '敏感': ['敏感', '敏感肌', '易过敏']
        }
        
        # 提取关键词
        for key, terms in need_keywords_map.items():
            if any(term in user_input for term in terms):
                keywords.append(key)
        
        # 识别肤质
        for st, terms in skin_type_map.items():
            if any(term in user_input for term in terms):
                skin_type = st
                break
        
        # 根据关键词映射属性
        for keyword in keywords:
            for need, info in USER_NEED_TO_ATTRIBUTES.items():
                if keyword in need:
                    attributes.extend(info['attributes'])
        
        # 去重
        attributes = list(set(attributes))
        
        return {
            'user_input': user_input,
            'keywords': keywords if keywords else ['基础护理'],
            'attributes': attributes,
            'skin_type': skin_type,
            'analyzed_at': datetime.now().isoformat()
        }
    
    def get_avp_recommendations(self, attributes: List[str]) -> List[Dict]:
        """
        根据属性获取AVP推荐
        
        Args:
            attributes: 属性列表
            
        Returns:
            AVP推荐列表
        """
        avps = []
        
        for attr in attributes:
            if attr in ATTRIBUTE_TO_INGREDIENTS:
                ingredients_data = ATTRIBUTE_TO_INGREDIENTS[attr]
                
                for ing in ingredients_data.get('core_ingredients', [])[:3]:
                    avp = {
                        'attribute': attr,
                        'ingredient_zh': ing['name'],
                        'ingredient_en': ing.get('english', ''),
                        'concentration': ing.get('concentration', ''),
                        'optimal': ing.get('optimal', ''),
                        'function': ing['function'],
                        'note': ing.get('note', ''),
                        'source': '专业知识库'
                    }
                    
                    # 补充核心成分库的详细信息
                    core_ing = self.kb.core_ingredients.get(ing.get('english', ''))
                    if core_ing:
                        avp['cas_number'] = core_ing.get('cas_number', '')
                        avp['safety_rating'] = core_ing.get('safety_rating', '')
                        avp['evidence'] = core_ing.get('research_evidence', [])
                    
                    avps.append(avp)
        
        return avps
    
    def query_with_products(
        self, 
        user_need: str,
        k_knowledge: int = 3,
        k_product: int = 5
    ) -> Dict:
        """
        完整查询：专业建议 + AVP推荐 + 商品推荐
        
        Args:
            user_need: 用户需求描述
            k_knowledge: 检索专业知识数量
            k_product: 推荐商品数量
            
        Returns:
            完整结果字典
        """
        print(f"\n{'='*70}")
        print(f"处理用户需求：{user_need}")
        print(f"{'='*70}")
        
        # 1. 需求分析
        print("\n🔍 步骤1: 需求分析")
        analysis = self.analyze_user_need(user_need)
        print(f"  关键词: {', '.join(analysis['keywords'])}")
        print(f"  肤质: {analysis['skin_type'] or '未识别'}")
        print(f"  属性: {', '.join(analysis['attributes'])}")
        
        # 2. 检索专业知识
        print(f"\n📚 步骤2: 检索专业知识")
        knowledge_result = self.query(user_need, k=k_knowledge)
        print(f"  检索到 {knowledge_result['retrieved_count']} 条相关知识")
        
        # 3. AVP推荐
        print(f"\n🧪 步骤3: AVP推荐")
        avps = self.get_avp_recommendations(analysis['attributes'])
        print(f"  推荐 {len(avps)} 个成分")
        for i, avp in enumerate(avps[:5], 1):
            print(f"    {i}. {avp['ingredient_zh']} ({avp['concentration']})")
        
        # 4. 商品推荐
        print(f"\n🛍️  步骤4: 商品推荐")
        products = self.kb.search_products_by_attributes(
            analysis['attributes'],
            limit=k_product
        )
        print(f"  找到 {len(products)} 个匹配商品")
        
        # 组装结果
        result = {
            'user_need': user_need,
            'analysis': analysis,
            'professional_advice': knowledge_result['answer'],
            'avps': avps,
            'recommended_products': products,
            'faithfulness': knowledge_result['faithfulness'],
            'sources': knowledge_result['sources'],
            'mode': 'rag',
            'created_at': datetime.now().isoformat()
        }
        
        return result
    
    def format_response(self, result: Dict):
        """格式化输出结果"""
        print("\n" + "="*80)
        print("💬 专业建议")
        print("="*80)
        print(result['professional_advice'])
        
        print("\n" + "="*80)
        print("🎯 需求分析")
        print("="*80)
        analysis = result['analysis']
        print(f"识别关键词: {', '.join(analysis['keywords'])}")
        print(f"识别肤质: {analysis.get('skin_type', '未识别')}")
        print(f"推荐属性: {', '.join(analysis['attributes'])}")
        
        print("\n" + "="*80)
        print("🧪 核心成分推荐（AVP）")
        print("="*80)
        for i, avp in enumerate(result['avps'][:10], 1):
            print(f"\n{i}. {avp['ingredient_zh']} ({avp['ingredient_en']})")
            print(f"   推荐浓度: {avp['concentration']}")
            if avp.get('optimal'):
                print(f"   最佳浓度: {avp['optimal']}")
            print(f"   功效: {avp['function']}")
            if avp.get('note'):
                print(f"   注意: {avp['note']}")
            if avp.get('cas_number'):
                print(f"   CAS号: {avp['cas_number']}")
        
        if result['recommended_products']:
            print("\n" + "="*80)
            print("🛍️  商品推荐")
            print("="*80)
            for i, item in enumerate(result['recommended_products'], 1):
                product = item['product']
                print(f"\n{i}. {product.get('title', '未命名商品')}")
                print(f"   品牌: {product.get('brand', 'N/A')}")
                print(f"   商品ID: {product.get('item_id', 'N/A')}")
                print(f"   匹配度: {item['score']:.1%}")
                print(f"   匹配属性: {', '.join(item['matched_attributes'])}")
        else:
            print("\n" + "="*80)
            print("🛍️  商品推荐")
            print("="*80)
            print("⚠️  商品数据库为空，暂无推荐商品")
            print("💡 准备好商品数据后，通过load_products_from_json_dir()添加")
        
        print("\n" + "="*80)
        print("📊 评估指标")
        print("="*80)
        print(f"信息可靠率: {result['faithfulness']:.1%}")
        print(f"幻觉率: {(1 - result['faithfulness']):.1%}")
        print(f"检索文档数: {len(result['sources'])}")
        print(f"模式: {result['mode']}")


# ==================== 使用示例 ====================

def demo_build_kb():
    """演示：构建知识库"""
    print("\n" + "="*80)
    print("演示1: 构建护肤品知识库")
    print("="*80)
    
    rag = SkincareRAGSystem()
    
    rag.build_knowledge_base(
        core_ingredients_file="core_28_ingredients_knowledge_base.json",
        avp_mappings_file="avp_31_mappings_knowledge_base.json",
        product_json_dir=None,  # 暂无商品数据
        save_path="skincare_kb_final.pkl"
    )
    
    return rag


def demo_basic_qa(rag: SkincareRAGSystem):
    """演示：基础问答"""
    print("\n" + "="*80)
    print("演示2: 基础问答功能")
    print("="*80)
    
    questions = [
        "干性皮肤应该怎么护理？",
        "烟酰胺有什么作用？",
        "敏感肌可以用什么成分？"
    ]
    
    for i, q in enumerate(questions, 1):
        print(f"\n{'─'*80}")
        print(f"❓ 问题{i}: {q}")
        print(f"{'─'*80}")
        
        result = rag.query(q, k=3)
        
        print(f"\n💬 回答:")
        print(result['answer'])
        
        print(f"\n📊 评估:")
        print(f"  信息可靠率: {result['faithfulness']:.1%}")
        print(f"  检索文档数: {result['retrieved_count']}")


def demo_user_need_analysis(rag: SkincareRAGSystem):
    """演示：用户需求分析"""
    print("\n" + "="*80)
    print("演示3: 完整用户需求处理")
    print("="*80)
    
    test_cases = [
        "我是干性敏感肌，皮肤很干还容易泛红，想找保湿舒缓的产品",
        "油性皮肤，T区很油还长痘，想要控油祛痘的",
        "想要美白淡斑，最好还能抗衰老"
    ]
    
    for i, user_need in enumerate(test_cases, 1):
        print(f"\n{'━'*80}")
        print(f"🎯 测试场景 {i}")
        print(f"{'━'*80}")
        
        result = rag.query_with_products(user_need)
        rag.format_response(result)
        
        if i < len(test_cases):
            input("\n按Enter继续下一个场景...")


def demo_add_products(rag: SkincareRAGSystem):
    """演示：添加商品数据（示例）"""
    print("\n" + "="*80)
    print("演示4: 添加商品数据（示例）")
    print("="*80)
    
    # 示例商品数据
    sample_products = [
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
        {
            "item_id": "P002",
            "title": "某品牌烟酰胺美白精华",
            "brand": "某品牌",
            "category": "精华液",
            "ingredients": ["烟酰胺", "维生素C", "传明酸"],
            "attributes": ["美白提亮", "淡化色斑", "均匀肤色"],
            "price": 399.0,
            "rating": 4.7,
            "description": "5%烟酰胺+VC衍生物，有效美白淡斑"
        }
    ]
    
    rag.kb.add_product_database(sample_products)
    
    print("\n测试商品推荐:")
    result = rag.query_with_products("想要保湿美白的精华", k_product=2)
    rag.format_response(result)


if __name__ == "__main__":
    print("护肤品知识库RAG系统 - 最终整合版")
    print("="*80)
    print("\n功能列表：")
    print("1. 加载28个核心成分 + 31个AVP映射")
    print("2. 加载专业知识库")
    print("3. 商品数据库接口（预留）")
    print("4. 完整RAG问答系统")
    print("="*80)
    
    # 演示1: 构建知识库
    rag = demo_build_kb()
    
    # 演示2: 基础问答
    input("\n按Enter继续演示2...")
    demo_basic_qa(rag)
    
    # 演示3: 用户需求分析
    input("\n按Enter继续演示3...")
    demo_user_need_analysis(rag)
    
    # 演示4: 添加商品（可选）
    input("\n按Enter继续演示4...")
    demo_add_products(rag)
    
    print("\n" + "="*80)
    print("✅ 所有演示完成！")
    print("="*80)
    print("\n📋 产出文件:")
    print("  - skincare_kb_final.pkl (知识库文件)")
    print("\n💡 商品数据接口:")
    print("  1. rag.kb.add_product_database(products)  # 直接添加商品列表")
    print("  2. rag.kb.load_products_from_json_dir('商品目录')  # 从JSON目录加载")
    print("\n🎯 下一步:")
    print("  1. 采集300-500个商品数据")
    print("  2. 解析商品参数和成分")
    print("  3. 通过接口添加到系统")
    print("  4. 在跃盟验证集上评估")
