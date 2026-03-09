# 🚀 快速启动指南

## 第一步：环境准备

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 准备数据
将你的2000条商品JSON文件放入 `raw_data/` 目录：
```bash
mkdir raw_data
# 将JSON文件复制到 raw_data/ 目录
```

### 3. 检查环境
```bash
python main.py
# 选择 7 - 检查环境
```

---

## 第二步：测试阶段（重要！）

### 1. 快速测试单个商品
```bash
python main.py
# 选择 1 - 快速测试
```

**检查点**：
- ✅ OCR是否正常工作？
- ✅ 成分是否成功提取？
- ✅ 是否匹配到核心成分？

如果失败，检查：
- API密钥是否正确
- 网络连接是否正常
- 详情图是否能下载

### 2. 批量处理50条
```bash
python main.py
# 选择 2 - 批量处理50条
```

**预计时间**：3-4小时

### 3. 分析结果
```bash
python main.py
# 选择 3 - 分析50条处理结果
```

**关键指标**：
- OCR成功率 ≥ 90%
- 成分提取成功率 ≥ 85%
- 知识库匹配覆盖 ≥ 60%

---

## 第三步：调整优化（如果需要）

如果第二步某些指标不达标：

### OCR成功率低
- 检查图片URL是否有效
- 检查网络稳定性
- 增加重试机制

### 成分提取失败
- 查看 `ocr_raw_texts` 确认是否有成分信息
- 优化成分提取提示词（修改 `enhanced_product_extractor.py` 中的 `extract_ingredients` 方法）

### 匹配率低
- **这是正常的**！不是所有商品都含核心成分
- 可以扩展别名映射表（修改 `_build_alias_map` 方法）

---

## 第四步：正式处理500条

确认测试结果达标后：

```bash
python main.py
# 选择 4 - 批量处理500条
```

**预计时间**：8-10小时

**建议**：
- 在服务器上运行
- 使用 `nohup` 或 `screen` 后台运行
- 定期检查进度

```bash
# 后台运行示例
nohup python main.py > processing.log 2>&1 &
```

---

## 第五步：最终质量评估

```bash
python main.py
# 选择 5 - 分析500条处理结果
```

查看生成的报告，确认达到课题指标。

---

## 📋 文件说明

| 文件 | 说明 |
|------|------|
| `main.py` | 主程序入口 |
| `enhanced_product_extractor.py` | 核心提取器 |
| `quality_analyzer.py` | 质量分析工具 |
| `quick_test.py` | 快速测试脚本 |
| `config.py` | 配置文件 |
| `core_28_ingredients_knowledge_base.json` | 核心知识库 |
| `requirements.txt` | 依赖包列表 |

---

## 🆘 常见问题

### Q: API调用超时
A: 增加 `config.py` 中的 `API_SLEEP_INTERVAL`

### Q: 图片下载失败
A: 检查网络，可能需要代理

### Q: 内存不足
A: 减少 `max_files` 参数，分批处理

### Q: 如何跳过已处理的文件
A: 查看 README.md 中的"高级用法"部分

---

## 📞 获取帮助

1. 查看详细文档：`README.md`
2. 检查配置：运行 `main.py` 选择 6
3. 检查环境：运行 `main.py` 选择 7

---

## ✅ 验收清单

完成以下检查后可提交：

- [ ] 50条测试达标
- [ ] 500条正式处理完成
- [ ] 质量报告生成
- [ ] 抽检10个样本验证准确性
- [ ] 课题指标全部达标
