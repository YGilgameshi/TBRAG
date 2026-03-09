# skincare_knowledge_base.py
# 护肤品垂类 - 专业知识库

"""
护肤品专业知识库
包含：用户需求映射、成分功效、使用标准、权威来源
"""


# ==================== 1. 用户需求 → 属性映射 ====================

USER_NEED_TO_ATTRIBUTES = {
    "保湿补水": {
        "attributes": ["深层保湿", "锁水能力", "水润度"],
        "description": "皮肤干燥、缺水、起皮"
    },
    
    "美白淡斑": {
        "attributes": ["美白提亮", "淡化色斑", "均匀肤色"],
        "description": "肤色暗沉、色斑、晒黑"
    },
    
    "抗衰老": {
        "attributes": ["抗氧化", "紧致提拉", "淡化细纹"],
        "description": "皮肤松弛、细纹、衰老"
    },
    
    "控油祛痘": {
        "attributes": ["控油清爽", "祛痘消炎", "收缩毛孔"],
        "description": "油性皮肤、痘痘、毛孔粗大"
    },
    
    "敏感肌": {
        "attributes": ["温和不刺激", "舒缓镇静", "修护屏障"],
        "description": "皮肤敏感、泛红、刺痛"
    },
    
    "修复屏障": {
        "attributes": ["修护皮肤屏障", "增强耐受性", "抗炎舒敏"],
        "description": "屏障受损、易过敏、刷酸后"
    }
}


# ==================== 2. 属性 → 成分映射（AVP核心）====================

