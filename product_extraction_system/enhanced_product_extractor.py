"""
增强版商品特征提取器
功能：
1. OCR识别详情图
2. 提取完整成分列表
3. 匹配核心知识库（28个成分）
4. 提取结构化卖点
5. 质量评估
"""

import os
os.environ['FLAGS_use_mkldnn'] = '0'
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'

import json
import requests
from pathlib import Path
from paddleocr import PaddleOCR
import dashscope
from dashscope import Generation
from tqdm import tqdm
import time
from typing import List, Dict, Any, Tuple


class EnhancedProductExtractor:
    def __init__(self, dashscope_api_key: str, core_knowledge_path: str):
        """初始化提取器
        
        Args:
            dashscope_api_key: 阿里云API密钥
            core_knowledge_path: 核心知识库JSON路径
        """
        print("=" * 60)
        print("初始化增强版商品提取器...")
        print("=" * 60)
        
        # 初始化OCR
        print("\n[1/3] 初始化PaddleOCR...")
        self.ocr = PaddleOCR(lang='ch', use_gpu=False)
        print("✓ OCR初始化完成")
        
        # 初始化LLM
        print("\n[2/3] 初始化Qwen-Long...")
        dashscope.api_key = dashscope_api_key
        self.model = "qwen-long-2025-01-25"
        print("✓ LLM初始化完成")
        
        # 加载核心知识库
        print("\n[3/3] 加载核心知识库...")
        with open(core_knowledge_path, 'r', encoding='utf-8') as f:
            self.core_knowledge = json.load(f)
        
        # 构建别名映射表
        self.alias_map = self._build_alias_map()
        print(f"✓ 核心知识库加载完成: {len(self.core_knowledge['ingredients'])}个成分")
        print(f"✓ 别名映射表构建完成: {len(self.alias_map)}个别名")
        
        print("\n" + "=" * 60)
        print("初始化完成！")
        print("=" * 60 + "\n")
    
    def _build_alias_map(self) -> Dict[str, str]:
        """构建成分别名到ingredient_id的映射表"""
        alias_map = {}
        
        for ing in self.core_knowledge['ingredients']:
            ing_id = ing['ingredient_id']
            
            # 中文名
            alias_map[ing['name_zh']] = ing_id
            
            # 英文名
            alias_map[ing['name_en'].lower()] = ing_id
            
            # INCI名称（可能有多个，用/分隔）
            inci_names = ing['inci_name'].split(' / ')
            for inci in inci_names:
                alias_map[inci.strip().lower()] = ing_id
            
            # 常见变体
            if 'derivatives' in ing:
                for derivative in ing['derivatives']:
                    alias_map[derivative.lower()] = ing_id
        
        return alias_map
    
    # ==================== 图片下载 ====================
    
    def download_images(self, image_urls: List[str], item_id: str, 
                       save_dir: str = "detail_images") -> List[str]:
        """下载详情图到本地"""
        item_dir = Path(save_dir) / item_id
        item_dir.mkdir(parents=True, exist_ok=True)
        
        downloaded_paths = []
        
        for idx, url in enumerate(image_urls):
            try:
                # 确定文件扩展名
                ext = url.split('.')[-1].split('_')[0]
                if ext not in ['jpg', 'png', 'jpeg']:
                    ext = 'jpg'
                
                filename = f"{item_id}_{idx:02d}.{ext}"
                filepath = item_dir / filename
                
                # 如果已存在，跳过
                if filepath.exists():
                    downloaded_paths.append(str(filepath))
                    continue
                
                # 下载图片
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                }
                response = requests.get(url, headers=headers, timeout=10)
                response.raise_for_status()
                
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                
                downloaded_paths.append(str(filepath))
                time.sleep(0.5)  # 防止请求过快
                
            except Exception as e:
                print(f"  ⚠ 下载失败 [{idx}]: {e}")
                continue
        
        return downloaded_paths
    
    # ==================== OCR识别 ====================
    
    def ocr_image(self, image_path: str) -> str:
        """OCR识别单张图片"""
        try:
            image_path_str = str(image_path)
            
            # 检查文件存在性和大小
            if not os.path.exists(image_path_str):
                return ""
            
            file_size = os.path.getsize(image_path_str)
            if file_size == 0:
                return ""
            
            # OCR识别
            result = self.ocr.ocr(image_path_str)
            
            if not result or not result[0]:
                return ""
            
            # 提取文本（置信度>0.5）
            texts = []
            for line in result[0]:
                try:
                    text = line[1][0]
                    confidence = line[1][1]
                    if confidence > 0.5:
                        texts.append(text)
                except (IndexError, TypeError):
                    continue
            
            return "\n".join(texts)
            
        except Exception as e:
            print(f"  ✗ OCR异常: {e}")
            return ""
    
    # ==================== 成分提取 ====================
    
    def extract_ingredients(self, ocr_texts: List[str]) -> Dict[str, Any]:
        """从OCR文本提取完整成分信息
        
        Args:
            ocr_texts: OCR识别的文本列表
            
        Returns:
            {
                "success": bool,
                "full_list": [...],
                "with_concentration": [...],
                "confidence": float
            }
        """
        print("\n  [成分提取] 开始...")
        
        # 合并OCR文本
        ocr_combined = "\n\n=== 图片分隔 ===\n\n".join(ocr_texts)
        
        # 截断过长文本
        if len(ocr_combined) > 20000:
            ocr_combined = ocr_combined[:20000] + "\n...(文本过长已截断)"
        
        prompt = f"""你是化妆品成分分析专家。请从以下OCR识别文本中提取完整的成分表。

OCR文本：
{ocr_combined}

任务要求：
1. 找到"全成分表"、"成分"、"配方"或类似关键词的部分
2. 提取完整的成分列表，按添加顺序排列（通常浓度从高到低）
3. 如果明确标注了浓度（如"烟酰胺5%"、"透明质酸钠1.2%"），一并提取
4. 成分名称使用规范的中文INCI名称
5. 只输出JSON格式，不要任何其他文字

输出格式（严格遵守）：
{{
  "found": true,  // 是否找到成分表
  "full_list": ["水", "甘油", "烟酰胺", "丁二醇", ...],  // 完整成分列表
  "with_concentration": [  // 标注了浓度的成分
    {{"name": "烟酰胺", "concentration": "5%", "position": 3}},
    {{"name": "透明质酸钠", "concentration": "1%", "position": 8}}
  ],
  "confidence": 0.9  // 你对提取准确性的信心（0-1之间）
}}

特别注意：
- 如果OCR文本中完全没有找到成分表，返回: {{"found": false, "full_list": [], "with_concentration": [], "confidence": 0}}
- position是成分在完整列表中的位置（从1开始）
- 不要编造成分，只提取OCR文本中明确出现的
- 去除重复的成分
"""

        try:
            # 带重试的API调用
            max_retries = 3
            response = None

            for attempt in range(max_retries):
                try:
                    response = Generation.call(
                        model=self.model,
                        messages=[{'role': 'user', 'content': prompt}],
                        result_format='message',
                        temperature=0.1
                    )

                    # 调用成功
                    if response.status_code == 200:
                        break

                    # 如果是限流错误
                    if 'Throttling' in str(response.code) or 'RateQuota' in str(response.code):
                        wait_time = 30 * (attempt + 1)  # 第1次等60秒，第2次等120秒
                        print(f"  ⚠️  API限流，等待{wait_time}秒后重试 (尝试{attempt + 1}/{max_retries})...")
                        time.sleep(wait_time)
                        continue

                    # 其他错误
                    else:
                        print(f"  ✗ API调用失败: {response.code} - {response.message}")
                        if attempt < max_retries - 1:
                            print(f"  ⏳ 30秒后重试...")
                            time.sleep(30)
                        else:
                            break

                except Exception as e:
                    print(f"  ✗ 调用异常: {e}")
                    if attempt < max_retries - 1:
                        print(f"  ⏳ 30秒后重试...")
                        time.sleep(30)
                    else:
                        raise

            # 检查最终结果
            if not response or response.status_code != 200:
                error_msg = response.code if response else "未知错误"
                print(f"  ✗ API调用最终失败: {error_msg}")
                return {
                    "success": False,
                    "full_list": [],
                    "with_concentration": [],
                    "confidence": 0
                }
            
            result_text = response.output.choices[0].message.content.strip()
            
            # 提取JSON
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(result_text)
            
            # 验证格式
            if not result.get('found', False):
                print(f"  ⚠ 未找到成分表")
                return {
                    "success": False,
                    "full_list": [],
                    "with_concentration": [],
                    "confidence": 0
                }
            
            success = len(result.get('full_list', [])) > 0
            confidence = result.get('confidence', 0)
            
            print(f"  ✓ 成分提取完成")
            print(f"    - 总成分数: {len(result.get('full_list', []))}")
            print(f"    - 标注浓度: {len(result.get('with_concentration', []))}个")
            print(f"    - 置信度: {confidence:.2f}")
            
            return {
                "success": success,
                "full_list": result.get('full_list', []),
                "with_concentration": result.get('with_concentration', []),
                "confidence": confidence
            }
            
        except json.JSONDecodeError as e:
            print(f"  ✗ JSON解析失败: {e}")
            return {
                "success": False,
                "full_list": [],
                "with_concentration": [],
                "confidence": 0
            }
        except Exception as e:
            print(f"  ✗ 成分提取异常: {e}")
            return {
                "success": False,
                "full_list": [],
                "with_concentration": [],
                "confidence": 0
            }
    
    # ==================== 知识库匹配 ====================
    
    def match_core_knowledge(self, ingredients: List[str]) -> Dict[str, Any]:
        """匹配核心知识库
        
        Args:
            ingredients: 商品成分列表
            
        Returns:
            {
                "matched": [...],  // 匹配到的成分详情
                "unmatched": [...],  // 未匹配到的成分
                "match_count": int,
                "match_rate": float
            }
        """
        print("\n  [知识库匹配] 开始...")
        
        matched = []
        unmatched = []
        
        for idx, ingredient in enumerate(ingredients):
            # 尝试精确匹配（中文名）
            matched_id = None
            match_type = None
            
            if ingredient in self.alias_map:
                matched_id = self.alias_map[ingredient]
                match_type = "exact"
            else:
                # 尝试小写匹配
                ingredient_lower = ingredient.lower()
                if ingredient_lower in self.alias_map:
                    matched_id = self.alias_map[ingredient_lower]
                    match_type = "alias"
            
            if matched_id:
                # 找到匹配的成分详情
                ing_detail = next(
                    (ing for ing in self.core_knowledge['ingredients'] 
                     if ing['ingredient_id'] == matched_id),
                    None
                )
                
                if ing_detail:
                    matched.append({
                        "product_ingredient_name": ingredient,
                        "position": idx + 1,
                        "matched_knowledge": {
                            "ingredient_id": matched_id,
                            "name_zh": ing_detail['name_zh'],
                            "name_en": ing_detail['name_en'],
                            "category": ing_detail['category'],
                            "functions": ing_detail['functions'],
                            "effective_concentration": ing_detail.get('effective_concentration', {}),
                            "quality_score": ing_detail.get('quality_score', 0)
                        },
                        "match_type": match_type,
                        "confidence": 1.0 if match_type == "exact" else 0.95
                    })
            else:
                unmatched.append({
                    "name": ingredient,
                    "position": idx + 1
                })
        
        match_count = len(matched)
        match_rate = match_count / len(ingredients) if ingredients else 0
        
        print(f"  ✓ 匹配完成")
        print(f"    - 匹配到核心成分: {match_count}个")
        print(f"    - 未匹配: {len(unmatched)}个")
        print(f"    - 匹配率: {match_rate:.1%}")
        
        if matched:
            print(f"    - 匹配成分: {', '.join([m['matched_knowledge']['name_zh'] for m in matched[:5]])}" + 
                  ("..." if len(matched) > 5 else ""))
        
        return {
            "matched": matched,
            "unmatched": unmatched,
            "match_count": match_count,
            "match_rate": match_rate
        }
    
    # ==================== 卖点提取 ====================
    
    def extract_selling_points(self, json_data: Dict, ocr_texts: List[str], 
                               ingredients_info: Dict) -> List[Dict[str, List[str]]]:
        """综合提取商品核心卖点
        
        Args:
            json_data: 完整商品JSON数据
            ocr_texts: OCR原始文本
            ingredients_info: 成分提取结果
        """
        print("\n  [卖点提取] 开始...")
        
        # 收集信息
        title = json_data.get('title', '')
        params = json_data.get('item_dict', {})
        evaluate = json_data.get('evaluate_dict', {})
        
        # 合并OCR文本
        ocr_combined = "\n\n".join(ocr_texts[:3])  # 只用前3张图，避免太长
        if len(ocr_combined) > 10000:
            ocr_combined = ocr_combined[:10000] + "\n..."
        
        # 构建成分信息摘要
        ingredients_summary = ""
        if ingredients_info.get('success'):
            matched_ings = ingredients_info.get('matched_ingredients', {}).get('matched', [])
            if matched_ings:
                ing_names = [m['matched_knowledge']['name_zh'] for m in matched_ings[:5]]
                ingredients_summary = f"核心成分: {', '.join(ing_names)}"
        
        info_summary = f"""
商品标题: {title}

商品参数:
{json.dumps(params, ensure_ascii=False, indent=2)}

用户评价:
{json.dumps(evaluate, ensure_ascii=False, indent=2)}

{ingredients_summary}

详情图关键信息:
{ocr_combined}
"""
        
        prompt = f"""你是电商产品分析专家。请分析以下商品信息，提取核心卖点。

{info_summary}

要求:
1. 按维度分类提取卖点（如：核心功能、成分配方、技术创新、品质保证等）
2. 每个维度只出现一次
3. 卖点要简洁、具体、有价值
4. 只输出JSON数组，不要其他文字

输出格式:
[
  {{"核心功能": ["卖点1", "卖点2"]}},
  {{"成分配方": ["卖点3", "卖点4"]}},
  {{"技术创新": ["卖点5"]}}
]

注意: 从提供的信息中提取，不要编造
"""

        try:
            # 带重试的API调用
            max_retries = 3
            response = None

            for attempt in range(max_retries):
                try:
                    response = Generation.call(
                        model=self.model,
                        messages=[{'role': 'user', 'content': prompt}],
                        result_format='message',
                        temperature=0.1
                    )

                    # 调用成功
                    if response.status_code == 200:
                        break

                    # 如果是限流错误
                    if 'Throttling' in str(response.code) or 'RateQuota' in str(response.code):
                        wait_time = 30 * (attempt + 1)  # 第1次等60秒，第2次等120秒
                        print(f"  ⚠️  API限流，等待{wait_time}秒后重试 (尝试{attempt + 1}/{max_retries})...")
                        time.sleep(wait_time)
                        continue

                    # 其他错误
                    else:
                        print(f"  ✗ API调用失败: {response.code} - {response.message}")
                        if attempt < max_retries - 1:
                            print(f"  ⏳ 30秒后重试...")
                            time.sleep(30)
                        else:
                            break

                except Exception as e:
                    print(f"  ✗ 调用异常: {e}")
                    if attempt < max_retries - 1:
                        print(f"  ⏳ 30秒后重试...")
                        time.sleep(30)
                    else:
                        raise

            # 检查最终结果
            if not response or response.status_code != 200:
                error_msg = response.code if response else "未知错误"
                print(f"  ✗ API调用最终失败: {error_msg}")
                return []

            result_text = response.output.choices[0].message.content.strip()

            # 提取JSON
            if "```json" in result_text:
                result_text = result_text.split("```json")[1].split("```")[0].strip()
            elif "```" in result_text:
                result_text = result_text.split("```")[1].split("```")[0].strip()
            
            selling_points = json.loads(result_text)
            
            # 验证格式
            if not isinstance(selling_points, list):
                selling_points = [selling_points]
            
            dimension_count = len(selling_points)
            print(f"  ✓ 卖点提取完成: {dimension_count}个维度")
            
            return selling_points
            
        except Exception as e:
            print(f"  ✗ 卖点提取异常: {e}")
            return []
    
    # ==================== 完整处理流程 ====================
    
    def process_product(self, json_data: Dict) -> Dict:
        """处理单个商品的完整流程"""
        item_id = json_data['item_id']
        title = json_data['title']
        image_urls = json_data.get('image_details', [])
        
        print("\n" + "=" * 60)
        print(f"处理商品: {item_id}")
        print(f"标题: {title}")
        print(f"详情图: {len(image_urls)}张")
        print("=" * 60)
        
        # 步骤1: 下载图片
        print("\n[步骤1] 下载详情图...")
        image_paths = self.download_images(image_urls, item_id)
        print(f"  ✓ 成功下载: {len(image_paths)}/{len(image_urls)}张")
        
        if not image_paths:
            print("  ✗ 没有可用图片，跳过后续处理")
            return self._create_empty_result(json_data)
        
        # 步骤2: OCR识别
        print("\n[步骤2] OCR识别...")
        ocr_texts = []
        for idx, img_path in enumerate(image_paths):
            print(f"  [{idx+1}/{len(image_paths)}] {Path(img_path).name} ...", end=" ")
            text = self.ocr_image(img_path)
            if text:
                ocr_texts.append(text)
                print(f"✓ ({len(text)}字符)")
            else:
                print("✗ 失败")
        
        ocr_success_rate = len(ocr_texts) / len(image_paths) if image_paths else 0
        print(f"  OCR成功率: {ocr_success_rate:.1%} ({len(ocr_texts)}/{len(image_paths)})")
        
        if not ocr_texts:
            print("  ✗ OCR全部失败，跳过后续处理")
            return self._create_empty_result(json_data, image_paths)
        
        # 步骤3: 提取成分
        print("\n[步骤3] 提取成分信息...")
        ingredients_result = self.extract_ingredients(ocr_texts)
        
        # 步骤4: 匹配知识库
        matched_info = {"matched": [], "unmatched": [], "match_count": 0, "match_rate": 0}
        
        if ingredients_result['success']:
            print("\n[步骤4] 匹配核心知识库...")
            matched_info = self.match_core_knowledge(ingredients_result['full_list'])
        else:
            print("\n[步骤4] 跳过知识库匹配（成分提取失败）")
        
        # 步骤5: 提取卖点
        print("\n[步骤5] 提取商品卖点...")
        
        # 将匹配结果加入ingredients_result
        ingredients_result['matched_ingredients'] = matched_info
        
        selling_points = self.extract_selling_points(json_data, ocr_texts, ingredients_result)
        
        # 构建最终结果
        result = self._build_result(
            json_data, image_paths, ocr_texts, 
            ingredients_result, matched_info, selling_points,
            ocr_success_rate
        )
        
        print("\n" + "=" * 60)
        print("✅ 处理完成!")
        print("=" * 60)
        
        return result
    
    def _create_empty_result(self, json_data: Dict, image_paths: List[str] = []) -> Dict:
        """创建空结果（处理失败时）"""
        return {
            **json_data,
            "images": {
                "urls": json_data.get('image_details', []),
                "local_paths": image_paths,
                "ocr_raw_texts": []
            },
            "ingredients": {
                "extraction_success": False,
                "full_ingredient_list": [],
                "key_actives": [],
                "matched_core_count": 0,
                "unmatched_ingredients": []
            },
            "selling_points": {},
            "quality_metadata": {
                "ocr_success_rate": 0,
                "ingredient_extraction_confidence": 0,
                "knowledge_match_score": 0
            }
        }
    
    def _build_result(self, json_data: Dict, image_paths: List[str], 
                     ocr_texts: List[str], ingredients_result: Dict,
                     matched_info: Dict, selling_points: List[Dict],
                     ocr_success_rate: float) -> Dict:
        """构建最终结果"""
        
        # 构建key_actives（关键活性成分）
        key_actives = []
        
        # 从匹配结果中提取
        for matched in matched_info['matched']:
            key_active = {
                "name": matched['product_ingredient_name'],
                "position": matched['position'],
                "matched_knowledge": matched['matched_knowledge'],
                "confidence": matched['confidence']
            }
            
            # 添加浓度信息（如果有）
            for conc_info in ingredients_result.get('with_concentration', []):
                if conc_info['name'] == matched['product_ingredient_name']:
                    key_active['concentration'] = conc_info['concentration']
                    break
            
            key_actives.append(key_active)
        
        # 转换selling_points为dict格式
        selling_points_dict = {}
        for sp in selling_points:
            selling_points_dict.update(sp)
        
        # 计算知识匹配分数
        knowledge_match_score = matched_info['match_rate']
        
        return {
            **json_data,
            "images": {
                "urls": json_data.get('image_details', []),
                "local_paths": image_paths,
                "ocr_raw_texts": ocr_texts
            },
            "ingredients": {
                "extraction_success": ingredients_result['success'],
                "full_ingredient_list": ingredients_result['full_list'],
                "key_actives": key_actives,
                "matched_core_count": matched_info['match_count'],
                "unmatched_ingredients": [u['name'] for u in matched_info['unmatched']]
            },
            "selling_points": selling_points_dict,
            "quality_metadata": {
                "ocr_success_rate": ocr_success_rate,
                "ingredient_extraction_confidence": ingredients_result.get('confidence', 0),
                "knowledge_match_score": knowledge_match_score
            }
        }


