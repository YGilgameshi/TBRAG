# diagnose.py
# 诊断脚本 - 检查API连接和向量化

import sys
sys.path.append('/mnt/user-data/outputs')

import dashscope
from dashscope import TextEmbedding, Generation

print("="*60)
print("护肤品RAG系统 - 诊断工具")
print("="*60)

# 1. 获取API Key
API_KEY = input("\n请输入你的DashScope API Key: ").strip()

if not API_KEY or API_KEY == "sk-your-dashscope-api-key":
    print("\n❌ 错误：API Key无效！")
    print("\n请按以下步骤获取API Key：")
    print("1. 访问：https://dashscope.console.aliyun.com/")
    print("2. 登录阿里云账号")
    print("3. 创建API Key并复制")
    exit(1)

# 设置API Key
dashscope.api_key = API_KEY

print("\n✅ API Key已设置")

# 2. 测试Embedding API
print("\n" + "="*60)
print("测试1: Embedding API（向量化）")
print("="*60)

test_texts = ["干性皮肤", "保湿补水"]

try:
    response = TextEmbedding.call(
        model='text-embedding-v1',
        input=test_texts
    )
    
    if response.status_code == 200:
        embeddings = [item['embedding'] for item in response.output['embeddings']]
        print(f"\n✅ Embedding成功！")
        print(f"   输入文本数：{len(test_texts)}")
        print(f"   向量维度：{len(embeddings[0])}")
        print(f"   向量示例（前5维）：{embeddings[0][:5]}")
    else:
        print(f"\n❌ Embedding失败！")
        print(f"   状态码：{response.status_code}")
        print(f"   错误信息：{response.message}")
        exit(1)
        
except Exception as e:
    print(f"\n❌ Embedding异常：{e}")
    import traceback
    traceback.print_exc()
    exit(1)

# 3. 测试Generation API
print("\n" + "="*60)
print("测试2: Generation API（文本生成）")
print("="*60)

try:
    response = Generation.call(
        model='qwen-long',
        messages=[{'role': 'user', 'content': '你好，请简单介绍一下自己'}],
        result_format='message',
        temperature=0.1
    )
    
    if response.status_code == 200:
        answer = response.output['choices'][0]['message']['content']
        print(f"\n✅ Generation成功！")
        print(f"   回答：{answer[:100]}...")
    else:
        print(f"\n❌ Generation失败！")
        print(f"   状态码：{response.status_code}")
        print(f"   错误信息：{response.message}")
        exit(1)
        
except Exception as e:
    print(f"\n❌ Generation异常：{e}")
    import traceback
    traceback.print_exc()
    exit(1)

# 4. 测试向量相似度计算
print("\n" + "="*60)
print("测试3: 向量相似度计算")
print("="*60)

import numpy as np

try:
    # 计算余弦相似度
    vec1 = np.array(embeddings[0])
    vec2 = np.array(embeddings[1])
    
    vec1_norm = vec1 / np.linalg.norm(vec1)
    vec2_norm = vec2 / np.linalg.norm(vec2)
    
    similarity = np.dot(vec1_norm, vec2_norm)
    
    print(f"\n✅ 相似度计算成功！")
    print(f"   文本1：{test_texts[0]}")
    print(f"   文本2：{test_texts[1]}")
    print(f"   余弦相似度：{similarity:.4f}")
    
except Exception as e:
    print(f"\n❌ 相似度计算异常：{e}")
    exit(1)

# 5. 测试完整流程
print("\n" + "="*60)
print("测试4: 完整RAG流程")
print("="*60)

from rag_system import ProductRAGSystem

try:
    # 初始化
    rag = ProductRAGSystem(api_key=API_KEY)
    
    # 添加测试知识
    test_knowledge = [
        "干性皮肤需要深层保湿，推荐使用玻尿酸和神经酰胺成分。",
        "油性皮肤需要控油，推荐使用烟酰胺和水杨酸成分。"
    ]
    
    print("\n添加测试知识...")
    rag.add_industry_knowledge(test_knowledge, source="测试")
    
    # 测试检索
    print("\n测试检索...")
    query = "干性皮肤怎么护理？"
    results = rag.vector_store.similarity_search(query, k=2)
    
    if results:
        print(f"\n✅ 检索成功！")
        print(f"   查询：{query}")
        print(f"   检索结果数：{len(results)}")
        for i, result in enumerate(results, 1):
            print(f"\n   结果{i}：")
            print(f"   内容：{result['content'][:50]}...")
            print(f"   相似度：{result['score']:.4f}")
    else:
        print(f"\n❌ 检索失败！没有找到结果")
        exit(1)
    
    # 测试问答
    print("\n测试问答...")
    answer_result = rag.query(query)
    
    if answer_result.get('answer'):
        print(f"\n✅ 问答成功！")
        print(f"   问题：{query}")
        print(f"   回答：{answer_result['answer'][:100]}...")
        print(f"   信息可靠率：{answer_result.get('faithfulness', 0):.1%}")
    else:
        print(f"\n❌ 问答失败！")
        exit(1)
        
except Exception as e:
    print(f"\n❌ RAG流程异常：{e}")
    import traceback
    traceback.print_exc()
    exit(1)

# 诊断完成
print("\n" + "="*60)
print("✅ 所有测试通过！系统正常")
print("="*60)
print("\n你的API Key可以正常使用，RAG系统已就绪！")
print("\n下一步：运行 python quick_test.py 或 python test_skincare_rag.py")