ATTRIBUTE_TO_INGREDIENTS = {
    # 保湿类
    "深层保湿": {
        "core_ingredients": [
            {
                "name": "玻尿酸",
                "english": "Hyaluronic Acid / Sodium Hyaluronate",
                "concentration": "≥0.5%",
                "optimal": "1-2%",
                "function": "小分子玻尿酸深层补水，大分子玻尿酸表层锁水",
                "note": "分子量越小，渗透越深"
            },
            {
                "name": "神经酰胺",
                "english": "Ceramide",
                "types": ["Ceramide NP", "Ceramide AP", "Ceramide EOP"],
                "concentration": "≥0.2%",
                "function": "修复皮肤屏障，长效锁水",
                "note": "3种神经酰胺组合效果最佳"
            },
            {
                "name": "角鲨烷",
                "english": "Squalane",
                "concentration": "2-5%",
                "function": "类人体皮脂，封闭性保湿，亲肤性好",
                "note": "建议选植物来源（如橄榄、甘蔗）"
            },
            {
                "name": "甘油",
                "english": "Glycerin",
                "concentration": "5-10%",
                "function": "基础保湿，吸湿剂",
                "note": "浓度过高会粘腻"
            }
        ],
        "avoid_ingredients": ["酒精（高浓度）", "香精（高含量）"]
    },
    
    # 美白类
    "美白提亮": {
        "core_ingredients": [
            {
                "name": "烟酰胺",
                "english": "Niacinamide",
                "concentration": "≥3%",
                "optimal": "4-5%",
                "function": "抑制黑色素传递，提亮肤色",
                "note": "≥5%可能刺激敏感肌，建议从3%开始"
            },
            {
                "name": "维生素C",
                "english": "Vitamin C / Ascorbic Acid",
                "types": ["抗坏血酸", "抗坏血酸葡糖苷", "乙基抗坏血酸"],
                "concentration": "5-20%",
                "function": "抗氧化，抑制黑色素合成",
                "note": "需要密封避光保存，选稳定型衍生物"
            },
            {
                "name": "传明酸",
                "english": "Tranexamic Acid",
                "concentration": "2-3%",
                "function": "阻断黑色素生成通路，淡化色斑",
                "note": "温和有效，适合敏感肌"
            },
            {
                "name": "熊果苷",
                "english": "Arbutin",
                "types": ["α-熊果苷", "β-熊果苷"],
                "concentration": "1-3%",
                "function": "抑制酪氨酸酶活性",
                "note": "α-熊果苷效果更好但价格高"
            },
            {
                "name": "377",
                "english": "Phenylethyl Resorcinol",
                "concentration": "0.5-1%",
                "function": "强效美白，抑制黑色素生成",
                "note": "资生堂专利成分"
            }
        ],
        "avoid_ingredients": ["对苯二酚（国内禁用）", "氢醌"]
    },
    
    # 抗衰老类
    "抗氧化": {
        "core_ingredients": [
            {
                "name": "视黄醇",
                "english": "Retinol / Vitamin A",
                "types": ["A醇", "A醛", "A酯"],
                "concentration": "0.1-1%",
                "function": "促进胶原蛋白生成，改善细纹",
                "note": "建立耐受，孕期禁用，需要防晒"
            },
            {
                "name": "玻色因",
                "english": "Pro-Xylane",
                "concentration": "3%",
                "function": "促进透明质酸和胶原蛋白合成",
                "note": "欧莱雅专利，温和抗老"
            },
            {
                "name": "虾青素",
                "english": "Astaxanthin",
                "concentration": "0.1-0.5%",
                "function": "强抗氧化能力，是维E的1000倍",
                "note": "需要配合油脂使用"
            },
            {
                "name": "白藜芦醇",
                "english": "Resveratrol",
                "concentration": "0.5-1%",
                "function": "抗氧化，抗衰老",
                "note": "需要稳定配方"
            },
            {
                "name": "六胜肽",
                "english": "Acetyl Hexapeptide-8",
                "concentration": "2-10%",
                "function": "舒缓表情纹，类肉毒效果",
                "note": "需要持续使用"
            }
        ],
        "synergy": ["A醇 + 烟酰胺", "抗氧化剂 + 防晒"]
    },
    
    # 控油祛痘类
    "控油清爽": {
        "core_ingredients": [
            {
                "name": "水杨酸",
                "english": "Salicylic Acid / BHA",
                "concentration": "0.5-2%",
                "optimal": "2%",
                "function": "溶解角质，疏通毛孔，控油",
                "note": "脂溶性，可以深入毛孔，敏感肌慎用"
            },
            {
                "name": "烟酰胺",
                "english": "Niacinamide",
                "concentration": "4-5%",
                "function": "控制皮脂分泌，收缩毛孔",
                "note": "控油效果在3-4周显现"
            },
            {
                "name": "锌",
                "english": "Zinc PCA",
                "concentration": "1-2%",
                "function": "抑制皮脂分泌，抗菌",
                "note": "适合油痘肌"
            }
        ],
        "avoid_ingredients": ["矿物油", "厚重油脂", "致痘成分"]
    },
    
    "祛痘消炎": {
        "core_ingredients": [
            {
                "name": "水杨酸",
                "english": "Salicylic Acid",
                "concentration": "2%",
                "function": "疏通毛孔，溶解粉刺",
                "note": "适合黑头白头粉刺"
            },
            {
                "name": "果酸",
                "english": "AHA / Glycolic Acid",
                "concentration": "5-10%",
                "function": "剥脱角质，改善痘印",
                "note": "建立耐受，需要防晒"
            },
            {
                "name": "壬二酸",
                "english": "Azelaic Acid",
                "concentration": "10-20%",
                "function": "抗菌消炎，淡化痘印",
                "note": "适合敏感肌，多功能"
            },
            {
                "name": "茶树精油",
                "english": "Tea Tree Oil",
                "concentration": "1-5%",
                "function": "天然抗菌消炎",
                "note": "可能致敏，需要稀释"
            },
            {
                "name": "积雪草提取物",
                "english": "Centella Asiatica",
                "concentration": "1-5%",
                "function": "消炎镇静，促进伤口愈合",
                "note": "温和有效"
            }
        ],
        "note": "严重痘痘建议就医，使用处方药"
    },
    
    # 敏感肌修复类
    "温和不刺激": {
        "core_ingredients": [
            {
                "name": "神经酰胺",
                "english": "Ceramide",
                "concentration": "≥0.2%",
                "function": "修复屏障，减少敏感",
                "note": "敏感肌必备"
            },
            {
                "name": "积雪草提取物",
                "english": "Centella Asiatica",
                "concentration": "≥1%",
                "function": "镇静舒缓，抗炎",
                "note": "四大舒敏成分之一"
            },
            {
                "name": "红没药醇",
                "english": "Bisabolol",
                "concentration": "0.1-0.5%",
                "function": "抗炎舒敏，促进修复",
                "note": "洋甘菊提取物"
            },
            {
                "name": "马齿苋提取物",
                "english": "Portulaca Oleracea Extract",
                "concentration": "1-3%",
                "function": "舒缓镇静，抗氧化",
                "note": "中草药传统舒敏成分"
            },
            {
                "name": "燕麦提取物",
                "english": "Oat Extract / Colloidal Oatmeal",
                "concentration": "1-5%",
                "function": "舒缓止痒，保湿",
                "note": "适合湿疹、敏感"
            }
        ],
        "avoid_ingredients": [
            "酒精（高浓度）", "香精", "色素", 
            "MIT/CMIT防腐剂", "SLS/SLES表活",
            "果酸（高浓度）", "A醇"
        ]
    },
    
    "修护皮肤屏障": {
        "core_ingredients": [
            {
                "name": "神经酰胺组合",
                "english": "Ceramide Complex",
                "types": ["Ceramide 1, 3, 6-II"],
                "concentration": "2-5%",
                "function": "重建皮肤脂质屏障",
                "note": "CeraVe黄金配比"
            },
            {
                "name": "角鲨烷",
                "english": "Squalane",
                "concentration": "3-5%",
                "function": "封闭性保湿，修复屏障",
                "note": "类人体皮脂"
            },
            {
                "name": "泛醇",
                "english": "Panthenol / Pro-Vitamin B5",
                "concentration": "2-5%",
                "function": "促进屏障修复，保湿",
                "note": "维生素B5前体"
            },
            {
                "name": "依克多因",
                "english": "Ectoin",
                "concentration": "0.5-2%",
                "function": "保护细胞膜，抗炎",
                "note": "极端环境保护因子"
            }
        ],
        "protocol": "简化护肤流程，避免过度清洁和刷酸"
    }
}


