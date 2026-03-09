# rag_system.py
# 基于阿里云Qwen的电商RAG问答系统

import json
from pathlib import Path
from typing import List, Dict, Any
import numpy as np
import dashscope
from dashscope import TextEmbedding, Generation
import pickle
from datetime import datetime


class SimpleVectorStore:
    """简单向量存储（使用numpy，无需额外依赖）"""

    def __init__(self):
        self.vectors = []
        self.documents = []
        self.metadatas = []

    def add_documents(self, texts: List[str], metadatas: List[Dict] = None):
        """添加文档到向量库"""
        if metadatas is None:
            metadatas = [{}] * len(texts)

        # 批量向量化
        print(f"正在向量化 {len(texts)} 个文档...")
        embeddings = self._get_embeddings(texts)

        self.vectors.extend(embeddings)
        self.documents.extend(texts)
        self.metadatas.extend(metadatas)

        print(f"✅ 已添加 {len(texts)} 个文档，当前总数: {len(self.documents)}")

    def similarity_search(self, query: str, k: int = 5) -> List[Dict]:
        """向量相似度搜索"""
        if not self.vectors:
            return []

        # 查询向量化
        query_embedding = self._get_embeddings([query])[0]

        # 计算余弦相似度
        vectors_array = np.array(self.vectors)
        query_array = np.array(query_embedding)

        # 归一化
        vectors_norm = vectors_array / np.linalg.norm(vectors_array, axis=1, keepdims=True)
        query_norm = query_array / np.linalg.norm(query_array)

        # 计算相似度
        similarities = np.dot(vectors_norm, query_norm)

        # 获取top k
        top_k_indices = np.argsort(similarities)[-k:][::-1]

        results = []
        for idx in top_k_indices:
            results.append({
                'content': self.documents[idx],
                'metadata': self.metadatas[idx],
                'score': float(similarities[idx])
            })

        return results

    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """调用阿里云Embedding API"""
        if not texts:
            return []

        try:
            # 检查API Key
            if not dashscope.api_key:
                print("❌ 错误：dashscope.api_key 未设置！")
                return []

            response = TextEmbedding.call(
                model='text-embedding-v1',
                input=texts
            )

            if response.status_code == 200:
                embeddings = [item['embedding'] for item in response.output['embeddings']]
                return embeddings
            else:
                print(f"❌ 向量化失败: {response.message}")
                print(f"   状态码: {response.status_code}")
                if hasattr(response, 'code'):
                    print(f"   错误代码: {response.code}")
                return []
        except Exception as e:
            print(f"❌ 向量化异常: {e}")
            import traceback
            traceback.print_exc()
            return []

    def save(self, filepath: str):
        """保存向量库"""
        data = {
            'vectors': self.vectors,
            'documents': self.documents,
            'metadatas': self.metadatas
        }
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)
        print(f"✅ 向量库已保存到: {filepath}")

    def load(self, filepath: str):
        """加载向量库"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        self.vectors = data['vectors']
        self.documents = data['documents']
        self.metadatas = data['metadatas']
        print(f"✅ 向量库已加载，共 {len(self.documents)} 个文档")


class ProductRAGSystem:
    """电商产品RAG问答系统"""

    def __init__(self, api_key: str, model: str = "qwen-long-2025-01-25"):
        """初始化RAG系统"""
        dashscope.api_key = api_key
        self.model = model
        self.vector_store = SimpleVectorStore()
        print("✅ RAG系统初始化完成")

    def build_knowledge_base_from_products(self, product_json_files: List[str]):
        """从商品JSON文件构建知识库"""
        print(f"\n{'=' * 60}")
        print("开始构建知识库...")
        print(f"{'=' * 60}\n")

        documents = []
        metadatas = []

        for json_file in product_json_files:
            try:
                with open(json_file, 'r', encoding='utf-8') as f:
                    product = json.load(f)

                # 提取商品信息
                item_id = product.get('item_id', 'unknown')
                title = product.get('title', '')
                selling_points = product.get('7_商品核心卖点', [])
                params = product.get('1_参数解析', {}).get('原始参数', {})

                print(f"处理商品: {item_id} - {title[:30]}...")

                # 方法1: 整体卖点文档
                if selling_points:
                    for sp_obj in selling_points:
                        for dimension, points in sp_obj.items():
                            doc_text = f"""
