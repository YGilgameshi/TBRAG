#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一知识采集器
整合PubMed、Wikipedia、本地Wikidata RDF等所有数据源
"""

import json
import time
import re
import requests
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from xml.etree import ElementTree as ET
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ==================== 配置类 ====================

class KnowledgeConfig:
    """知识采集配置"""
    
    def __init__(self):
        # PubMed配置
        self.pubmed_email = "your_email@example.com"
        self.pubmed_api_key = "06ba8c6a4fdf967a2e43477d61669cf0f709"
        
        # 本地化学数据配置（优先使用JSON，更简单可靠）
        self.local_chemicals_json = "wikidata_chemicals.json"  # JSON格式（推荐）
        self.local_rdf_file = "sparql.rdf"  # RDF格式（备选）
        
        # API限流配置
        self.pubmed_delay = 0.11  # 有API Key: 10次/秒
        self.wikipedia_delay = 0.5  # 礼貌性延迟
        
        # 搜索配置
        self.max_pubmed_results = 5
        self.max_wikipedia_results = 3


# ==================== PubMed采集器 ====================

class PubMedCollector:
    """PubMed文献采集器"""
    
    def __init__(self, config: KnowledgeConfig):
        self.base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        self.email = config.pubmed_email
        self.api_key = config.pubmed_api_key
        self.delay = config.pubmed_delay
        
    def search_articles(self, query: str, max_results: int = 5) -> List[str]:
        """搜索文献并返回PMID列表"""
        url = f"{self.base_url}esearch.fcgi"
        
        params = {
            "db": "pubmed",
            "term": query,
            "retmax": max_results,
            "retmode": "json",
            "email": self.email
        }
        
        if self.api_key:
            params["api_key"] = self.api_key
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            pmids = data.get("esearchresult", {}).get("idlist", [])
            
            time.sleep(self.delay)
            return pmids
            
        except Exception as e:
            logger.error(f"PubMed搜索失败: {e}")
            return []
    
    def fetch_article_details(self, pmids: List[str]) -> List[Dict]:
        """获取文献详细信息"""
        if not pmids:
            return []
        
        url = f"{self.base_url}efetch.fcgi"
        
        pmid_str = ",".join(pmids[:200])  # 限制最多200个
        
        params = {
            "db": "pubmed",
            "id": pmid_str,
            "retmode": "xml",
            "email": self.email
        }
        
        if self.api_key:
            params["api_key"] = self.api_key
        
        try:
            response = requests.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            articles = self._parse_pubmed_xml(response.text)
            time.sleep(self.delay)
            
            return articles
            
        except Exception as e:
            logger.error(f"获取文献详情失败: {e}")
            return []
    
    def _parse_pubmed_xml(self, xml_text: str) -> List[Dict]:
        """解析PubMed返回的XML"""
        articles = []
        
        try:
            root = ET.fromstring(xml_text)
            
            for article in root.findall(".//PubmedArticle"):
                try:
                    pmid_elem = article.find(".//PMID")
                    pmid = pmid_elem.text if pmid_elem is not None else ""
                    
                    title_elem = article.find(".//ArticleTitle")
                    title = title_elem.text if title_elem is not None else ""
                    
                    abstract_texts = article.findall(".//AbstractText")
                    abstract = " ".join([a.text for a in abstract_texts if a.text])
                    
                    year_elem = article.find(".//PubDate/Year")
                    year = year_elem.text if year_elem is not None else ""
                    
                    journal_elem = article.find(".//Journal/Title")
                    journal = journal_elem.text if journal_elem is not None else ""
                    
                    articles.append({
                        "pmid": pmid,
                        "title": title,
                        "abstract": abstract,
                        "year": year,
                        "journal": journal,
                        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                        "fetched_at": datetime.now().isoformat()
                    })
                    
                except Exception as e:
                    logger.warning(f"解析单篇文献失败: {e}")
                    continue
            
        except Exception as e:
            logger.error(f"解析XML失败: {e}")
        
        return articles
    
    def search_and_fetch(self, query: str, max_results: int = 5) -> List[Dict]:
        """一站式搜索并获取文献"""
        pmids = self.search_articles(query, max_results)
        articles = self.fetch_article_details(pmids)
        return articles


# ==================== Wikipedia采集器 ====================

class WikipediaCollector:
    """Wikipedia API采集器"""
    
    def __init__(self, config: KnowledgeConfig, language: str = "en"):
        self.language = language
        self.base_url = f"https://{language}.wikipedia.org/w/api.php"
        self.delay = config.wikipedia_delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'SkinCareKnowledgeBot/1.0 (Educational Research)'
        })
    
    def get_page_content(self, title: str) -> Optional[Dict]:
        """获取页面内容"""
        params = {
            "action": "query",
            "titles": title,
            "prop": "extracts|info",
            "exintro": True,
            "explaintext": True,
            "inprop": "url",
            "format": "json"
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            pages = data.get("query", {}).get("pages", {})
            
            if pages:
                page = list(pages.values())[0]
                
                if "missing" not in page:
                    return {
                        "title": page.get("title", ""),
                        "extract": page.get("extract", ""),
                        "url": page.get("fullurl", ""),
                        "page_id": page.get("pageid", ""),
                        "fetched_at": datetime.now().isoformat()
                    }
            
            return None
            
        except Exception as e:
            logger.error(f"获取Wikipedia页面失败 ({title}): {e}")
            return None
    
    def search_pages(self, keyword: str, max_results: int = 3) -> List[Dict]:
        """搜索相关页面"""
        params = {
            "action": "query",
            "list": "search",
            "srsearch": keyword,
            "srlimit": max_results,
            "format": "json"
        }
        
        try:
            response = self.session.get(self.base_url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            search_results = data.get("query", {}).get("search", [])
            
            pages = []
            for result in search_results:
                title = result["title"]
                page = self.get_page_content(title)
                if page:
                    pages.append(page)
                time.sleep(self.delay)
            
            return pages
            
        except Exception as e:
            logger.error(f"Wikipedia搜索失败 ({keyword}): {e}")
            return []


# ==================== 本地化学数据解析器（支持JSON和RDF） ====================

class LocalChemicalDataParser:
    """本地化学数据解析器 - 支持JSON和RDF格式"""
    
    def __init__(self, config: KnowledgeConfig):
        self.json_file = config.local_chemicals_json
        self.rdf_file = config.local_rdf_file
        self.data = None
        self.data_format = None
        self.enabled = False
        self._load_data()
    
    def _load_data(self):
        """加载化学数据（优先JSON，备选RDF）"""
        import os
        
        # 优先尝试加载JSON
        if os.path.exists(self.json_file):
            try:
                with open(self.json_file, 'r', encoding='utf-8') as f:
                    self.data = json.load(f)
                self.data_format = 'json'
                self.enabled = True
                logger.info(f"✓ 化学数据加载成功（JSON格式）: {self.json_file}")
                logger.info(f"  包含 {len(self.data.get('chemicals', {}))} 个化学物质")
                return
            except Exception as e:
                logger.warning(f"JSON文件加载失败: {e}")
        
        # 备选：尝试加载RDF
        if os.path.exists(self.rdf_file):
            try:
                tree = ET.parse(self.rdf_file)
                self.data = tree.getroot()
                self.data_format = 'rdf_xml'
                self.enabled = True
                logger.info(f"✓ 化学数据加载成功（RDF/XML格式）: {self.rdf_file}")
                return
            except ET.ParseError:
                # 尝试作为文本处理
                try:
                    with open(self.rdf_file, 'r', encoding='utf-8') as f:
                        self.data = f.read()
                    self.data_format = 'rdf_text'
                    self.enabled = True
                    logger.info(f"✓ 化学数据加载成功（RDF/文本格式）: {self.rdf_file}")
                    return
                except Exception as e:
                    logger.warning(f"RDF文件加载失败: {e}")
        
        logger.warning("未找到本地化学数据文件，跳过本地数据功能")
        logger.warning("建议: 使用 wikidata_chemicals.json (更简单可靠)")
    
    def search_chemical(self, chemical_name: str) -> Optional[Dict]:
        """根据化学名称搜索"""
        if not self.enabled or not self.data:
            return None
        
        # JSON格式
        if self.data_format == 'json':
            return self._search_in_json(chemical_name)
        # RDF格式
        elif self.data_format == 'rdf_xml':
            return self._search_in_rdf_xml(chemical_name)
        elif self.data_format == 'rdf_text':
            return self._search_in_rdf_text(chemical_name)
        
        return None
    
    def _search_in_json(self, chemical_name: str) -> Optional[Dict]:
        """在JSON中搜索（最简单）"""
        chemicals = self.data.get('chemicals', {})
        
        # 直接匹配英文名
        if chemical_name in chemicals:
            chem_data = chemicals[chemical_name]
            return {
                "name": chemical_name,
                "name_zh": chem_data.get("name_zh", ""),
                "cas_number": chem_data.get("cas_number", ""),
                "molecular_formula": chem_data.get("molecular_formula", ""),
                "smiles": chem_data.get("smiles", ""),
                "wikidata_id": chem_data.get("wikidata_id", ""),
                "source": "local_json"
            }
        
        # 尝试中文名匹配
        for eng_name, chem_data in chemicals.items():
            if chem_data.get("name_zh") == chemical_name:
                return {
                    "name": chemical_name,
                    "name_en": eng_name,
                    "cas_number": chem_data.get("cas_number", ""),
                    "molecular_formula": chem_data.get("molecular_formula", ""),
                    "smiles": chem_data.get("smiles", ""),
                    "wikidata_id": chem_data.get("wikidata_id", ""),
                    "source": "local_json"
                }
        
        # 模糊匹配
        search_lower = chemical_name.lower()
        for eng_name, chem_data in chemicals.items():
            if search_lower in eng_name.lower():
                return {
                    "name": chemical_name,
                    "name_en": eng_name,
                    "cas_number": chem_data.get("cas_number", ""),
                    "molecular_formula": chem_data.get("molecular_formula", ""),
                    "smiles": chem_data.get("smiles", ""),
                    "wikidata_id": chem_data.get("wikidata_id", ""),
                    "source": "local_json"
                }
        
        return None
    
    def _search_in_rdf_xml(self, chemical_name: str) -> Optional[Dict]:
        """在XML格式的RDF中搜索"""
        result = {
            "name": chemical_name,
            "cas_number": "",
            "molecular_formula": "",
            "smiles": "",
            "source": "local_rdf"
        }
        
        namespaces = {
            'rdf': 'http://www.w3.org/1999/02/22-rdf-syntax-ns#',
            'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
            'wdt': 'http://www.wikidata.org/prop/direct/',
        }
        
        try:
            for desc in self.data.findall('.//rdf:Description', namespaces):
                labels = desc.findall('.//rdfs:label', namespaces)
                
                for label in labels:
                    if label.text and chemical_name.lower() in label.text.lower():
                        cas = desc.find('.//wdt:P231', namespaces)
                        if cas is not None and cas.text:
                            result['cas_number'] = cas.text
                        
                        formula = desc.find('.//wdt:P274', namespaces)
                        if formula is not None and formula.text:
                            result['molecular_formula'] = formula.text
                        
                        smiles = desc.find('.//wdt:P233', namespaces)
                        if smiles is not None and smiles.text:
                            result['smiles'] = smiles.text
                        
                        if result['cas_number'] or result['molecular_formula']:
                            return result
        
        except Exception as e:
            logger.warning(f"RDF/XML搜索出错: {e}")
        
        return None if not (result['cas_number'] or result['molecular_formula']) else result
    
    def _search_in_rdf_text(self, chemical_name: str) -> Optional[Dict]:
        """在文本格式的RDF中搜索"""
        result = {
            "name": chemical_name,
            "cas_number": "",
            "molecular_formula": "",
            "smiles": "",
            "source": "local_rdf"
        }
        
        try:
            lines = self.data.split('\n')
            
            entity_uri = None
            for line in lines:
                if chemical_name.lower() in line.lower() and 'rdfs:label' in line:
                    match = re.search(r'<(wd:Q\d+)>', line)
                    if match:
                        entity_uri = match.group(1)
                        break
            
            if entity_uri:
                for line in lines:
                    if entity_uri in line:
                        if 'wdt:P231' in line:
                            cas_match = re.search(r'"([0-9-]+)"', line)
                            if cas_match:
                                result['cas_number'] = cas_match.group(1)
                        
                        if 'wdt:P274' in line:
                            formula_match = re.search(r'"([A-Z0-9]+)"', line)
                            if formula_match:
                                result['molecular_formula'] = formula_match.group(1)
                        
                        if 'wdt:P233' in line:
                            smiles_match = re.search(r'"([^"]+)"', line)
                            if smiles_match:
                                result['smiles'] = smiles_match.group(1)
        
        except Exception as e:
            logger.warning(f"RDF/文本搜索出错: {e}")
        
        return None if not (result['cas_number'] or result['molecular_formula']) else result


# ==================== 统一知识采集器 ====================

class UnifiedKnowledgeCollector:
    """
    统一知识采集器 - 整合所有数据源
    
    优先级：
    1. 本地RDF（最快，最稳定）
    2. PubMed（核心功能）
    3. Wikipedia（补充信息）
    """
    
    def __init__(self, config: Optional[KnowledgeConfig] = None):
        """
        初始化统一采集器
        
        Args:
            config: 配置对象，如果不提供则使用默认配置
        """
        self.config = config or KnowledgeConfig()
        
        # 初始化各个采集器
        self.pubmed = PubMedCollector(self.config)
        self.wikipedia = WikipediaCollector(self.config)
        self.local_chemical = LocalChemicalDataParser(self.config)  # 更新为新名称
        
        logger.info("统一知识采集器初始化完成")
        logger.info(f"  PubMed API Key: {'已配置' if self.config.pubmed_api_key else '未配置'}")
        logger.info(f"  本地化学数据: {'已加载 (' + self.local_chemical.data_format + ')' if self.local_chemical.enabled else '未加载'}")
    
    def collect_ingredient_full(
        self, 
        ingredient_name_en: str,
        ingredient_name_zh: str = "",
        include_pubmed: bool = True,
        include_wikipedia: bool = True,
        include_local_rdf: bool = True
    ) -> Dict:
        """
        全面采集单个成分的所有知识
        
        Args:
            ingredient_name_en: 成分英文名
            ingredient_name_zh: 成分中文名（可选）
            include_pubmed: 是否包含PubMed文献
            include_wikipedia: 是否包含Wikipedia信息
            include_local_rdf: 是否包含本地RDF数据
            
        Returns:
            整合的知识字典
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"采集成分: {ingredient_name_zh or ingredient_name_en}")
        logger.info(f"{'='*60}")
        
        knowledge = {
            "name_en": ingredient_name_en,
            "name_zh": ingredient_name_zh,
            "collected_at": datetime.now().isoformat(),
            "sources": {}
        }
        
        # 1. 本地化学数据（最快，优先）
        if include_local_rdf and self.local_chemical.enabled:
            logger.info(f"1. 从本地化学数据获取属性（{self.local_chemical.data_format}）...")
            chem_data = self.local_chemical.search_chemical(ingredient_name_en)
            
            if chem_data:
                knowledge["sources"]["local_chemical"] = chem_data
                knowledge["cas_number"] = chem_data.get("cas_number", "")
                knowledge["molecular_formula"] = chem_data.get("molecular_formula", "")
                knowledge["smiles"] = chem_data.get("smiles", "")
                logger.info(f"  ✓ CAS号: {chem_data.get('cas_number', 'N/A')}")
                logger.info(f"  ✓ 分子式: {chem_data.get('molecular_formula', 'N/A')}")
            else:
                logger.info("  ✗ 本地数据中未找到")
            
            time.sleep(0.1)
        
        # 2. Wikipedia基础信息
        if include_wikipedia:
            logger.info("2. 从Wikipedia获取基础信息...")
            wiki_page = self.wikipedia.get_page_content(ingredient_name_en)
            
            if wiki_page:
                knowledge["sources"]["wikipedia"] = wiki_page
                knowledge["description"] = wiki_page.get("extract", "")[:500]
                logger.info(f"  ✓ 获取成功")
            else:
                logger.info("  ✗ 未找到页面")
            
            time.sleep(self.config.wikipedia_delay)
        
        # 3. PubMed研究文献
        if include_pubmed:
            logger.info("3. 从PubMed获取研究文献...")
            search_query = f"{ingredient_name_en} skin care efficacy"
            articles = self.pubmed.search_and_fetch(
                search_query, 
                max_results=self.config.max_pubmed_results
            )
            
            if articles:
                knowledge["sources"]["pubmed"] = articles
                knowledge["research_count"] = len(articles)
                knowledge["research_evidence"] = [a["url"] for a in articles]
                logger.info(f"  ✓ 找到 {len(articles)} 篇文献")
            else:
                logger.info("  ✗ 未找到文献")
        
        logger.info(f"{'='*60}\n")
        
        return knowledge
    
    def enrich_knowledge_base(
        self,
        knowledge_base_file: str,
        output_file: str,
        include_pubmed: bool = True,
        include_wikipedia: bool = False,  # Wikipedia较慢，默认关闭
        include_local_rdf: bool = True
    ):
        """
        批量增强整个知识库
        
        Args:
            knowledge_base_file: 输入的知识库JSON文件
            output_file: 输出文件路径
            include_pubmed: 是否添加PubMed研究
            include_wikipedia: 是否添加Wikipedia信息
            include_local_rdf: 是否添加本地RDF数据
        """
        logger.info("\n" + "="*70)
        logger.info("批量增强知识库")
        logger.info("="*70)
        
        # 加载知识库
        with open(knowledge_base_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        logger.info(f"\n加载了 {len(data['ingredients'])} 个成分")
        logger.info(f"启用: PubMed={include_pubmed}, Wikipedia={include_wikipedia}, LocalRDF={include_local_rdf}")
        
        # 逐个增强
        enhanced_ingredients = []
        
        for idx, ingredient in enumerate(data['ingredients'], 1):
            logger.info(f"\n进度: {idx}/{len(data['ingredients'])}")
            
            try:
                # 采集新数据
                new_data = self.collect_ingredient_full(
                    ingredient_name_en=ingredient.get('name_en', ''),
                    ingredient_name_zh=ingredient.get('name_zh', ''),
                    include_pubmed=include_pubmed,
                    include_wikipedia=include_wikipedia,
                    include_local_rdf=include_local_rdf
                )
                
                # 合并到原数据
                if include_local_rdf and new_data.get('cas_number'):
                    if not ingredient.get('cas_number'):
                        ingredient['cas_number'] = new_data['cas_number']
                    
                    if 'local_chemical' in new_data.get('sources', {}):
                        ingredient['local_chemical_data'] = new_data['sources']['local_chemical']
                
                if include_wikipedia and 'wikipedia' in new_data.get('sources', {}):
                    ingredient['wikipedia'] = new_data['sources']['wikipedia']
                
                if include_pubmed and 'pubmed' in new_data.get('sources', {}):
                    ingredient['pubmed_research'] = new_data['sources']['pubmed']
                    ingredient['research_evidence_enhanced'] = new_data.get('research_evidence', [])
                
                ingredient['last_enhanced'] = datetime.now().isoformat()
                
                enhanced_ingredients.append(ingredient)
                
                # 增量保存
                temp_data = data.copy()
                temp_data['ingredients'] = enhanced_ingredients
                temp_data['metadata']['last_updated'] = datetime.now().isoformat()
                temp_data['metadata']['enhanced_count'] = len(enhanced_ingredients)
                
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(temp_data, f, ensure_ascii=False, indent=2)
                
                logger.info(f"✓ {ingredient['name_zh']} 增强完成")
                
                # 礼貌性延迟
                if include_pubmed or include_wikipedia:
                    time.sleep(2)
                
            except Exception as e:
                logger.error(f"✗ 增强失败: {e}")
                enhanced_ingredients.append(ingredient)
                continue
        
        # 最终统计
        logger.info("\n" + "="*70)
        logger.info("增强完成！")
        logger.info("="*70)
        
        rdf_count = sum(1 for ing in enhanced_ingredients if 'local_chemical_data' in ing)
        wiki_count = sum(1 for ing in enhanced_ingredients if 'wikipedia' in ing)
        pubmed_count = sum(1 for ing in enhanced_ingredients if 'pubmed_research' in ing)
        
        logger.info(f"\n统计:")
        logger.info(f"  总成分数: {len(enhanced_ingredients)}")
        if include_local_rdf:
            logger.info(f"  已添加化学数据: {rdf_count}/{len(enhanced_ingredients)}")
        if include_wikipedia:
            logger.info(f"  已添加Wikipedia: {wiki_count}/{len(enhanced_ingredients)}")
        if include_pubmed:
            logger.info(f"  已添加PubMed: {pubmed_count}/{len(enhanced_ingredients)}")
        
        logger.info(f"\n输出文件: {output_file}\n")


# ==================== 使用示例 ====================

def example_usage():
    """使用示例"""
    
    # 示例1: 使用默认配置
    print("\n=== 示例1: 使用默认配置 ===")
    
    collector = UnifiedKnowledgeCollector()
    
    # 采集单个成分
    knowledge = collector.collect_ingredient_full(
        ingredient_name_en="Hyaluronic acid",
        ingredient_name_zh="透明质酸"
    )
    
    print(json.dumps(knowledge, ensure_ascii=False, indent=2))
    
    # 示例2: 自定义配置
    print("\n\n=== 示例2: 自定义配置 ===")
    
    config = KnowledgeConfig()
    config.pubmed_email = "your_email@example.com"  # 修改为你的邮箱
    config.max_pubmed_results = 3  # 减少文献数量
    
    collector = UnifiedKnowledgeCollector(config)
    
    # 只使用本地RDF和PubMed，跳过Wikipedia
    knowledge = collector.collect_ingredient_full(
        ingredient_name_en="Niacinamide",
        ingredient_name_zh="烟酰胺",
        include_wikipedia=False  # 跳过Wikipedia
    )
    
    # 示例3: 批量增强知识库
    print("\n\n=== 示例3: 批量增强知识库 ===")
    
    collector.enrich_knowledge_base(
        knowledge_base_file="core_28_ingredients_knowledge_base.json",
        output_file="fully_enhanced_knowledge_base.json",
        include_pubmed=True,
        include_wikipedia=False,  # 跳过Wikipedia加快速度
        include_local_rdf=True
    )


if __name__ == "__main__":
    example_usage()