# ==================== 3. 产品类型知识 ====================

PRODUCT_TYPES = {
    "洁面": {
        "description": "清洁皮肤表面的污垢和油脂",
        "recommendations": {
            "干性/敏感肌": "氨基酸洁面，温和不紧绷",
            "油性/痘痘肌": "皂基洁面或水杨酸洁面，清洁力强",
            "混合肌": "早晚分开，早上清水或氨基酸，晚上皂基"
        },
        "key_ingredients": ["氨基酸表活", "皂基", "SLS/SLES"],
        "usage": "早晚各一次，敏感肌早上可清水"
    },
    
    "水乳": {
        "description": "基础保湿和营养",
        "recommendations": {
            "干性肌": "选择滋润型，含神经酰胺、角鲨烷",
            "油性肌": "选择清爽型，含烟酰胺、控油成分",
            "敏感肌": "选择舒缓型，成分简单，无香精酒精"
        },
        "usage": "洁面后使用，先水后乳"
    },
    
    "精华": {
        "description": "针对特定问题的高浓度功效成分",
        "types": {
            "保湿精华": "玻尿酸、B5",
            "美白精华": "烟酰胺、VC、377",
            "抗老精华": "A醇、玻色因、六胜肽",
            "修复精华": "神经酰胺、积雪草"
        },
        "usage": "水后精华，一般1-2种即可，避免叠加太多"
    },
    
    "面霜": {
        "description": "最后一步，封闭锁水",
        "recommendations": {
            "干性肌": "厚重面霜，含神经酰胺、角鲨烷",
            "油性肌": "清爽乳液或凝霜",
            "敏感肌": "简单配方，修复型面霜"
        },
        "usage": "护肤最后一步"
    },
    
    "防晒": {
        "description": "最重要的抗老步骤",
        "types": {
            "化学防晒": "质地轻薄，但可能刺激",
            "物理防晒": "温和，但可能泛白厚重",
            "物化结合": "平衡效果和肤感"
        },
        "key_points": [
            "SPF ≥30, PA+++以上",
            "足量使用：面部约1元硬币大小",
            "每2-3小时补涂",
            "不分阴晴，365天使用"
        ],
        "usage": "护肤最后一步，出门前15分钟"
    }
}