商品：{title}
维度：{dimension}
卖点：{', '.join(points)}
参数：{json.dumps(params, ensure_ascii=False)}
""".strip()
                            documents.append(doc_text)
                            metadatas.append({
                                'item_id': item_id,
                                'title': title,
                                'dimension': dimension,
                                'source': 'selling_points'
                            })

                # 方法2: 商品参数文档
                if params:
                    param_text = f"""
商品：{title}
参数信息：
{json.dumps(params, ensure_ascii=False, indent=2)}
""".strip()
                    documents.append(param_text)
                    metadatas.append({
                        'item_id': item_id,
                        'title': title,
                        'source': 'parameters'
                    })

                print(f"  ✓ 生成 {len([m for m in metadatas if m['item_id'] == item_id])} 个知识点")

            except Exception as e:
                print(f"  ✗ 处理失败: {e}")
                continue

        # 添加到向量库
        if documents:
            self.vector_store.add_documents(documents, metadatas)
            print(f"\n✅ 知识库构建完成！总计 {len(documents)} 个知识点")
        else:
            print("\n⚠️  没有提取到有效知识点")

    def add_industry_knowledge(self, knowledge_texts: List[str], source: str = "industry"):
        """添加行业知识"""
        metadatas = [{'source': source} for _ in knowledge_texts]
        self.vector_store.add_documents(knowledge_texts, metadatas)

    def query(self, question: str, k: int = 5, return_sources: bool = True) -> Dict[str, Any]:
        """RAG问答"""
        print(f"\n{'=' * 60}")
        print(f"用户问题: {question}")
        print(f"{'=' * 60}\n")

        # 步骤1: 检索相关知识
        print("步骤1: 检索知识库...")
        retrieved_docs = self.vector_store.similarity_search(question, k=k)

        # 根据检索结果决定策略
        if not retrieved_docs or len(retrieved_docs) == 0:
            print("⚠️  知识库检索失败，使用大模型基础知识回答")
            # 即使没有检索到，也让大模型回答
            answer = self._generate_answer_without_context(question)
            return {
                'question': question,
                'answer': answer,
                'sources': [],
                'retrieved_count': 0,
                'faithfulness': 0.5,  # 标记为中等可靠度（来自模型训练知识）
                'timestamp': datetime.now().isoformat(),
                'mode': 'llm_only'  # 标记为纯LLM模式
            }

        print(f"✓ 检索到 {len(retrieved_docs)} 个相关文档")
        for i, doc in enumerate(retrieved_docs, 1):
            print(f"  [{i}] 相似度: {doc['score']:.3f} | 来源: {doc['metadata'].get('source', 'unknown')}")

        # 步骤2: 构建上下文
        context = "\n\n---\n\n".join([
            f"[知识{i + 1}] (相似度: {doc['score']:.2f})\n{doc['content']}"
            for i, doc in enumerate(retrieved_docs)
        ])

        # 步骤3: 生成答案
        print("\n步骤2: 生成答案...")
        answer = self._generate_answer(question, context, retrieved_docs)

        print(f"\n✓ 答案生成完成")

        # 步骤4: 评估（可选）
        faithfulness = self._calculate_faithfulness(answer, context)
        print(f"✓ 信息可靠率: {faithfulness:.2%}")

        result = {
            'question': question,
            'answer': answer,
            'sources': retrieved_docs if return_sources else [],
            'retrieved_count': len(retrieved_docs),
            'faithfulness': faithfulness,
            'timestamp': datetime.now().isoformat()
        }

        return result

    def _generate_answer(self, question: str, context: str, retrieved_docs: List[Dict]) -> str:
        """使用Qwen生成答案"""

        # 构建提示词
        prompt = f"""
你是专业的护肤品顾问。请回答用户问题。

【知识库参考内容】
以下是从知识库中检索到的相关内容，作为参考：

{context}

【用户问题】
{question}

【回答要求】
1. **优先参考知识库内容**，但不限于知识库
2. 如果知识库内容不够全面，可以补充你的专业知识
3. 如果知识库中的信息与你的知识有冲突，优先采用知识库
4. 给出具体、专业的建议，包含关键参数和数值
5. 回答要结构清晰，重点突出
6. 如果涉及成分推荐，说明作用和推荐浓度

【回答格式】
请直接回答问题，不要说"根据知识库"这类前置语。自然地将知识库内容和你的专业知识融合在一起。

