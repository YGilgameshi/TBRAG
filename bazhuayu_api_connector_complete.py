# bazhuayu_api_connector_complete.py
# 完整版：通过八爪鱼 API 对接数据，完善的缺失字段处理

import json
import time
from pathlib import Path
from datetime import datetime
import math

# 导入八爪鱼 API 工具
try:
    from util import request_type
except ImportError:
    print("⚠️  未找到 util.py")
    print("   请从你的 Open_ApiSamples 中复制 util.py 到同目录")


class BazhuayuAPIConnector:
    """
    通过八爪鱼 API 对接数据（完整版）
    
    特性：
    - 完整的云采集流程控制
    - 所有字段都是可选的，安全处理缺失字段
    - 详细的进度跟踪和错误日志
    """
    
    def __init__(self, username, password, output_dir="output_bazhuayu_api"):
        self.base_url = 'https://openapi.bazhuayu.com/'
        self.username = username
        self.password = password
        self.token = None
        
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # 字段配置（与文件处理器相同）
        self.field_config = self._load_field_config()
        
        # 统计信息
        self.stats = {
            'total_processed': 0,
            'success_count': 0,
            'error_count': 0,
            'missing_fields': {}
        }
    
    def _load_field_config(self):
        """加载字段配置"""
        return {
            'basic': {
                'url': ['商品链接', 'URL', 'url', 'product_url'],
                'item_id': ['商品ID', 'item_id', 'id', 'product_id'],
                'title': ['商品标题', 'title', '标题', 'product_title'],
            },
            'parameters': [
                '品牌', '规格', '产地', '颜色分类', '材质', '尺码',
                '风格', '细分风格', '鞋面内里材质', '吊牌价',
                '闭合方式', '季节', '鞋跟高', '款式', '上市年份季节',
                '流行元素', '适用对象', '鞋制作工艺', '货号', '功能',
                '跟底款式', '鞋底材质', '图案', '鞋头款式', '鞋面材质',
                '真皮材质工艺', '鞋垫材质', '场合',
            ],
            'images': {
                'urls': ['详情图链接', '商品图片', 'image_urls', 'detail_images'],
                'local': ['详情图本地路径', 'local_images', 'downloaded_images'],
            },
            'reviews': {
                '宝贝描述': ['宝贝描述', 'desc_score'],
                '卖家服务': ['卖家服务', 'service_score'],
                '物流服务': ['物流服务', 'logistics_score'],
                '总评价数': ['总评价数', 'total_reviews'],
            },
            'tags': {
                'main': ['title标签', 'tags', '标签'],
                'sales': ['销量', 'sales', 'sell_count'],
                'individual': [f'标签{i}' for i in range(1, 20)],
            }
        }
    
    # ==================== 核心辅助函数（与文件处理器相同）====================
    
    def _safe_get(self, data, field_or_fields, default=None, value_type=None):
        """安全获取字段值"""
        if isinstance(field_or_fields, str):
            fields_to_try = [field_or_fields]
        else:
            fields_to_try = field_or_fields
        
        value = None
        for field in fields_to_try:
            if field in data:
                value = data[field]
                break
        
        if value is None:
            return default
        
        if not self._is_valid_value(value):
            return default
        
        return self._convert_value(value, value_type, default)
    
    def _is_valid_value(self, value):
        """检查值是否有效"""
        if value is None:
            return False
        
        if isinstance(value, str):
            value_stripped = value.strip()
            if value_stripped in ['', 'nan', 'NaN', 'None', 'null', 'NULL', 'N/A']:
                return False
        
        if isinstance(value, float):
            try:
                if math.isnan(value):
                    return False
            except:
                pass
        
        return True
    
    def _convert_value(self, value, value_type, default):
        """转换值到指定类型"""
        try:
            if value_type is None:
                return value
            
            if value_type == str:
                return str(value).strip()
            
            elif value_type == int:
                if isinstance(value, str):
                    value = value.strip()
                return int(float(value))
            
            elif value_type == float:
                if isinstance(value, str):
                    value = value.strip()
                return float(value)
            
            elif value_type == list:
                if isinstance(value, list):
                    return [self._convert_value(v, str, '') for v in value if self._is_valid_value(v)]
                elif isinstance(value, str):
                    for separator in [',', '，', ';', '|']:
                        if separator in value:
                            return [v.strip() for v in value.split(separator) if v.strip()]
                    return [value.strip()]
                else:
                    return [str(value)]
            
            return value
        
        except Exception as e:
            return default
    
    def _record_missing_field(self, field_name):
        """记录缺失字段"""
        if field_name not in self.stats['missing_fields']:
            self.stats['missing_fields'][field_name] = 0
        self.stats['missing_fields'][field_name] += 1
    
    # ==================== 认证 ====================
    
    def login(self):
        """登录获取 Token"""
        print("🔐 正在登录八爪鱼...")
        
        path = 'token'
        body_data = {
            "username": self.username,
            "password": self.password,
            "grant_type": "password"
        }
        
        response = request_type(
            host=self.base_url,
            path=path,
            type='post',
            bodyData=body_data
        )
        
        if 'error' in response:
            print(f"❌ 登录失败: {response['error']['message']}")
            return False
        
        token_info = response['data']
        self.token = f"{token_info['token_type']} {token_info['access_token']}"
        
        print(f"✅ 登录成功！Token 有效期: {token_info['expires_in']} 秒")
        return True
    
    # ==================== 任务管理 ====================
    
    def get_task_groups(self):
        """获取所有任务组"""
        print("\n📁 获取任务组列表...")
        
        response = request_type(
            host=self.base_url,
            path='taskGroup',
            type='get',
            tokenStr=self.token
        )
        
        if 'error' in response:
            print(f"❌ 获取失败: {response['error']['message']}")
            return []
        
        groups = response['data']
        print(f"✅ 找到 {len(groups)} 个任务组")
        for group in groups:
            print(f"   [ID: {group['taskGroupId']}] {group['taskGroupName']}")
        
        return groups
    
    def get_tasks_in_group(self, task_group_id):
        """获取任务组下的所有任务"""
        print(f"\n📋 获取任务组 {task_group_id} 的任务...")
        
        path = f'task/search?taskGroupId={task_group_id}'
        response = request_type(
            host=self.base_url,
            path=path,
            type='get',
            tokenStr=self.token
        )
        
        if 'error' in response:
            print(f"❌ 获取失败: {response['error']['message']}")
            return []
        
        tasks = response['data']
        print(f"✅ 找到 {len(tasks)} 个任务")
        for task in tasks:
            print(f"   [ID: {task['taskId']}] {task['taskName']}")
        
        return tasks
    
    def update_task_urls(self, task_id, url_list, action_id="loop_url"):
        """更新任务的 URL 列表"""
        print(f"\n🔄 更新任务 {task_id} 的 URL 列表...")
        
        path = 'task/updateLoopItems'
        body_data = {
            "taskId": task_id,
            "actionId": action_id,
            "loopType": "URLList",
            "loopItems": url_list,
            "isAppend": False
        }
        
        response = request_type(
            host=self.base_url,
            path=path,
            type='post',
            tokenStr=self.token,
            bodyData=body_data
        )
        
        if 'error' in response:
            print(f"❌ 更新失败: {response['error']['message']}")
            print(f"   提示: 请确认 actionId '{action_id}' 是否正确")
            print(f"   可以在八爪鱼客户端查看循环步骤的 API 调用名称")
            return False
        
        print(f"✅ 已更新 {len(url_list)} 个 URL")
        return True
    
    # ==================== 云采集控制 ====================
    
    def start_cloud_task(self, task_id):
        """启动云采集任务"""
        print(f"\n▶️  启动云采集任务 {task_id}...")
        
        path = 'cloudextraction/start'
        body_data = {"taskId": task_id}
        
        response = request_type(
            host=self.base_url,
            path=path,
            type='post',
            tokenStr=self.token,
            bodyData=body_data
        )
        
        if 'error' in response:
            print(f"❌ 启动失败: {response['error']['message']}")
            return False
        
        print(f"✅ 任务已启动！")
        return True
    
    def get_task_status(self, task_id):
        """获取任务状态"""
        path = 'cloudextraction/statuses'
        body_data = {"taskIds": [task_id]}
        
        response = request_type(
            host=self.base_url,
            path=path,
            type='post',
            tokenStr=self.token,
            bodyData=body_data
        )
        
        if 'error' in response or not response.get('data'):
            return None
        
        return response['data'][0]
    
    def wait_for_completion(self, task_id, check_interval=10, timeout=3600):
        """等待任务完成"""
        print(f"\n⏳ 等待任务完成（每 {check_interval} 秒检查一次）...")
        
        start_time = time.time()
        last_status = None
        
        while True:
            elapsed = time.time() - start_time
            
            if elapsed > timeout:
                print(f"\n⏰ 超时（{timeout}秒）")
                return False
            
            status_info = self.get_task_status(task_id)
            
            if not status_info:
                print("   ⚠️  无法获取任务状态，继续等待...")
                time.sleep(check_interval)
                continue
            
            status = status_info.get('status')
            
            # 只在状态变化时打印
            if status != last_status:
                print(f"   [{int(elapsed)}s] 状态: {status}")
                last_status = status
            
            if status == 'success':
                print(f"\n✅ 任务完成！总耗时: {int(elapsed)} 秒")
                return True
            elif status == 'failed':
                print(f"\n❌ 任务失败！")
                return False
            
            time.sleep(check_interval)
    
    def stop_cloud_task(self, task_id):
        """停止云采集任务"""
        print(f"\n⏹️  停止云采集任务 {task_id}...")
        
        path = 'cloudextraction/stop'
        body_data = {"taskId": task_id}
        
        response = request_type(
            host=self.base_url,
            path=path,
            type='post',
            tokenStr=self.token,
            bodyData=body_data
        )
        
        if 'error' in response:
            print(f"❌ 停止失败: {response['error']['message']}")
            return False
        
        print(f"✅ 任务已停止！")
        return True
    
    # ==================== 数据获取 ====================
    
    def get_all_data(self, task_id, batch_size=1000):
        """获取任务的所有数据"""
        print(f"\n📥 开始获取数据...")
        
        all_data = []
        offset = 0
        
        while True:
            path = f'data/all?taskId={task_id}&offset={offset}&size={batch_size}'
            response = request_type(
                host=self.base_url,
                path=path,
                type='get',
                tokenStr=self.token
            )
            
            if 'error' in response:
                print(f"❌ 获取失败: {response['error']['message']}")
                break
            
            data_result = response['data']
            batch_data = data_result.get('data', [])
            
            if not batch_data:
                break
            
            all_data.extend(batch_data)
            print(f"   已获取: {len(all_data)} 条")
            
            offset = data_result.get('offset', offset + batch_size)
            rest_total = data_result.get('restTotal', 0)
            
            if rest_total == 0:
                break
        
        print(f"✅ 共获取 {len(all_data)} 条原始数据")
        return all_data
    
    def clear_task_data(self, task_id):
        """清空任务数据"""
        print(f"\n🗑️  清空任务 {task_id} 的数据...")
        
        path = 'data/remove'
        body_data = {"taskId": task_id}
        
        response = request_type(
            host=self.base_url,
            path=path,
            type='post',
            tokenStr=self.token,
            bodyData=body_data
        )
        
        if 'error' in response:
            print(f"❌ 清空失败: {response['error']['message']}")
            return False
        
        print(f"✅ 数据已清空！")
        return True
    
    # ==================== 完整采集流程 ====================
    
    def scrape_products(self, task_id, product_urls, action_id="loop_url", clear_old=True):
        """
        完整的采集流程
        
        Args:
            task_id: 八爪鱼任务ID
            product_urls: 商品URL列表
            action_id: 循环步骤的actionId
            clear_old: 是否清空旧数据
        
        Returns:
            采集到的原始数据
        """
        print("\n" + "="*60)
        print("🚀 开始完整采集流程")
        print("="*60)
        print(f"任务ID: {task_id}")
        print(f"商品数量: {len(product_urls)}")
        
        # 1. 清空旧数据
        if clear_old:
            self.clear_task_data(task_id)
        
        # 2. 更新 URL 列表
        if not self.update_task_urls(task_id, product_urls, action_id):
            return None
        
        # 3. 启动云采集
        if not self.start_cloud_task(task_id):
            return None
        
        # 4. 等待完成
        if not self.wait_for_completion(task_id):
            return None
        
        # 5. 获取数据
        raw_data = self.get_all_data(task_id)
        
        if raw_data:
            # 6. 保存原始数据
            self._save_raw_data(task_id, raw_data)
        
        return raw_data
    
    def _save_raw_data(self, task_id, data):
        """保存原始数据"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = self.output_dir / f"raw_data_task{task_id}_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 原始数据已保存: {filename}")
        return filename
    
    # ==================== 数据转换（与文件处理器相同的逻辑）====================
    
    def transform_to_course_format(self, raw_data):
        """将API数据转换为课题格式"""
        print(f"\n🔄 开始转换数据格式...")
        
        processed_data = []
        
        for i, item in enumerate(raw_data, 1):
            if i % 10 == 0:
                print(f"   转换进度: {i}/{len(raw_data)}")
            
            try:
                transformed = self._transform_api_item(item)
                processed_data.append(transformed)
                self.stats['success_count'] += 1
            except Exception as e:
                print(f"   ✗ 第 {i} 条转换失败: {e}")
                processed_data.append({
                    "error": str(e),
                    "raw_data": item
                })
                self.stats['error_count'] += 1
            
            self.stats['total_processed'] += 1
        
        print(f"✅ 转换完成: {len(processed_data)} 条")
        
        # 保存处理后的数据
        output_file = self._save_processed_data(processed_data)
        
        # 打印统计
        self._print_statistics()
        
        return processed_data
    
    def _transform_api_item(self, api_item):
        """转换单条API数据"""
        # 基础信息
        url = self._safe_get(api_item, self.field_config['basic']['url'], default='', value_type=str)
        item_id = self._safe_get(api_item, self.field_config['basic']['item_id'], default=None, value_type=str)
        
        if not item_id:
            item_id = self._extract_id_from_url(url)
        
        title = self._safe_get(api_item, self.field_config['basic']['title'], default='', value_type=str)
        
        # 提取各项数据
        parameters = self._extract_parameters(api_item)
        detail_images = self._extract_detail_images(api_item)
        reviews = self._extract_reviews(api_item)
        title_tags = self._extract_title_tags(api_item)
        
        # 组装结果
        result = {
            "url": url,
            "item_id": item_id,
            "title": title,
            
            "1_参数解析": {
                "原始参数": parameters,
                "标准化参数": {},
            },
            "2_详情图链接列表": detail_images.get('urls', []),
            "3_详情图归档结果": detail_images.get('local_paths', []),
            "4_详情图特征提取结果": {},
            "5_评价信息": reviews,
            "6_title标签": title_tags,
            
            "_meta": {
                "数据来源": "八爪鱼API",
                "处理时间": datetime.now().isoformat(),
                "数据完整性": {
                    "有参数": len(parameters) > 0,
                    "参数数量": len(parameters),
                    "有图片": len(detail_images.get('urls', [])) > 0,
                    "图片数量": len(detail_images.get('urls', [])),
                    "有评价": len(reviews) > 0,
                    "有标签": len(title_tags) > 0,
                }
            }
        }
        
        return result
    
    def _extract_parameters(self, api_item):
        """提取参数"""
        parameters = {}
        
        for field in self.field_config['parameters']:
            value = self._safe_get(api_item, field, default=None, value_type=str)
            if value:
                parameters[field] = value
        
        if not parameters:
            self._record_missing_field('参数_全部缺失')
        
        return parameters
    
    def _extract_detail_images(self, api_item):
        """提取详情图"""
        result = {'urls': [], 'local_paths': []}
        
        for field_name in self.field_config['images']['urls']:
            urls = self._safe_get(api_item, field_name, default=None, value_type=list)
            if urls:
                result['urls'] = urls
                break
        
        if not result['urls']:
            self._record_missing_field('详情图链接')
        
        return result
    
    def _extract_reviews(self, api_item):
        """提取评价"""
        reviews = {}
        
        for target_name, possible_fields in self.field_config['reviews'].items():
            value = self._safe_get(api_item, possible_fields, default=None, value_type=str)
            if value:
                reviews[target_name] = value
        
        if not reviews:
            self._record_missing_field('评价信息')
        
        return reviews
    
    def _extract_title_tags(self, api_item):
        """提取标签"""
        tags = []
        
        for field_name in self.field_config['tags']['main']:
            tag_list = self._safe_get(api_item, field_name, default=None, value_type=list)
            if tag_list:
                tags.extend(tag_list)
                break
        
        for field_name in self.field_config['tags']['sales']:
            sell_count = self._safe_get(api_item, field_name, default=None)
            if sell_count:
                tags.append(f"已售 {sell_count}")
                break
        
        tags = list(set(tags))
        
        if not tags:
            self._record_missing_field('标签')
        
        return tags
    
    # ==================== 辅助函数 ====================
    
    def _extract_id_from_url(self, url):
        """从URL提取ID"""
        if not url:
            return 'unknown'
        
        import re
        match = re.search(r'id=(\d+)', url)
        return match.group(1) if match else 'unknown'
    
    def _save_processed_data(self, data):
        """保存处理后的数据"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = self.output_dir / f"processed_data_{timestamp}.json"
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 处理后数据已保存: {filename}")
        return filename
    
    def _print_statistics(self):
        """打印统计信息"""
        print(f"\n{'='*60}")
        print("📊 处理统计")
        print(f"{'='*60}")
        
        print(f"总计: {self.stats['total_processed']} 条")
        print(f"成功: {self.stats['success_count']} 条")
        print(f"失败: {self.stats['error_count']} 条")
        
        if self.stats['missing_fields']:
            print(f"\n⚠️  缺失字段统计:")
            for field, count in list(self.stats['missing_fields'].items())[:10]:
                percentage = count / self.stats['total_processed'] * 100
                print(f"  {field}: {count} 次 ({percentage:.1f}%)")