# ==================== 4. 肤质分类知识 ====================

SKIN_TYPES = {
    "干性肌": {
        "characteristics": ["皮肤紧绷", "易起皮", "毛孔细腻", "易长细纹"],
        "needs": ["深层保湿", "长效锁水", "修复屏障"],
        "recommended_ingredients": [
            "玻尿酸", "神经酰胺", "角鲨烷", "甘油",
            "乳木果油", "荷荷巴油"
        ],
        "avoid": ["皂基洁面", "高浓度酒精", "强力清洁"],
        "routine": [
            "温和氨基酸洁面",
            "保湿化妆水",
            "保湿精华（玻尿酸/B5）",
            "滋润面霜",
            "防晒"
        ]
    },
    
    "油性肌": {
        "characteristics": ["易出油", "毛孔粗大", "T区油腻", "易长痘"],
        "needs": ["控油", "收缩毛孔", "清爽保湿"],
        "recommended_ingredients": [
            "烟酰胺", "水杨酸", "锌", "茶树",
            "清爽型玻尿酸"
        ],
        "avoid": ["厚重油脂", "致痘成分", "矿物油"],
        "routine": [
            "皂基洁面或水杨酸洁面",
            "控油爽肤水",
            "烟酰胺精华",
            "清爽乳液或凝霜",
            "清爽防晒"
        ]
    },
    
    "混合肌": {
        "characteristics": ["T区油两颊干", "毛孔不均匀"],
        "needs": ["分区护理", "水油平衡"],
        "recommended_ingredients": [
            "烟酰胺", "玻尿酸", "神经酰胺"
        ],
        "routine": [
            "温和洁面",
            "平衡型化妆水",
            "轻薄精华",
            "T区清爽，两颊滋润",
            "防晒"
        ]
    },
    
    "敏感肌": {
        "characteristics": ["易泛红", "刺痛", "不耐受", "屏障受损"],
        "needs": ["舒缓镇静", "修复屏障", "温和保湿"],
        "recommended_ingredients": [
            "神经酰胺", "积雪草", "红没药醇",
            "马齿苋", "燕麦", "依克多因"
        ],
        "avoid": [
            "酒精", "香精", "色素", "防腐剂MIT/CMIT",
            "果酸", "A醇", "高浓度烟酰胺"
        ],
        "routine": [
            "极简护肤",
            "温和洁面",
            "舒缓化妆水",
            "修复精华",
            "屏障修复面霜",
            "温和防晒"
        ]
    }
}


# ==================== 5. 使用顺序和注意事项 ====================