# ==================== 批处理函数 ====================

def process_single_file(input_json_path: str, output_json_path: str,
                       extractor: EnhancedProductExtractor):
    """处理单个JSON文件"""
    with open(input_json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    result = extractor.process_product(data)
    
    with open(output_json_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ 结果已保存: {output_json_path}\n")


def batch_process(input_dir: str, output_dir: str, 
                 extractor: EnhancedProductExtractor,
                 max_files: int = None):
    """批量处理多个JSON文件
    
    Args:
        input_dir: 输入目录
        output_dir: 输出目录
        extractor: 提取器实例
        max_files: 最多处理文件数（None=全部）
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    json_files = list(input_path.glob("*.json"))
    
    if max_files:
        json_files = json_files[:max_files]
    
    print(f"\n{'=' * 60}")
    print(f"批量处理: {len(json_files)}个文件")
    print(f"输入目录: {input_dir}")
    print(f"输出目录: {output_dir}")
    print(f"{'=' * 60}\n")
    
    results_summary = []
    
    for idx, json_file in enumerate(json_files, 1):
        print(f"\n{'#' * 60}")
        print(f"进度: {idx}/{len(json_files)}")
        print(f"{'#' * 60}")
        
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            result = extractor.process_product(data)
            
            output_file = output_path / json_file.name
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            
            # 记录统计
            results_summary.append({
                "file": json_file.name,
                "item_id": data['item_id'],
                "status": "success",
                "ocr_success_rate": result['quality_metadata']['ocr_success_rate'],
                "ingredient_extraction": result['ingredients']['extraction_success'],
                "matched_core_count": result['ingredients']['matched_core_count'],
                "knowledge_match_score": result['quality_metadata']['knowledge_match_score']
            })
            
            # API限流
            time.sleep(10)
            
        except Exception as e:
            print(f"\n❌ 处理失败: {e}")
            import traceback
            traceback.print_exc()
            
            results_summary.append({
                "file": json_file.name,
                "status": "failed",
                "error": str(e)
            })
    
    # 保存统计报告
    report_path = output_path / "_processing_report.json"
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(results_summary, f, ensure_ascii=False, indent=2)
    
    print(f"\n{'=' * 60}")
    print("批量处理完成！")
    print(f"{'=' * 60}")
    
    # 打印统计
    success_count = sum(1 for r in results_summary if r['status'] == 'success')
    print(f"\n总文件数: {len(results_summary)}")
    print(f"成功: {success_count}")
    print(f"失败: {len(results_summary) - success_count}")
    
    if success_count > 0:
        # 成功的统计
        successful = [r for r in results_summary if r['status'] == 'success']
        avg_ocr = sum(r['ocr_success_rate'] for r in successful) / len(successful)
        ingredient_success = sum(1 for r in successful if r['ingredient_extraction']) / len(successful)
        avg_match_count = sum(r['matched_core_count'] for r in successful) / len(successful)
        
        print(f"\n质量统计:")
        print(f"  平均OCR成功率: {avg_ocr:.1%}")
        print(f"  成分提取成功率: {ingredient_success:.1%}")
        print(f"  平均匹配核心成分数: {avg_match_count:.1f}个")
    
    print(f"\n统计报告已保存: {report_path}")
    
    return results_summary


if __name__ == "__main__":
    # 配置
    DASHSCOPE_API_KEY = "sk-d7859f1210fe4683af6fde7d40960a1f"
    CORE_KNOWLEDGE_PATH = "core_28_ingredients_knowledge_base.json"
    
    # 初始化提取器
    extractor = EnhancedProductExtractor(
        dashscope_api_key=DASHSCOPE_API_KEY,
        core_knowledge_path=CORE_KNOWLEDGE_PATH
    )
    
    # 方式1: 处理单个文件（测试用）
    # process_single_file(
    #     input_json_path="17289238843.json",
    #     output_json_path="output/17289238843_processed.json",
    #     extractor=extractor
    # )
    
    # 方式2: 批量处理（50条测试）
    batch_process(
        input_dir="raw_data",           # 存放2000条原始JSON的目录
        output_dir="processed_data_50", # 输出目录
        extractor=extractor,
        max_files=50                    # 只处理前50条
    )
