# wikipedia_knowledge_collector.py
# 维基百科知识采集工具 - 用于RAG知识库构建

import requests
import json
from pathlib import Path
from typing import List, Dict, Any
import time
from urllib.parse import quote


class WikipediaCollector:
    """维基百科知识采集器"""
    
    def __init__(self, language='zh'):
        """
        初始化采集器
        
        Args:
            language: 语言代码，'zh'=中文, 'en'=英文
        """
        self.language = language
        self.base_url = f"https://{language}.wikipedia.org/w/api.php"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'RAG-Knowledge-Collector/1.0 (Educational Purpose)'
        })
        print(f"✅ 维基百科采集器初始化完成 (语言: {language})")
    
    def search_articles(self, keyword: str, limit: int = 10) -> List[Dict]:
        """
        搜索相关词条
        
        Args:
            keyword: 搜索关键词
            limit: 返回结果数量
            
        Returns:
            词条列表 [{'title': '标题', 'pageid': ID}, ...]
        """
        print(f"\n🔍 搜索关键词: {keyword}")
        
        params = {
            'action': 'query',
            'list': 'search',
            'srsearch': keyword,
            'srlimit': limit,
            'format': 'json',
            'utf8': 1
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            results = []
            if 'query' in data and 'search' in data['query']:
                for item in data['query']['search']:
                    results.append({
                        'title': item['title'],
                        'pageid': item['pageid']
                    })
                print(f"  ✓ 找到 {len(results)} 个相关词条")
            else:
                print("  ⚠️  未找到相关词条")
            
            return results
        
        except Exception as e:
            print(f"  ✗ 搜索失败: {e}")
            return []
    
    def get_article_content(self, title: str, simplified: bool = True) -> Dict[str, Any]:
        """
        获取词条完整内容
        
        Args:
            title: 词条标题
            simplified: 是否只获取简化版（摘要+部分章节）
            
        Returns:
            词条内容字典
        """
        print(f"\n📄 获取词条: {title}")
        
        if simplified:
            return self._get_simplified_content(title)
        else:
            return self._get_full_content(title)
    
    def _get_simplified_content(self, title: str) -> Dict[str, Any]:
        """获取简化版内容（摘要+关键章节）"""
        
        # 获取摘要
        params = {
            'action': 'query',
            'prop': 'extracts',
            'titles': title,
            'exintro': True,  # 只获取介绍部分
            'explaintext': True,  # 纯文本，无HTML
            'format': 'json',
            'utf8': 1
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            data = response.json()
            
            pages = data.get('query', {}).get('pages', {})
            page = list(pages.values())[0]
            
            if 'extract' not in page:
                print("  ⚠️  词条不存在或无法访问")
                return {}
            
            result = {
                'title': page.get('title', title),
                'pageid': page.get('pageid'),
                'summary': page.get('extract', '').strip(),
                'url': f"https://{self.language}.wikipedia.org/wiki/{quote(title)}",
                'language': self.language,
                'content_type': 'simplified'
            }
            
            print(f"  ✓ 获取成功 (摘要长度: {len(result['summary'])}字)")
            return result
        
        except Exception as e:
            print(f"  ✗ 获取失败: {e}")
            return {}
    
    def _get_full_content(self, title: str) -> Dict[str, Any]:
        """获取完整内容"""
        
        params = {
            'action': 'query',
            'prop': 'extracts',
            'titles': title,
            'explaintext': True,
            'format': 'json',
            'utf8': 1
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            data = response.json()
            
            pages = data.get('query', {}).get('pages', {})
            page = list(pages.values())[0]
            
            if 'extract' not in page:
                return {}
            
            result = {
                'title': page.get('title', title),
                'pageid': page.get('pageid'),
                'full_text': page.get('extract', '').strip(),
                'url': f"https://{self.language}.wikipedia.org/wiki/{quote(title)}",
                'language': self.language,
                'content_type': 'full'
            }
            
            print(f"  ✓ 获取成功 (全文长度: {len(result['full_text'])}字)")
            return result
        
        except Exception as e:
            print(f"  ✗ 获取失败: {e}")
            return {}
    
    def get_infobox(self, title: str) -> Dict[str, Any]:
        """
        获取信息框数据（右侧的结构化信息）
        
        Args:
            title: 词条标题
            
        Returns:
            信息框数据字典
        """
        print(f"\n📊 获取信息框: {title}")
        
        params = {
            'action': 'query',
            'prop': 'revisions',
            'titles': title,
            'rvprop': 'content',
            'format': 'json',
            'utf8': 1
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            data = response.json()
            
            pages = data.get('query', {}).get('pages', {})
            page = list(pages.values())[0]
            
            if 'revisions' not in page:
                print("  ⚠️  无法获取页面源代码")
                return {}
            
            # 解析维基文本中的infobox（简化版）
            wikitext = page['revisions'][0]['*']
            infobox_data = self._parse_infobox(wikitext)
            
            if infobox_data:
                print(f"  ✓ 解析到 {len(infobox_data)} 个信息字段")
            else:
                print("  ⚠️  未找到信息框")
            
            return infobox_data
        
        except Exception as e:
            print(f"  ✗ 获取失败: {e}")
            return {}
    
    def _parse_infobox(self, wikitext: str) -> Dict[str, str]:
        """简单解析infobox（提取key-value对）"""
        import re
        
        infobox_data = {}
        
        # 查找infobox模板
        infobox_match = re.search(r'\{\{Infobox(.*?)\n\}\}', wikitext, re.DOTALL | re.IGNORECASE)
        if not infobox_match:
            return {}
        
        infobox_content = infobox_match.group(1)
        
        # 提取字段（简化版，可能不完美）
        lines = infobox_content.split('\n')
        for line in lines:
            if '=' in line:
                parts = line.split('=', 1)
                if len(parts) == 2:
                    key = parts[0].strip().strip('|')
                    value = parts[1].strip()
                    # 清理维基标记
                    value = re.sub(r'\[\[.*?\|(.*?)\]\]', r'\1', value)  # [[链接|显示]]
                    value = re.sub(r'\[\[(.*?)\]\]', r'\1', value)  # [[链接]]
                    value = re.sub(r"'{2,}", '', value)  # 去掉粗体/斜体标记
                    if key and value:
                        infobox_data[key] = value
        
        return infobox_data
    
    def collect_category_knowledge(self, keywords: List[str], 
                                   articles_per_keyword: int = 5,
                                   simplified: bool = True) -> List[Dict]:
        """
        批量采集某品类的知识
        
        Args:
            keywords: 关键词列表，如 ["婴儿奶粉", "奶粉营养", "DHA"]
            articles_per_keyword: 每个关键词获取的词条数
            simplified: 是否使用简化模式
            
        Returns:
            知识列表
        """
        print(f"\n{'=' * 60}")
        print(f"开始批量采集 (关键词数: {len(keywords)})")
        print(f"{'=' * 60}")
        
        all_knowledge = []
        processed_titles = set()  # 去重
        
        for i, keyword in enumerate(keywords, 1):
            print(f"\n[{i}/{len(keywords)}] 处理关键词: {keyword}")
            
            # 搜索相关词条
            search_results = self.search_articles(keyword, limit=articles_per_keyword)
            
            for article in search_results:
                title = article['title']
                
                # 去重
                if title in processed_titles:
                    print(f"  ⊗ 跳过重复: {title}")
                    continue
                
                # 获取内容
                content = self.get_article_content(title, simplified=simplified)
                
                if content:
                    content['keyword'] = keyword  # 标记来源关键词
                    all_knowledge.append(content)
                    processed_titles.add(title)
                
                # 礼貌延时
                time.sleep(0.5)
            
            # 关键词间延时
            time.sleep(1)
        
        print(f"\n{'=' * 60}")
        print(f"✅ 采集完成！共获取 {len(all_knowledge)} 个词条")
        print(f"{'=' * 60}")
        
        return all_knowledge
    
    def save_knowledge(self, knowledge_list: List[Dict], output_file: str):
        """保存采集的知识到JSON文件"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(knowledge_list, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 知识已保存到: {output_path}")
        print(f"   词条数: {len(knowledge_list)}")
        print(f"   文件大小: {output_path.stat().st_size / 1024:.1f} KB")
    
    def format_for_rag(self, knowledge_list: List[Dict]) -> List[str]:
        """
        将采集的知识格式化为RAG系统可用的文本
        
        Returns:
            格式化后的文本列表
        """
        formatted_texts = []
        
        for item in knowledge_list:
            if item.get('content_type') == 'simplified':
                text = f"""
【词条】{item['title']}

【摘要】
{item['summary']}

【来源】维基百科
【链接】{item['url']}
""".strip()
            else:
                text = f"""
【词条】{item['title']}

【内容】
{item.get('full_text', item.get('summary', ''))}

【来源】维基百科
【链接】{item['url']}
""".strip()
            
            formatted_texts.append(text)
        
        return formatted_texts


# 预设的品类关键词模板
CATEGORY_KEYWORDS = {
    "婴儿奶粉": [
        "婴儿奶粉", "婴幼儿配方奶粉", "母乳", 
        "DHA", "乳铁蛋白", "益生元", "HMO",
        "奶粉分段", "婴儿营养"
    ],
    
    "洗发水": [
        "洗发水", "洗发露", "头发护理",
        "头皮健康", "控油", "去屑", "防脱发",
        "水杨酸", "烟酰胺", "氨基酸表活"
    ],
    
    "护肤品": [
        "护肤品", "面霜", "精华液", "化妆品",
        "保湿", "抗衰老", "美白", "防晒",
        "玻尿酸", "烟酰胺", "维生素C"
    ],
    
    "保健品": [
        "保健品", "膳食补充剂", "维生素",
        "钙片", "鱼油", "蛋白粉", "益生菌"
    ]
}


# 使用示例
if __name__ == "__main__":
    # 初始化采集器（中文维基）
    collector = WikipediaCollector(language='zh')
    
    # 示例1: 搜索词条
    print("\n" + "=" * 60)
    print("示例1: 搜索词条")
    print("=" * 60)
    results = collector.search_articles("婴儿奶粉", limit=5)
    for r in results:
        print(f"  - {r['title']} (ID: {r['pageid']})")
    
    # 示例2: 获取单个词条
    print("\n" + "=" * 60)
    print("示例2: 获取单个词条")
    print("=" * 60)
    if results:
        content = collector.get_article_content(results[0]['title'])
        if content:
            print(f"\n标题: {content['title']}")
            print(f"摘要: {content['summary'][:200]}...")
    
    # 示例3: 批量采集某品类知识
    print("\n" + "=" * 60)
    print("示例3: 批量采集 - 婴儿奶粉知识")
    print("=" * 60)
    
    # 选择品类
    category = "婴儿奶粉"
    keywords = CATEGORY_KEYWORDS[category]
    
    # 采集（每个关键词获取3个词条）
    knowledge = collector.collect_category_knowledge(
        keywords=keywords[:3],  # 先测试前3个关键词
        articles_per_keyword=3,
        simplified=True
    )
    
    # 保存原始数据
    collector.save_knowledge(knowledge, f"knowledge/{category}_wikipedia.json")
    
    # 格式化为RAG格式
    rag_texts = collector.format_for_rag(knowledge)
    
    # 保存RAG格式
    output_rag = {
        "category": category,
        "source": "wikipedia",
        "count": len(rag_texts),
        "texts": rag_texts
    }
    
    with open(f"knowledge/{category}_rag_format.json", 'w', encoding='utf-8') as f:
        json.dump(output_rag, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ RAG格式数据已保存")
    print(f"   预览第一条:")
    print(f"   {rag_texts[0][:200]}...")