SKINCARE_PROTOCOL = {
    "早间护肤": [
        "1. 清水洗脸或温和洁面",
        "2. 化妆水",
        "3. 精华（如VC精华）",
        "4. 乳液/面霜",
        "5. 防晒（必须！）"
    ],
    
    "晚间护肤": [
        "1. 卸妆（如有化妆/防晒）",
        "2. 洁面",
        "3. 化妆水",
        "4. 精华（如A醇、美白精华）",
        "5. 乳液/面霜",
        "6. 面部护理油（可选）"
    ],
    
    "成分配伍禁忌": {
        "不建议同时使用": [
            "A醇 + 果酸/水杨酸（易刺激）",
            "A醇 + VC（可能失活，建议分开早晚用）",
            "烟酰胺 + 果酸（低pH环境下可能转化为烟酸刺激）"
        ],
        "可以叠加": [
            "烟酰胺 + VC（需要耐受）",
            "烟酰胺 + 玻尿酸",
            "神经酰胺 + 任何成分",
            "防晒 + 任何成分"
        ]
    },
    
    "刷酸注意事项": [
        "建立耐受：从低浓度开始，从少量开始",
        "刷酸期间加强保湿和防晒",
        "敏感肌慎用，建议先在耳后测试",
        "不要多种酸叠加",
        "刷酸后不要马上用A醇",
        "出现刺痛、泛红严重要停用"
    ],
    
    "A醇使用建议": [
        "从低浓度开始（0.1%）",
        "建立耐受：第1周1-2次，第2周3-4次",
        "晚上使用，早上加强防晒",
        "避开眼周",
        "配合保湿，减少刺激",
        "孕期和哺乳期禁用",
        "出现爆痘、脱皮是正常现象（建立耐受期）",
        "严重不耐受要停用"
    ]
}


# ==================== 6. 权威来源和标准 ====================

AUTHORITATIVE_SOURCES = {
    "法规标准": [
        {
            "name": "化妆品安全技术规范（2015年版）",
            "source": "国家药品监督管理局",
            "content": "规定化妆品禁限用成分、浓度限制、安全要求"
        },
        {
            "name": "化妆品监督管理条例",
            "year": "2020",
            "source": "国务院",
            "content": "化妆品生产、经营、监管法规"
        }
    ],
    
    "专业文献": [
        "《皮肤科学》期刊",
        "《临床皮肤科杂志》",
        "美国皮肤病学会（AAD）指南",
        "欧洲皮肤病与性病学会（EADV）"
    ],
    
    "成分数据库": [
        "Paula's Choice成分字典",
        "CosDNA化妆品成分分析",
        "美丽修行APP",
        "EWG化妆品数据库"
    ]
}


# ==================== 7. 常见问题Q&A ====================

COMMON_QA = {
    "Q: 护肤品能去痘印吗？": {
        "A": "可以淡化，但需要时间。推荐成分：烟酰胺、VC、传明酸、果酸、A醇。配合防晒效果更好。严重痘印建议医美。"
    },
    
    "Q: 平价护肤品有用吗？": {
        "A": "有用！护肤品核心是成分和浓度，不是价格。很多平价品牌（如CeraVe、理肤泉、薇诺娜）成分优秀，性价比高。"
    },
    
    "Q: 需要每天敷面膜吗？": {
        "A": "不需要。每周2-3次足够。天天敷可能过度水合，破坏屏障。敷面膜后要用乳液/面霜锁水。"
    },
    
    "Q: 护肤品要换着用吗？": {
        "A": "不需要。皮肤不会'耐受'好的产品。找到适合的就坚持用。但季节变化可以调整（夏天清爽，冬天滋润）。"
    },
    
    "Q: 孕期可以用什么护肤品？": {
        "A": "避免：A醇、水杨酸、精油。可以用：基础保湿（玻尿酸、神经酰胺）、物理防晒、烟酰胺（低浓度）。"
    }
}


# ==================== 导出函数 ====================

