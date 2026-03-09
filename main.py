# taobao_scraper_simple.py
# 精简版淘宝爬虫 - 专注数据提取，无反检测机制

from playwright.sync_api import sync_playwright
import json
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from datetime import datetime
import requests
import re


class SimpleTaobaoScraper:
    """精简版淘宝爬虫 - 按课题要求格式输出"""

    def __init__(self):
        self.output_dir = Path("output")
        self.output_dir.mkdir(exist_ok=True)

    def scrape_product(self, url):
        """采集单个商品"""
        print(f"\n{'=' * 60}")
        print(f"🎯 采集商品: {url}")
        print(f"{'=' * 60}\n")

        with sync_playwright() as p:
            # 最简单的浏览器配置
            browser = p.chromium.launch(headless=False)
            page = browser.new_page()

            print("⏳ 加载页面...")
            page.goto(url, timeout=60000)
            page.wait_for_timeout(5000)  # 等待5秒

            # 提取页面数据
            raw_data = self._extract_page_data(page)

            # 解析数据
            result = self._parse_product_info(url, raw_data)

            browser.close()

            # 保存结果
            self._save_result(result)

            return result

    def batch_scrape(self, url_list):
        """批量采集"""
        results = []

        for i, url in enumerate(url_list, 1):
            print(f"\n{'#' * 60}")
            print(f"# 进度: {i}/{len(url_list)}")
            print(f"{'#' * 60}")

            try:
                result = self.scrape_product(url)
                results.append(result)
            except Exception as e:
                print(f"❌ 采集失败: {e}")
                import traceback
                traceback.print_exc()
                results.append({"url": url, "error": str(e)})

        print(f"\n{'=' * 60}")
        print(f"✅ 批量采集完成！")
        print(f"  成功: {len([r for r in results if 'error' not in r])}/{len(url_list)}")
        print(f"  失败: {len([r for r in results if 'error' in r])}/{len(url_list)}")
        print(f"{'=' * 60}")

        return results

    def _extract_page_data(self, page):
        """提取页面数据"""
        print("📦 提取页面数据...")

        try:
            raw_data = page.evaluate("""
                () => {
                    return window.__ICE_APP_CONTEXT__ || window.g_config || null;
                }
            """)

            if raw_data:
                print("✅ 数据提取成功")
            else:
                print("❌ 未找到数据对象")

            return raw_data
        except Exception as e:
            print(f"❌ 提取失败: {e}")
            return None

    def _parse_product_info(self, url, raw_data):
        """解析商品信息 - 按课题要求格式"""
        if not raw_data:
            return {"url": url, "error": "无法提取页面数据"}

        print("\n开始解析数据...")

        try:
            # 导航到核心数据
            core_data = raw_data.get('loaderData', {}).get('home', {}).get('data', {}).get('res', {})
            if not core_data:
                return {"url": url, "error": "数据结构异常"}

            item_data = core_data.get('item', {})
            item_id = item_data.get('itemId', self._extract_item_id(url))

            # 1. 提取原始参数
            raw_parameters = self._extract_raw_parameters(core_data)
            print(f"  ✓ [1/6] 原始参数: {len(raw_parameters)} 个")

            # 🔍 检测简陋版页面
            is_lite_version = len(raw_parameters) == 0

            if is_lite_version:
                print(f"\n  ⚠️  检测到简陋版页面(无参数数据)!")
                title = item_data.get('title', '')
                return {
                    "url": url,
                    "item_id": item_id,
                    "title": title,
                    "_retry_needed": True,
                    "_meta": {
                        "采集时间": datetime.now().isoformat(),
                        "页面类型": "简陋版"
                    }
                }

            # 1a. 标准化参数
            normalized_params = self._normalize_parameters(raw_parameters)
            print(f"        → 标准化后: {len(normalized_params)} 个")

            # 2. 详情图
            detail_images = self._extract_detail_images(item_data)
            print(f"  ✓ [2/6] 详情图链接: {len(detail_images)} 张")

            # 5. 评价信息
            reviews = self._extract_reviews(core_data)
            print(f"  ✓ [5/6] 评价信息: {len(reviews)} 项")

            # 6. Title标签
            title_tags = self._extract_title_tags(core_data, item_data)
            print(f"  ✓ [6/6] Title标签: {len(title_tags)} 个")

            # 按课题要求的输出格式
            result = {
                "url": url,
                "item_id": item_id,
                "title": item_data.get('title', ''),

                # 课题要求的6项输出
                "1_参数解析": {
                    "原始参数": raw_parameters,
                    "标准化参数": normalized_params,
                },
                "2_详情图链接列表": detail_images,
                "3_详情图归档结果": [],  # 后续OCR处理时填充
                "4_详情图特征提取结果": {},  # 后续LLM提取时填充
                "5_评价信息": reviews,
                "6_title标签": title_tags,

                # 元数据
                "_meta": {
                    "采集时间": datetime.now().isoformat(),
                    "原始参数数量": len(raw_parameters),
                    "标准化参数数量": len(normalized_params),
                }
            }

            return result

        except Exception as e:
            print(f"❌ 解析失败: {e}")
            import traceback
            traceback.print_exc()
            return {"url": url, "error": f"解析失败: {str(e)}"}

    def _extract_raw_parameters(self, core_data):
        """提取原始参数"""
        params = {}

        # 方法1: componentsVO.extensionInfoVO
        try:
            components_vo = core_data.get('componentsVO', {})
            extension_info = components_vo.get('extensionInfoVO', {})
            infos = extension_info.get('infos', [])

            for info in infos:
                if info.get('type') == 'BASE_PROPS':
                    items = info.get('items', [])
                    for item in items:
                        title = item.get('title', '')
                        text_list = item.get('text', [])
                        if title and text_list:
                            value = ', '.join(text_list) if isinstance(text_list, list) else str(text_list)
                            params[title] = value
        except Exception as e:
            pass

        # 方法2: plusViewVO.industryParamVO
        if not params:
            try:
                plus_view = core_data.get('plusViewVO', {})
                industry_param = plus_view.get('industryParamVO', {})

                all_params = (
                        industry_param.get('basicParamList', []) +
                        industry_param.get('enhanceParamList', [])
                )

                for param in all_params:
                    key = param.get('propertyName', '')
                    value = param.get('valueName', '')
                    if key and value:
                        params[key] = value
            except Exception as e:
                pass

        return params

    def _normalize_parameters(self, raw_params):
        """标准化参数"""
        # 参数映射表
        param_mapping = {
            "品牌": ["品牌", "Brand", "牌子"],
            "规格": ["规格", "净含量", "容量", "重量"],
            "产地": ["产地", "制造商", "生产地", "原产地"],
            "颜色": ["颜色", "颜色分类"],
            "尺码": ["尺码", "码数", "大小"],
            "材质": ["材质", "面料", "材料"],
            "适用人群": ["适用人群", "适用对象"],
        }

        normalized = {}
        for standard_key, variants in param_mapping.items():
            for raw_key, raw_value in raw_params.items():
                if raw_key in variants:
                    normalized[standard_key] = raw_value
                    break

        return normalized

    def _extract_detail_images(self, item_data):
        """提取详情图（包含主图和详情页图片）"""
        images = []

        # 方法1: 提取商品主图 (item_data.images)
        print("    → 提取主图...")
        if 'images' in item_data:
            for img in item_data['images']:
                if img and img not in images:
                    if not img.startswith('http'):
                        img = 'https:' + img
                    images.append(img)
            print(f"      主图: {len(images)} 张")

        # 方法2: 提取详情页图片 (descUrl)
        print("    → 提取详情页图片...")
        try:
            desc_url = item_data.get('descUrl', '')
            if desc_url:
                if not desc_url.startswith('http'):
                    desc_url = 'https:' + desc_url

                response = requests.get(desc_url, timeout=10)
                response.encoding = 'utf-8'
                html = response.text

                img_pattern = r'<img[^>]+src=["\']([^"\']+)["\']'
                found_images = re.findall(img_pattern, html)

                detail_count = 0
                for img in found_images:
                    if img.startswith('//'):
                        img = 'https:' + img
                    elif not img.startswith('http'):
                        img = 'https://' + img

                    if 'alicdn.com' in img and img not in images:
                        images.append(img)
                        detail_count += 1

                print(f"      详情图: {detail_count} 张")

        except Exception as e:
            print(f"      ⚠️  详情页图片提取失败: {e}")

        return images

    def _extract_reviews(self, core_data):
        """提取评价信息"""
        reviews = {}

        try:
            # 方法1: componentsVO.rateVO
            components_vo = core_data.get('componentsVO', {})
            rate_vo = components_vo.get('rateVO', {})

            if 'totalCount' in rate_vo:
                reviews['总评价数'] = rate_vo['totalCount']

            if 'favorableRate' in rate_vo:
                fav_rate = rate_vo['favorableRate']
                if fav_rate:
                    reviews['好评率'] = fav_rate

            # 方法2: seller.evaluates
            seller = core_data.get('seller', {})
            evaluates = seller.get('evaluates', [])
            for evaluate in evaluates:
                title = evaluate.get('title', '')
                score = evaluate.get('score', '').strip()
                if title and score:
                    reviews[title] = score

        except Exception as e:
            pass

        return reviews

    def _extract_title_tags(self, core_data, item_data):
        """提取title标签"""
        tags = []

        try:
            # 销量
            if 'vagueSellCount' in item_data:
                sell_count = item_data['vagueSellCount']
                if sell_count:
                    tags.append(f"已售 {sell_count}")

            # titleVO
            components_vo = core_data.get('componentsVO', {})
            title_vo = components_vo.get('titleVO', {})

            if 'salesDesc' in title_vo:
                sales_desc = title_vo['salesDesc']
                if sales_desc and sales_desc not in tags:
                    tags.append(sales_desc)

            sub_titles = title_vo.get('subTitles', [])
            for sub in sub_titles:
                if isinstance(sub, dict):
                    text = sub.get('text', '')
                    if text:
                        tags.append(text)
                elif isinstance(sub, str) and sub:
                    tags.append(sub)

        except Exception as e:
            pass

        return tags

    def _extract_item_id(self, url):
        """从URL提取商品ID"""
        try:
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            return params.get('id', [''])[0]
        except:
            return ""

    def _save_result(self, result):
        """保存结果"""
        item_id = result.get('item_id', 'unknown')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = self.output_dir / f"{item_id}_{timestamp}.json"

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        print(f"\n✅ 结果已保存: {filename}")
        self._print_summary(result)

    def _print_summary(self, result):
        """打印摘要"""
        if 'error' in result:
            print(f"\n❌ 采集失败: {result['error']}")
            return

        print(f"\n{'=' * 60}")
        print("📊 数据摘要")
        print(f"{'=' * 60}")

        print(f"\n商品信息:")
        print(f"  ID: {result.get('item_id')}")
        print(f"  标题: {result.get('title', '')[:50]}...")

        params = result.get('1_参数解析', {})
        print(f"\n数据统计:")
        print(f"  [1] 参数: 原始 {len(params.get('原始参数', {}))} 个 → 标准化 {len(params.get('标准化参数', {}))} 个")
        print(f"  [2] 详情图: {len(result.get('2_详情图链接列表', []))} 张")
        print(f"  [5] 评价: {len(result.get('5_评价信息', {}))} 项")
        print(f"  [6] 标签: {len(result.get('6_title标签', []))} 个")


# 使用示例
if __name__ == "__main__":
    scraper = SimpleTaobaoScraper()

    # 单个商品
    test_url = "https://item.taobao.com/item.htm?id=5016445389"
    result = scraper.scrape_product(test_url)

    # 批量采集
    # test_urls = [
    #     "https://item.taobao.com/item.htm?id=5016445389",
    #     "https://detail.tmall.com/item.htm?id=2923134437",
    #     # 添加更多URL...
    # ]
    #
    # results = scraper.batch_scrape(test_urls)

    print(f"\n✅ 所有结果已保存到 output/ 目录")