# ==================== 使用示例 ====================

if __name__ == "__main__":
    print("="*60)
    print("八爪鱼 API 连接器 - 完整版")
    print("="*60)
    
    # 初始化
    connector = BazhuayuAPIConnector(
        username='18945290917',  # 替换为你的账号
        password='usb12345',
        output_dir="output_api_final"
    )
    
    # 登录
    if not connector.login():
        print("登录失败，退出")
        exit(1)
    
    # 查看任务
    groups = connector.get_task_groups()
    
    if groups:
        # 使用第一个任务组的第一个任务（示例）
        task_group_id = groups[0]['taskGroupId']
        tasks = connector.get_tasks_in_group(task_group_id)
        
        if tasks:
            task_id = tasks[0]['taskId']
            print(f"\n将使用任务: {task_id}")
    
    # 或直接指定任务ID
    task_id = "your_task_id"  # 替换为你的任务ID
    
    # 要采集的商品URL
    product_urls = [
        "https://item.taobao.com/item.htm?id=5016445389",
        "https://detail.tmall.com/item.htm?id=5025317883",
        "https://item.taobao.com/item.htm?id=2490336716",
    ]
    
    # 开始采集
    print("\n开始采集...")
    raw_data = connector.scrape_products(
        task_id=task_id,
        product_urls=product_urls,
        action_id="loop_url",  # 替换为实际的 actionId
        clear_old=True
    )
    
    # 转换数据
    if raw_data:
        processed_data = connector.transform_to_course_format(raw_data)
        
        print("\n" + "="*60)
        print("✅ 全部完成！")
        print(f"   原始数据: {len(raw_data)} 条")
        print(f"   处理后: {len(processed_data)} 条")
        print(f"   输出目录: {connector.output_dir}")
        print("="*60)