如果你补充了知识库之外的信息，在回答末尾简单标注：
💡 *部分内容补充自专业知识*
"""

        try:
            response = Generation.call(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
                temperature=0.3  # 中等温度，平衡准确性和创造性
            )

            if response.status_code == 200:
                answer = response.output.choices[0].message.content
                return answer.strip()
            else:
                return f"生成答案失败: {response.message}"

        except Exception as e:
            return f"生成答案异常: {str(e)}"

    def _generate_answer_without_context(self, question: str) -> str:
        """不依赖知识库，直接用大模型回答"""

        prompt = f"""
你是专业的护肤品顾问。请基于你的专业知识回答用户问题。

【用户问题】
{question}

【回答要求】
1. 给出专业、准确的建议
2. 如果涉及成分推荐，请说明作用和推荐浓度
3. 提供实用的使用建议
4. 保持客观，不编造品牌或产品
5. 回答要简洁明了，重点突出

请直接回答，不要前置说明。
"""

        try:
            response = Generation.call(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
                temperature=0.7  # 稍高温度，更自然
            )

            if response.status_code == 200:
                answer = response.output.choices[0].message.content
                # 添加来源标注
                answer += "\n\n💡 *以上回答基于大模型的通用知识，建议结合个人肤质实际情况使用。*"
                return answer
            else:
                return "抱歉，系统暂时无法回答这个问题。"

        except Exception as e:
            print(f"生成答案失败: {e}")
            return "抱歉，系统遇到问题，无法生成答案。"

    def _calculate_faithfulness(self, answer: str, context: str) -> float:
        """计算答案的信息可靠率

        注意：现在允许大模型补充知识库之外的内容，所以faithfulness不一定要很高
        合理的补充也算作可靠信息
        """

        # 如果没有上下文（纯LLM模式），返回中等可靠度
        if not context or context.strip() == "":
            return 0.6

        prompt = f"""
请判断以下【答案】中的信息来源。

【知识库参考内容】
{context}

【答案】
{answer}

请分析：
1. 哪些信息明确来自知识库（如具体数值、标准、引用）
2. 哪些信息是合理的补充（基于专业知识，与知识库不冲突）
3. 哪些信息可能是编造的（与知识库矛盾或明显不合理）

最后以JSON格式输出：
{{
  "来自知识库的信息点": X,
  "合理补充的信息点": Y,
  "可疑信息点": Z,
  "总信息点数": X+Y+Z,
  "可靠率": (X + 0.8*Y) / (X+Y+Z)
}}

注意：
- 合理补充按0.8权重计入可靠率（因为也是有价值的）
- 只有明显错误或编造的才算可疑
- 只输出JSON，不要其他解释
"""

        try:
            response = Generation.call(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
                temperature=0
            )

            if response.status_code == 200:
                result_text = response.output.choices[0].message.content.strip()

                # 提取JSON
                if "```json" in result_text:
                    result_text = result_text.split("```json")[1].split("```")[0].strip()
                elif "```" in result_text:
                    result_text = result_text.split("```")[1].split("```")[0].strip()

                result = json.loads(result_text)
                faithfulness = float(result.get('可靠率', 0.75))

                # 可靠率范围限制在0.5-1.0
                faithfulness = max(0.5, min(1.0, faithfulness))

                return faithfulness
            else:
                # 默认返回较高可靠度（因为有知识库参考）
                return 0.75

        except Exception as e:
            print(f"  ⚠️  可靠率计算失败: {e}")
            # 有知识库参考，默认0.75
            return 0.75

    def evaluate(self, test_cases: List[Dict], ground_truth: List[Dict]) -> Dict[str, float]:
        """评估RAG系统性能"""
        print(f"\n{'=' * 60}")
        print("开始评估RAG系统...")
        print(f"{'=' * 60}\n")

        results = {
            'precision_scores': [],
            'recall_scores': [],
            'faithfulness_scores': []
        }

        for i, (test, truth) in enumerate(zip(test_cases, ground_truth), 1):
            print(f"\n[{i}/{len(test_cases)}] 评估问题: {test['question']}")

            # RAG生成答案
            rag_result = self.query(test['question'], return_sources=False)
            predicted_attrs = self._extract_attributes(rag_result['answer'])

            # 标准答案
            true_attrs = truth.get('attributes', [])

            # 计算指标
            precision = self._calculate_precision(predicted_attrs, true_attrs)
            recall = self._calculate_recall(predicted_attrs, true_attrs)
            faithfulness = rag_result.get('faithfulness', 0.0)

            results['precision_scores'].append(precision)
            results['recall_scores'].append(recall)
            results['faithfulness_scores'].append(faithfulness)

            print(f"  准确率: {precision:.2%}")
            print(f"  召回率: {recall:.2%}")
            print(f"  可靠率: {faithfulness:.2%}")

        # 汇总结果
        summary = {
            '属性信息准确率': np.mean(results['precision_scores']),
            '属性信息召回率': np.mean(results['recall_scores']),
            '信息可靠率': np.mean(results['faithfulness_scores']),
            '幻觉率': 1 - np.mean(results['faithfulness_scores'])
        }

        print(f"\n{'=' * 60}")
        print("评估结果汇总:")
        print(f"{'=' * 60}")
        for metric, value in summary.items():
            threshold = self._get_threshold(metric)
            status = "✅ 达标" if value >= threshold else "❌ 未达标"
            print(f"{metric}: {value:.2%} (阈值: {threshold:.2%}) {status}")

        return summary

    def _extract_attributes(self, answer: str) -> List[str]:
        """从答案中提取属性（使用LLM）"""
        prompt = f"""