def get_skincare_knowledge_texts():
    """
    将所有专业知识转换为RAG可用的文本格式
    
    Returns:
        list: 格式化的知识文本列表
    """
    texts = []
    
    # 1. 用户需求映射
    for need, info in USER_NEED_TO_ATTRIBUTES.items():
        text = f"""
【用户需求】{need}
适用情况：{info['description']}
对应属性：{', '.join(info['attributes'])}
来源：专业护肤知识库
"""
        texts.append(text.strip())
    
    # 2. 属性成分映射
    for attribute, data in ATTRIBUTE_TO_INGREDIENTS.items():
        ingredient_details = []
        for ing in data.get('core_ingredients', []):
            detail = f"- {ing['name']}（{ing['english']}）"
            if 'concentration' in ing:
                detail += f"，推荐浓度：{ing['concentration']}"
            if 'optimal' in ing:
                detail += f"，最佳浓度：{ing['optimal']}"
            detail += f"\n  作用：{ing['function']}"
            if 'note' in ing:
                detail += f"\n  注意：{ing['note']}"
            ingredient_details.append(detail)
        
        text = f"""
【属性】{attribute}

核心成分：
{chr(10).join(ingredient_details)}

{'避免成分：' + ', '.join(data.get('avoid_ingredients', [])) if data.get('avoid_ingredients') else ''}
来源：化妆品安全技术规范、专业文献
"""
        texts.append(text.strip())
    
    # 3. 肤质知识
    for skin_type, info in SKIN_TYPES.items():
        text = f"""
【肤质类型】{skin_type}

特征：{', '.join(info['characteristics'])}
护理需求：{', '.join(info['needs'])}
推荐成分：{', '.join(info['recommended_ingredients'])}
避免成分：{', '.join(info.get('avoid', []))}

护肤流程：
{chr(10).join(info['routine'])}

来源：皮肤科专业知识
"""
        texts.append(text.strip())
    
    # 4. 产品类型
    for product, info in PRODUCT_TYPES.items():
        text = f"""
【产品类型】{product}

定义：{info['description']}
使用方法：{info.get('usage', '')}

来源：专业护肤指南
"""
        texts.append(text.strip())
    
    # 5. 护肤流程
    text = f"""
【早间护肤流程】
{chr(10).join(SKINCARE_PROTOCOL['早间护肤'])}

【晚间护肤流程】
{chr(10).join(SKINCARE_PROTOCOL['晚间护肤'])}

【成分配伍禁忌】
不建议同时使用：
{chr(10).join('- ' + x for x in SKINCARE_PROTOCOL['成分配伍禁忌']['不建议同时使用'])}

可以叠加：
{chr(10).join('- ' + x for x in SKINCARE_PROTOCOL['成分配伍禁忌']['可以叠加'])}

来源：皮肤科医生建议
"""
    texts.append(text.strip())
    
    # 6. 常见问题
    for question, answer in COMMON_QA.items():
        text = f"""
{question}

{answer['A']}

来源：专业护肤咨询
"""
        texts.append(text.strip())
    
    return texts


def get_attribute_list():
    """获取所有属性列表（用于评估）"""
    attributes = set()
    for need_info in USER_NEED_TO_ATTRIBUTES.values():
        attributes.update(need_info['attributes'])
    return list(attributes)


def get_avp_list():
    """获取所有AVP对（用于评估）"""
    avps = []
    for attribute, data in ATTRIBUTE_TO_INGREDIENTS.items():
        for ing in data.get('core_ingredients', []):
            avp = {
                'attribute': attribute,
                'ingredient': ing['name'],
                'concentration': ing.get('concentration', ''),
                'function': ing['function']
            }
            avps.append(avp)
    return avps


if __name__ == "__main__":
    # 测试：输出知识库统计
    texts = get_skincare_knowledge_texts()
    print(f"护肤品专业知识库统计：")
    print(f"  总知识条数：{len(texts)}")
    print(f"  用户需求类型：{len(USER_NEED_TO_ATTRIBUTES)}")
    print(f"  属性-成分映射：{len(ATTRIBUTE_TO_INGREDIENTS)}")
    print(f"  肤质类型：{len(SKIN_TYPES)}")
    print(f"  产品类型：{len(PRODUCT_TYPES)}")
    print(f"\n属性列表：", get_attribute_list())
    print(f"\nAVP总数：{len(get_avp_list())}")
    
    # 输出示例知识
    print("\n" + "="*60)
    print("示例知识（前3条）：")
    print("="*60)
    for i, text in enumerate(texts[:3], 1):
        print(f"\n[知识 {i}]\n{text}")