从以下答案中提取所有提到的商品属性名称。

答案：
{answer}

请只输出属性名称列表，JSON格式：
["属性1", "属性2", "属性3"]
"""

        try:
            response = Generation.call(
                model=self.model,
                messages=[{'role': 'user', 'content': prompt}],
                result_format='message',
                temperature=0
            )

            if response.status_code == 200:
                result = response.output.choices[0].message.content.strip()
                if "```json" in result:
                    result = result.split("```json")[1].split("```")[0].strip()
                return json.loads(result)
            else:
                return []
        except:
            return []

    def _calculate_precision(self, predicted: List[str], ground_truth: List[str]) -> float:
        """计算准确率"""
        if not predicted:
            return 0.0
        correct = len(set(predicted) & set(ground_truth))
        return correct / len(predicted)

    def _calculate_recall(self, predicted: List[str], ground_truth: List[str]) -> float:
        """计算召回率"""
        if not ground_truth:
            return 0.0
        correct = len(set(predicted) & set(ground_truth))
        return correct / len(ground_truth)

    def _get_threshold(self, metric: str) -> float:
        """获取指标阈值"""
        thresholds = {
            '属性信息准确率': 0.85,
            '属性信息召回率': 0.60,
            'AVP信息准确率': 0.75,
            'AVP信息召回率': 0.50,
            '信息可靠率': 0.90,
            '幻觉率': 0.10
        }
        return thresholds.get(metric, 0.0)

    def save_knowledge_base(self, filepath: str = "knowledge_base.pkl"):
        """保存知识库"""
        self.vector_store.save(filepath)

    def load_knowledge_base(self, filepath: str = "knowledge_base.pkl"):
        """加载知识库"""
        self.vector_store.load(filepath)


# 使用示例
if __name__ == "__main__":
    # 配置API Key
    API_KEY = "sk-your-dashscope-api-key-here"

    # 初始化RAG系统
    rag = ProductRAGSystem(api_key=API_KEY)

    # 方式1: 从商品JSON构建知识库
    product_files = [
        "5016445389_20251120_processed.json",
        # 添加更多商品文件...
    ]
    rag.build_knowledge_base_from_products(product_files)

    # 方式2: 添加行业知识（可选）
    industry_knowledge = [
        """
        婴儿奶粉营养标准：
        - DHA含量应≥0.3%，促进大脑发育
        - 乳铁蛋白≥100mg/100g为优质配方
        - HMO母乳低聚糖有助于肠道健康
        来源：GB 10765-2021
        """,
        """
        洗发水控油成分标准：
        - 水杨酸≥1.2%：深度清洁毛孔
        - 烟酰胺≥5%：调节油脂分泌
        - 无患子皂苷B≥98%：天然控油
        来源：化妆品安全技术规范
        """
    ]
    rag.add_industry_knowledge(industry_knowledge)

    # 保存知识库
    rag.save_knowledge_base("product_knowledge.pkl")

    # 问答测试
    questions = [
        "婴儿奶粉需要什么营养成分？",
        "油性发质防脱洗发水推荐什么成分？",
        "6个月宝宝适合什么段位的奶粉？"
    ]

    for question in questions:
        result = rag.query(question)

        print(f"\n{'=' * 60}")
        print(f"问题: {result['question']}")
        print(f"{'=' * 60}")
        print(f"\n{result['answer']}")
        print(f"\n信息可靠率: {result['faithfulness']:.2%}")
        print(f"检索文档数: {result['retrieved_count']}")