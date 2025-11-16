#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import json
import logging
import configparser
import time
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename
import pandas as pd
import csv
import mysql.connector
from mysql.connector import Error
from openpyxl.styles import Font, Alignment, Border, Side
from openai import OpenAI

# COS相关
from qcloud_cos import CosConfig
from qcloud_cos import CosS3Client

# 相似度分析
from similarity_analyzer_offline import OfflineProductSimilarityAnalyzer
from vector_db_manager import VectorDBManager
from quote_generator import QuoteGenerator

# 设置日志
logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# 配置CORS - 允许所有来源的跨域请求
CORS(app,
     origins=['*'],  # 允许所有来源
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],  # 允许的HTTP方法
     allow_headers=['Content-Type', 'Authorization', 'X-Requested-With'],  # 允许的请求头
     supports_credentials=False  # 当origins=['*']时，必须设为False
)

# 全局变量
cos_client = None
similarity_analyzer = None
config = None
db_connection = None
openai_client = None
vector_manager = None

# 数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '02210818',
    'database': 'quotation_system',
    'charset': 'utf8mb4'
}

def get_db_connection():
    """获取数据库连接"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        logger.error(f"数据库连接失败: {e}")
        return None

def init_openai_client():
    """初始化OpenAI客户端"""
    global openai_client
    try:
        openai_client = OpenAI(
            api_key="sk-01f0ae598ab64988b67a124e21036831",
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
        logger.info("OpenAI客户端初始化成功")
        return openai_client
    except Exception as e:
        logger.error(f"OpenAI客户端初始化失败: {e}")
        return None

def init_vector_manager():
    """初始化向量数据库管理器"""
    global vector_manager
    try:
        from vector_db_manager import VectorDBManager
        vector_manager = VectorDBManager(DB_CONFIG)
        logger.info("向量数据库管理器初始化成功")
        return vector_manager
    except Exception as e:
        logger.error(f"向量数据库管理器初始化失败: {e}")
        return None

def enhance_search_with_features(vector_results, analyzed_features):
    """
    基于产品特征增强向量搜索结果

    Args:
        vector_results: 向量搜索的结果列表
        analyzed_features: 分析得到的图片特征

    Returns:
        增强后的结果列表，包含重新计算的相似度分数
    """
    try:
        # 获取向量搜索结果对应的产品特征
        connection = get_db_connection()
        if not connection:
            logger.error("数据库连接失败")
            return vector_results

        cursor = connection.cursor(dictionary=True)

        # 构建产品ID列表
        product_ids = [str(result['product_id']) for result in vector_results]
        placeholders = ','.join(['%s'] * len(product_ids))

        sql = f"""
        SELECT id, image_features
        FROM products
        WHERE id IN ({placeholders})
        AND image_features IS NOT NULL
        """

        cursor.execute(sql, product_ids)
        products_features = cursor.fetchall()
        cursor.close()
        connection.close()

        # 创建产品特征映射
        features_map = {}
        for product in products_features:
            try:
                if isinstance(product['image_features'], str):
                    features_map[product['id']] = json.loads(product['image_features'])
                else:
                    features_map[product['id']] = product['image_features']
            except (json.JSONDecodeError, TypeError):
                logger.warning(f"产品 {product['id']} 的特征数据解析失败")
                continue

        # 对每个向量搜索结果进行特征匹配增强
        enhanced_results = []

        for vector_result in vector_results:
            product_id = vector_result['product_id']
            vector_score = vector_result['similarity_score']

            # 获取产品特征
            product_features = features_map.get(product_id)
            if not product_features:
                # 如果没有特征数据，保持原始向量分数但降权
                enhanced_score = vector_score * 0.5
                feature_score = 0.0
            else:
                # 严格检查total_ports匹配
                analyzed_total_ports = analyzed_features.get('interfaces', {}).get('total_ports')
                product_total_ports = product_features.get('interfaces', {}).get('total_ports')

                # 如果total_ports不匹配，直接筛掉
                if (analyzed_total_ports is not None and
                    product_total_ports is not None and
                    analyzed_total_ports != product_total_ports):
                    logger.info(f"产品 {product_id} 因total_ports不匹配被筛掉: 分析={analyzed_total_ports}, 产品={product_total_ports}")
                    continue  # 跳过这个产品

                # 计算特征相似度
                feature_score = calculate_feature_similarity(analyzed_features, product_features)

                # 混合向量相似度和特征相似度
                # 调整权重：向量相似度权重40%，特征相似度权重60%
                # 这样可以让特征匹配更好的产品（如BA10）排名更高
                enhanced_score = vector_score * 0.2 + feature_score * 0.8

            enhanced_results.append({
                'product_id': product_id,
                'vector_score': vector_score,
                'feature_score': feature_score,
                'enhanced_score': enhanced_score,
                'metadata': vector_result.get('metadata', {})
            })

        # 按增强分数排序
        enhanced_results.sort(key=lambda x: x['enhanced_score'], reverse=True)

        # 设置筛选阈值，但不限制数量
        enhancement_threshold = 0.3  # 稍微提高阈值确保质量
        filtered_results = [r for r in enhanced_results if r['enhanced_score'] > enhancement_threshold]

        logger.info(f"特征增强：原始 {len(vector_results)} 个结果，total_ports筛选后 {len(enhanced_results)} 个，最终 {len(filtered_results)} 个符合阈值的结果")

        return filtered_results

    except Exception as e:
        logger.error(f"特征增强失败: {e}")
        # 如果增强失败，返回原始结果
        return vector_results

def calculate_feature_similarity(analyzed_features, product_features):
    """
    计算特征相似度（优化版本）

    Args:
        analyzed_features: 分析得到的图片特征
        product_features: 产品的存储特征

    Returns:
        特征相似度分数 (0-1)，如果total_ports不匹配返回0
    """
    try:
        # 首先检查total_ports是否匹配（严格要求）
        analyzed_total_ports = analyzed_features.get('interfaces', {}).get('total_ports')
        product_total_ports = product_features.get('interfaces', {}).get('total_ports')

        if (analyzed_total_ports is not None and
            product_total_ports is not None and
            analyzed_total_ports != product_total_ports):
            # total_ports不匹配，直接返回0
            return 0.0

        similarity_score = 0.0
        max_possible_score = 0.0

        # 1. 产品类别匹配（权重：40%，最重要）
        analyzed_category = analyzed_features.get('basic_info', {}).get('product_category', '').lower()
        product_category = product_features.get('basic_info', {}).get('product_category', '').lower()
        category_weight = 0.4
        max_possible_score += category_weight

        if analyzed_category and product_category:
            if analyzed_category == product_category:
                similarity_score += category_weight  # 完全匹配
            elif analyzed_category in product_category or product_category in analyzed_category:
                similarity_score += category_weight * 0.7  # 部分匹配
            elif (any(keyword in product_category for keyword in ['线', '充电', '数据', '音频'] if keyword in analyzed_category) or
                  any(keyword in analyzed_category for keyword in ['线', '充电', '数据', '音频'] if keyword in product_category) or
                  ('转接头' in analyzed_category and any(keyword in product_category for keyword in ['线', '音频'])) or
                  ('转接头' in product_category and any(keyword in analyzed_category for keyword in ['线', '音频']))):
                similarity_score += category_weight * 0.6  # 相关匹配（提高分数）

        # 2. 接口类型匹配（权重：30%，很重要）
        analyzed_input = analyzed_features.get('interfaces', {}).get('input_interface', '').lower()
        product_input = product_features.get('interfaces', {}).get('input_interface', '').lower()
        interface_weight = 0.3
        max_possible_score += interface_weight

        if analyzed_input and product_input:
            if analyzed_input == product_input:
                similarity_score += interface_weight  # 完全匹配
            elif analyzed_input in product_input or product_input in analyzed_input:
                similarity_score += interface_weight * 0.8  # 部分匹配
            elif any(keyword in product_input for keyword in ['type-c', 'usb', 'lightning'] if keyword in analyzed_input):
                similarity_score += interface_weight * 0.6  # 相关匹配

        # 3. 颜色匹配（权重：15%，中等重要）
        analyzed_color = analyzed_features.get('appearance', {}).get('main_color', '').lower()
        product_color = product_features.get('appearance', {}).get('main_color', '').lower()
        color_weight = 0.15
        max_possible_score += color_weight

        if analyzed_color and product_color:
            if analyzed_color == product_color:
                similarity_score += color_weight  # 完全匹配
            elif analyzed_color in product_color or product_color in analyzed_color:
                similarity_score += color_weight * 0.7  # 部分匹配

        # 4. 材质匹配（权重：10%，较重要）
        analyzed_material = analyzed_features.get('cable_properties', {}).get('outer_material', '').lower()
        product_material = product_features.get('cable_properties', {}).get('outer_material', '').lower()
        material_weight = 0.1
        max_possible_score += material_weight

        if analyzed_material and product_material:
            if analyzed_material == product_material:
                similarity_score += material_weight  # 完全匹配
            elif analyzed_material in product_material or product_material in analyzed_material:
                similarity_score += material_weight * 0.8  # 部分匹配

        # 5. 功能特性匹配（权重：5%，加分项）
        analyzed_functions = analyzed_features.get('functions', {})
        product_functions = product_features.get('functions', {})
        function_weight = 0.05
        max_possible_score += function_weight

        function_matches = 0
        function_total = 0

        # 检查快充支持
        if analyzed_functions.get('supports_fast_charging') is not None:
            function_total += 1
            if analyzed_functions.get('supports_fast_charging') == product_functions.get('supports_fast_charging'):
                function_matches += 1

        # 检查音频支持
        if analyzed_functions.get('supports_audio') is not None:
            function_total += 1
            if analyzed_functions.get('supports_audio') == product_functions.get('supports_audio'):
                function_matches += 1

        # 检查数据传输支持
        if analyzed_functions.get('supports_data_transfer') is not None:
            function_total += 1
            if analyzed_functions.get('supports_data_transfer') == product_functions.get('supports_data_transfer'):
                function_matches += 1

        if function_total > 0:
            similarity_score += function_weight * (function_matches / function_total)

        # 计算最终相似度（归一化到0-1范围）
        if max_possible_score > 0:
            final_score = similarity_score / max_possible_score
        else:
            final_score = 0.3  # 默认基础相似度

        # 确保相似度在合理范围内
        final_score = max(0.0, min(1.0, final_score))

        return final_score

    except Exception as e:
        logger.error(f"计算特征相似度失败: {e}")
        return 0.2

def calculate_similarity(analyzed_features, product):
    """计算图片特征与产品的相似度 - 兼容性保留函数"""
    # 这个函数保留用于向后兼容，实际使用 calculate_feature_similarity
    if not product.get('image_features'):
        return 0.2

    try:
        if isinstance(product['image_features'], str):
            product_features = json.loads(product['image_features'])
        else:
            product_features = product['image_features']
    except (json.JSONDecodeError, TypeError):
        return 0.2

    return calculate_feature_similarity(analyzed_features, product_features)

# 全局产品数据缓存
_product_cache = None
_cache_last_update = None

def load_all_products():
    """加载所有产品数据到内存"""
    global _product_cache, _cache_last_update

    try:
        connection = get_db_connection()
        if not connection:
            return []

        cursor = connection.cursor(dictionary=True)

        # 获取所有销售中的产品基本信息（不包含image_features）
        sql = """
        SELECT id, product_name, main_type, sub_model, form_classification,
               chip_config, product_params, main_color, input_interface,
               output_interfaces, cable_material, supports_fast_charging, supports_audio
        FROM products
        WHERE sales_status LIKE '%销售中%'
        ORDER BY updated_at DESC
        """

        cursor.execute(sql)
        products = cursor.fetchall()

        cursor.close()
        connection.close()

        # 更新缓存
        _product_cache = products
        _cache_last_update = time.time()

        logger.info(f"加载了 {len(products)} 个产品到缓存")
        return products

    except Exception as e:
        logger.error(f"加载产品数据失败: {e}")
        return []

def get_cached_products():
    """获取缓存的产品数据，如果缓存过期则重新加载"""
    global _product_cache, _cache_last_update

    # 缓存有效期：3分钟
    cache_timeout = 180
    current_time = time.time()

    if (_product_cache is None or
        _cache_last_update is None or
        current_time - _cache_last_update > cache_timeout):
        logger.info("产品缓存过期，重新加载")
        return load_all_products()

    return _product_cache

def ai_intelligent_search(user_query, limit=10):
    """
    基于AI的智能产品搜索
    让大模型根据用户输入和产品数据直接匹配最合适的产品
    """
    try:
        # 获取产品数据
        products = get_cached_products()
        if not products:
            logger.error("无法获取产品数据")
            return []

        # 构建产品信息摘要给AI
        product_summaries = []
        for product in products:
            # 处理输出接口
            output_interfaces = product.get('output_interfaces', '[]')
            if isinstance(output_interfaces, str):
                try:
                    output_interfaces = json.loads(output_interfaces)
                except:
                    output_interfaces = []
            summary = {
                "id": product['id'],
                "name": product['product_name'],
                "type": product['main_type'],
                "model": product['sub_model'],
                "classification": product['form_classification'],
                "chip": product['chip_config'],
                "params": product['product_params'],
                "color": product['main_color'],
                "input": product['input_interface'],
                "outputs": output_interfaces,
                "material": product['cable_material'],
                "fast_charging": bool(product['supports_fast_charging']),
                "audio": bool(product['supports_audio']),
            }
            product_summaries.append(summary)

        # 构建AI提示词
        ai_prompt = f"""
你是一个专业的产品搜索专家。用户正在寻找产品，请根据用户的需求从产品列表中选择最匹配的产品。

用户查询: "{user_query}"

产品列表:
{json.dumps(product_summaries, ensure_ascii=False, indent=2)}

请严格按照以下JSON格式输出最匹配的产品ID列表（按匹配度从高到低排序）：
{{
  "matched_product_ids": [1, 5, 12],
  "reasoning": "匹配理由说明"
}}

匹配规则：
1. 形态分类、芯片配置、产品参数必须完全匹配
2. 考虑接口类型（Type-C、Lightning、3.5mm等）
3. 考虑功能特性（快充、音频、数据传输等）
4. 考虑颜色、材质等外观特征
5. 最多返回{limit}个产品ID
6. 只返回确实匹配的产品，不要强行凑数
7. 最终输出不需要输出```json```标签
"""

        # 输出调试信息 - 显示发送给AI的完整输入
        logger.info("=" * 80)
        logger.info("发送给AI的完整输入:")
        logger.info("=" * 80)
        logger.info(f"用户查询: {user_query}")
        logger.info(f"产品数量: {len(product_summaries)}")
        logger.info("产品列表预览 (前3个):")
        for i, product in enumerate(product_summaries[:3]):
            logger.info(f"  {i+1}. ID:{product['id']} - {product['name']} - {product['type']}")
            logger.info(f"     接口: {product['input']} -> {product['outputs']}")
            logger.info(f"     功能: 快充={product['fast_charging']}, 音频={product['audio']}")
            logger.info(f"     颜色: {product['color']}, 材质: {product['material']}")
        logger.info("AI提示词长度: {} 字符".format(len(ai_prompt)))
        logger.info("=" * 80)

        # 调用AI
        if not openai_client:
            logger.error("AI服务未初始化")
            return []

        logger.info("正在调用AI进行智能匹配...")
        response = openai_client.chat.completions.create(
            model="deepseek-v3",
            messages=[{"role": "user", "content": ai_prompt}],
            temperature=0.1
        )

        ai_response = response.choices[0].message.content
        logger.info("=" * 80)
        logger.info("AI响应:")
        logger.info("=" * 80)
        logger.info(ai_response)
        logger.info("=" * 80)

        # 解析AI响应
        try:
            ai_result = json.loads(ai_response)
            matched_ids = ai_result.get('matched_product_ids', [])
            reasoning = ai_result.get('reasoning', '')

            logger.info(f"AI匹配到产品ID: {matched_ids}, 理由: {reasoning}")

            # 根据ID获取完整产品信息
            if matched_ids:
                products = get_products_by_ids(matched_ids)
                return {
                    'results': products,
                    'reasoning': reasoning
                }
            else:
                return {
                    'results': [],
                    'reasoning': reasoning
                }

        except json.JSONDecodeError as e:
            logger.error(f"AI响应解析失败: {e}")
            # 尝试提取数字ID
            import re
            ids = re.findall(r'\b\d+\b', ai_response)
            if ids:
                matched_ids = [int(id_str) for id_str in ids[:limit]]
                logger.info(f"从AI响应中提取到ID: {matched_ids}")
                products = get_products_by_ids(matched_ids)
                return {
                    'results': products,
                    'reasoning': '基于关键词匹配的结果'
                }
            return {
                'results': [],
                'reasoning': '解析失败，未找到匹配产品'
            }

    except Exception as e:
        logger.error(f"AI智能搜索失败: {e}")
        return {
            'results': [],
            'reasoning': f'搜索过程中出现错误: {str(e)}'
        }

def get_products_by_ids(product_ids):
    """根据产品ID列表获取完整产品信息"""
    try:
        if not product_ids:
            return []

        connection = get_db_connection()
        if not connection:
            return []

        cursor = connection.cursor(dictionary=True)

        # 构建IN查询
        placeholders = ','.join(['%s'] * len(product_ids))
        sql = f"""
        SELECT id, product_name, main_type, sub_model, form_classification,
               chip_config, product_params, price_tier1, price_tier2, price_tier3,
               image_url, sales_status, main_color, input_interface,
               output_interfaces, cable_material, supports_fast_charging, supports_audio
        FROM products
        WHERE id IN ({placeholders})
        AND sales_status LIKE '%销售中%'
        """

        cursor.execute(sql, product_ids)
        results = cursor.fetchall()

        cursor.close()
        connection.close()

        # 按照输入的ID顺序排序结果
        ordered_results = []
        for product_id in product_ids:
            for result in results:
                if result['id'] == product_id:
                    ordered_results.append(result)
                    break

        return ordered_results

    except Exception as e:
        logger.error(f"根据ID获取产品失败: {e}")
        return []

def save_search_history(user_id, search_type, query, results, image_url=None):
    """保存搜索历史"""
    try:
        connection = get_db_connection()
        if not connection:
            return False

        cursor = connection.cursor()
        sql = """
        INSERT INTO search_history
        (user_id, session_id, search_type, search_query, uploaded_image_url,
         search_results, result_count)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        session_id = request.headers.get('Session-ID', 'default')

        # 处理结果中的datetime对象，转换为字符串
        serializable_results = []
        for result in results:
            serializable_result = {}
            for key, value in result.items():
                if hasattr(value, 'isoformat'):  # datetime对象
                    serializable_result[key] = value.isoformat()
                elif isinstance(value, (bytes, bytearray)):  # 二进制数据
                    serializable_result[key] = str(value)
                else:
                    serializable_result[key] = value
            serializable_results.append(serializable_result)

        cursor.execute(sql, (
            user_id, session_id, search_type, query, image_url,
            json.dumps(serializable_results, ensure_ascii=False, default=str), len(results)
        ))
        connection.commit()
        cursor.close()
        connection.close()
        return True

    except Exception as e:
        logger.error(f"保存搜索历史失败: {e}")
        return False

def generate_refinement_suggestions(parsed_query: dict, original_query: str) -> list:
    """生成搜索细化建议"""
    suggestions = []

    # 基于产品基本信息字段的细化建议
    suggestions.append({
        'type': 'product_type',
        'message': '请指定更具体的产品类型',
        'options': ['充电线', '音频线', '数据线', '转接头', '多功能线', 'HDMI线', 'VGA线']
    })

    suggestions.append({
        'type': 'interface',
        'message': '请指定接口类型',
        'options': ['Type-C', 'Type-A', 'Micro-USB', 'Lightning', '3.5mm音频', 'HDMI', 'VGA']
    })

    suggestions.append({
        'type': 'brand_model',
        'message': '请指定品牌或型号',
        'options': ['Apple原装', '华为', '小米', '安卓通用', '苹果专用']
    })

    suggestions.append({
        'type': 'specifications',
        'message': '请指定技术规格',
        'options': ['快充支持', '数据传输', '音频传输', '视频传输', '特定芯片']
    })

    return suggestions[:3]  # 最多返回3个建议

def load_config():
    """加载配置文件"""
    global config
    config = configparser.ConfigParser()
    config_file = os.path.join(os.path.dirname(__file__), 'config.ini')

    if not os.path.exists(config_file):
        logger.error(f"配置文件不存在: {config_file}")
        raise FileNotFoundError(f"配置文件不存在: {config_file}")

    config.read(config_file, encoding='utf-8')
    logger.info("配置文件加载成功")
    return config

def init_cos_client():
    """初始化COS客户端"""
    global cos_client
    
    try:
        secret_id = os.environ.get('COS_SECRET_ID') or config.get('COS', 'secret_id')
        secret_key = os.environ.get('COS_SECRET_KEY') or config.get('COS', 'secret_key')
        region = config.get('COS', 'region')
        
        if secret_id == 'your_cos_secret_id' or secret_key == 'your_cos_secret_key':
            logger.warning("请在config.ini中设置正确的COS密钥，或通过环境变量设置")
            return None
        
        cos_config = CosConfig(
            Region=region, 
            SecretId=secret_id, 
            SecretKey=secret_key, 
            Token=None, 
            Scheme='https'
        )
        cos_client = CosS3Client(cos_config)
        logger.info("COS客户端初始化成功")
        return cos_client
        
    except Exception as e:
        logger.error(f"COS客户端初始化失败: {e}")
        return None

def init_similarity_analyzer():
    """初始化相似度分析器"""
    global similarity_analyzer
    
    try:
        api_key = os.environ.get('DASHSCOPE_API_KEY') or config.get('DASHSCOPE', 'api_key')
        
        if api_key == 'your_dashscope_api_key':
            logger.warning("请在config.ini中设置正确的阿里百炼API密钥，或通过环境变量设置")
            return None
        
        similarity_analyzer = OfflineProductSimilarityAnalyzer(
            api_key=api_key,
            embedding_method="simple"
        )
        
        # 检查向量数据库状态
        if similarity_analyzer.collection.count() == 0:
            logger.info("向量数据库为空，正在构建...")
            similarity_analyzer.build_vector_database()
            logger.info("向量数据库构建完成")
        else:
            logger.info(f"向量数据库已存在，包含 {similarity_analyzer.collection.count()} 个产品特征")
        
        return similarity_analyzer
        
    except Exception as e:
        logger.error(f"相似度分析器初始化失败: {e}")
        return None

def upload_to_cos(file_data, filename):
    """上传文件到COS"""
    global cos_client
    
    if not cos_client:
        return None, "COS客户端未初始化"
    
    try:
        bucket = config.get('COS', 'bucket')
        upload_path = config.get('UPLOAD', 'upload_path')
        
        # 生成文件名
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        file_ext = os.path.splitext(filename)[1]
        cos_filename = f"{upload_path}/compare-{timestamp}{file_ext}"
        
        # 上传文件 - 移除StorageClass参数以支持多可用区存储桶
        response = cos_client.put_object(
            Bucket=bucket,
            Body=file_data,
            Key=cos_filename,
            ContentType='image/png'
        )
        
        # 构建访问URL
        cos_base_url = config.get('UPLOAD', 'cos_base_url')
        file_url = cos_base_url + f"compare-{timestamp}{file_ext}"
        
        logger.info(f"文件上传成功: {cos_filename}")
        return file_url, None
        
    except Exception as e:
        logger.error(f"文件上传失败: {e}")
        return None, str(e)

def load_image_analysis_results():
    """加载图片分析结果"""
    try:
        analysis_file = os.path.join(os.path.dirname(__file__), "图片分析结果表格.csv")
        results = []
        
        with open(analysis_file, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            for row in reader:
                results.append({
                    'image_name': row['图片名称'],
                    'image_url': row['图片URL'],
                    'analysis': row['分析结果']
                })
        
        return results
    except Exception as e:
        logger.error(f"加载图片分析结果失败: {e}")
        return []

def load_product_info():
    """加载产品信息"""
    try:
        # 优先尝试加载JSON文件
        json_file = os.path.join(os.path.dirname(__file__), "final_product_info.json")
        
        if os.path.exists(json_file):
            with open(json_file, 'r', encoding='utf-8') as f:
                products = json.load(f)
            logger.info(f"成功从JSON文件加载 {len(products)} 条产品信息")
            return products
        
        # 如果JSON文件不存在，尝试加载Markdown文件（向后兼容）
        md_file = os.path.join(os.path.dirname(__file__), "final_product_info.md")
        
        if not os.path.exists(md_file):
            logger.error("产品信息文件不存在")
            return []
        
        with open(md_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        lines = content.split('\n')
        table_start = False
        table_data = []
        current_row = None
        
        for line in lines:
            if '|---------|' in line:
                table_start = True
                continue
                
            if table_start and line.strip().startswith('|') and line.strip().endswith('|'):
                cells = [cell.strip() for cell in line.split('|')[1:-1]]
                
                # 如果这一行的第一个单元格包含.png，说明是新的产品行
                if len(cells) > 0 and '.png' in cells[0]:
                    # 保存之前的行（如果存在）
                    if current_row and len(current_row) >= 13:
                        table_data.append(current_row)
                    
                    # 开始新行，确保有足够的列
                    current_row = cells + [''] * (13 - len(cells)) if len(cells) < 13 else cells[:13]
                
                # 如果这一行的第一个单元格为空，可能是跨行的延续
                elif len(cells) > 0 and cells[0] == '' and current_row:
                    # 将内容合并到当前行的相应列中
                    for i, cell in enumerate(cells[1:], 1):  # 跳过第一个空单元格
                        if i < len(current_row) and cell.strip():
                            if current_row[i]:
                                current_row[i] += ' ' + cell.strip()
                            else:
                                current_row[i] = cell.strip()
        
        # 保存最后一行
        if current_row and len(current_row) >= 13:
            table_data.append(current_row)
        
        columns = ['图片名称', '名称', '主类型', '次型号', '形态分类', '上线时间', '属性', 
                  '销售状态', '芯片配置', '产品参数', '一档(2PCS以下)', '二档(500PCS以内)', '三档(3000PCS以上)']
        
        df = pd.DataFrame(table_data, columns=columns)
        products = df.to_dict('records')
        logger.info(f"成功从Markdown文件加载 {len(products)} 条产品信息")
        return products
        
    except Exception as e:
        logger.error(f"加载产品信息失败: {e}")
        return []

@app.route('/')
def index():
    """首页"""
    return jsonify({
        "message": "产品相似度分析API服务",
        "version": "1.0.0",
        "status": "running"
    })

@app.route('/api/upload', methods=['POST', 'OPTIONS'])
def upload_image():
    """上传图片并进行分析"""
    global similarity_analyzer

    # 处理CORS预检请求
    if request.method == 'OPTIONS':
        return jsonify({'success': True}), 200

    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': '没有上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': '文件名为空'}), 400

        if not file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            return jsonify({'success': False, 'error': '只支持PNG、JPG、JPEG格式的图片'}), 400
        
        # 读取文件数据
        file_data = file.read()
        
        # 上传到COS
        file_url, error = upload_to_cos(file_data, file.filename)
        if error:
            return jsonify({'success': False, 'error': f'文件上传失败: {error}'}), 500
        
        logger.info(f"图片上传成功: {file_url}")
        
        return jsonify({
            'success': True,
            'message': '图片上传成功',
            'file_url': file_url,
            'filename': file.filename
        })
        
    except Exception as e:
        logger.error(f"图片上传失败: {e}")
        return jsonify({'success': False, 'error': f'图片上传失败: {str(e)}'}), 500

@app.route('/api/analyze', methods=['POST', 'OPTIONS'])
def analyze_image():
    """分析图片特征"""
    global similarity_analyzer
    
    try:
        data = request.get_json()
        file_url = data.get('file_url')
        
        if not file_url:
            return jsonify({'error': '缺少图片URL'}), 400
        
        if not similarity_analyzer:
            return jsonify({'error': '相似度分析器未初始化'}), 500
        
        # 从URL提取图片名称
        import urllib.parse
        parsed_url = urllib.parse.urlparse(file_url)
        # URL解码，处理中文文件名
        filename = urllib.parse.unquote(os.path.basename(parsed_url.path))
        
        logger.info(f"开始分析图片: {filename}")
        
        # 分析图片
        analysis_result = similarity_analyzer.analyze_new_image(filename)
        
        if "分析失败" in analysis_result:
            return jsonify({'error': analysis_result}), 500
        
        logger.info(f"图片分析完成: {filename}")
        
        return jsonify({
            'message': '图片分析完成',
            'filename': filename,
            'analysis': analysis_result
        })
        
    except Exception as e:
        logger.error(f"图片分析失败: {e}")
        return jsonify({'error': f'图片分析失败: {str(e)}'}), 500

@app.route('/api/similarity', methods=['POST', 'OPTIONS'])
def find_similar():
    """查找相似产品"""
    global similarity_analyzer
    
    try:
        data = request.get_json()
        analysis = data.get('analysis')
        top_k = data.get('top_k', 5)
        
        if not analysis:
            return jsonify({'error': '缺少分析结果'}), 400
        
        if not similarity_analyzer:
            return jsonify({'error': '相似度分析器未初始化'}), 500
        
        logger.info(f"开始查找相似产品，top_k={top_k}")
        
        # 查找相似产品
        similar_products = similarity_analyzer.find_similar_products(analysis, top_k)
        
        # 加载图片分析结果，获取图片URL
        image_results = load_image_analysis_results()
        image_url_map = {item['image_name']: item['image_url'] for item in image_results}
        
        # 添加图片URL到结果中
        for product in similar_products:
            product['image_url'] = image_url_map.get(product['image_name'], '')
        
        logger.info(f"找到 {len(similar_products)} 个相似产品")
        
        return jsonify({
            'message': '相似产品查找完成',
            'similar_products': similar_products
        })
        
    except Exception as e:
        logger.error(f"相似产品查找失败: {e}")
        return jsonify({'error': f'相似产品查找失败: {str(e)}'}), 500

@app.route('/api/product-info/<image_name>', methods=['GET'])
def get_product_info(image_name):
    """获取产品详细信息"""
    try:
        logger.info(f"获取产品信息: {image_name}")
        
        # 加载产品信息
        products = load_product_info()
        
        # 调试：打印所有产品图片名称
        logger.info(f"数据库中的图片名称: {[p['图片名称'] for p in products[:10]]}")
        
        # 查找匹配的产品
        matching_products = [p for p in products if p['图片名称'] == image_name]
        
        if not matching_products:
            # 尝试模糊匹配
            partial_matches = [p for p in products if image_name in p['图片名称'] or p['图片名称'] in image_name]
            if partial_matches:
                logger.info(f"找到部分匹配: {[p['图片名称'] for p in partial_matches]}")
                return jsonify({
                    'message': '产品信息获取成功（部分匹配）',
                    'products': partial_matches
                })
            else:
                logger.warning(f"未找到匹配的产品信息: {image_name}")
                return jsonify({'error': '未找到对应的产品信息'}), 404
        
        logger.info(f"找到 {len(matching_products)} 条产品信息")
        
        return jsonify({
            'message': '产品信息获取成功',
            'products': matching_products
        })
        
    except Exception as e:
        logger.error(f"获取产品信息失败: {e}")
        return jsonify({'error': f'获取产品信息失败: {str(e)}'}), 500

@app.route('/api/health', methods=['GET', 'OPTIONS'])
def health_check():
    """健康检查端点 - 用于测试跨域配置"""
    return jsonify({
        'status': 'healthy',
        'message': 'API服务运行正常',
        'timestamp': datetime.now().isoformat(),
        'cors_enabled': True
    })

@app.route('/api/status', methods=['GET', 'OPTIONS'])
def get_status():
    """获取系统状态"""
    global cos_client, similarity_analyzer, vector_manager

    status = {
        'cos_client': cos_client is not None,
        'similarity_analyzer': similarity_analyzer is not None,
        'vector_manager': vector_manager is not None,
        'vector_db_count': 0,
        'vector_db_path': '',
        'vector_db_sample_ids': []
    }

    if similarity_analyzer:
        try:
            status['vector_db_count'] = similarity_analyzer.collection.count()
        except:
            status['vector_db_count'] = 0

    # 添加向量管理器状态
    if vector_manager:
        try:
            status['vector_manager_count'] = vector_manager.collection.count()
            status['vector_db_path'] = vector_manager.vector_db_path

            # 获取一些样本ID
            sample_data = vector_manager.collection.get(limit=5)
            status['vector_db_sample_ids'] = sample_data.get('ids', [])
        except Exception as e:
            status['vector_manager_error'] = str(e)

    return jsonify(status)

@app.route('/api/init', methods=['POST', 'OPTIONS'])
def init_system():
    """初始化系统"""
    global cos_client, similarity_analyzer
    
    try:
        # 重新初始化COS客户端
        cos_client = init_cos_client()
        
        # 重新初始化相似度分析器
        similarity_analyzer = init_similarity_analyzer()
        
        status = {
            'cos_client': cos_client is not None,
            'similarity_analyzer': similarity_analyzer is not None,
            'vector_db_count': 0
        }
        
        if similarity_analyzer:
            try:
                status['vector_db_count'] = similarity_analyzer.collection.count()
            except:
                status['vector_db_count'] = 0
        
        return jsonify({
            'message': '系统初始化完成',
            'status': status
        })
        
    except Exception as e:
        logger.error(f"系统初始化失败: {e}")
        return jsonify({'error': f'系统初始化失败: {str(e)}'}), 500

@app.route('/api/search/text', methods=['POST'])
def text_search():
    """AI智能文本搜索功能"""
    try:
        data = request.json
        query = data.get('query', '')
        user_id = data.get('user_id', 'anonymous')

        if not query:
            return jsonify({'success': False, 'error': '搜索内容不能为空'}), 400

        logger.info(f"收到AI智能搜索请求: {query}")

        # 使用AI智能搜索
        logger.info("开始AI智能搜索...")
        ai_search_result = ai_intelligent_search(query, limit=20)

        if ai_search_result and ai_search_result.get('results'):
            logger.info(f"AI智能搜索找到 {len(ai_search_result['results'])} 个结果")
            results = ai_search_result['results']
            total_count = len(results)
            ai_reasoning = ai_search_result.get('reasoning', '智能匹配完成')
        else:
            logger.info("AI搜索无结果")
            results = []
            total_count = 0
            ai_reasoning = '未找到匹配的产品'

        # 保存搜索历史
        save_search_history(user_id, 'text', query, results)

        # 检查是否需要引导用户细化搜索
        need_refinement = total_count > 10
        displayed_results = results[:10] if need_refinement else results

        logger.info(f"AI智能搜索结果统计: 总数={total_count}, 需要细化={need_refinement}")

        response_data = {
            'success': True,
            'results': displayed_results,
            'result_count': len(displayed_results),
            'total_count': total_count,
            'query': query,
            'search_method': 'ai_intelligent',
            'message': f"AI智能搜索找到 {total_count} 个匹配产品",
            'query_analysis': {
                'reasoning': ai_reasoning,
                'confidence': 0.9,
                'analysis_summary': ai_reasoning
            }
        }

        # 如果结果太多，添加细化建议
        if need_refinement:
            logger.info(f"添加细化建议，总结果数: {total_count}")
            response_data['refinement_needed'] = True
            response_data['message'] = f"AI找到 {total_count} 个相关产品，显示前 {len(displayed_results)} 个。您可以提供更多具体信息以获得更精准的结果。"

        return jsonify(response_data)

    except Exception as e:
        logger.error(f"文本搜索失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/search/image-enhanced', methods=['POST'])
def enhanced_image_search():
    """增强版图片搜索"""
    try:
        data = request.json
        image_url = data.get('image_url')
        user_id = data.get('user_id', 'anonymous')

        if not image_url:
            return jsonify({'success': False, 'error': '缺少图片URL'}), 400

        logger.info(f"收到增强版图片搜索请求: {image_url}")

        # 使用OpenAI分析图片
        if not openai_client:
            return jsonify({'success': False, 'error': 'AI服务未初始化'}), 500

        analysis_prompt = """
请作为专业的数据线产品分析专家，对图片中的产品进行简洁准确的分析。
请严格按照以下JSON格式输出：

{
  "basic_info": {
    "product_category": "充电线|音频线|数据线|转接头|多功能线",
    "estimated_length": "短线|标准|长线"
  },
  "appearance": {
    "main_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "detail_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "has_brand_logo": true|false,
    "brand_name": "品牌名称或空字符串"
  },
  "interfaces": {
    "input_interface": "Type-C|Type-A|Micro-USB|Lightning|3.5mm音频|HDMI",
    "output_interfaces": ["接口类型列表"],
    "total_ports": 接口总数
  },
  "cable_properties": {
    "outer_material": "编织材质|塑料材质|金属材质|橡胶材质",
    "cable_structure": "一体式|分体式|转接头式"
  },
  "functions": {
    "supports_fast_charging": true|false,
    "supports_audio": true|false,
    "supports_data_transfer": true|false
  }
}

分析要求：
1. 重点关注接口类型、颜色、材质、功能特性
2. 所有字段必须填写，枚举值必须从给定选项选择
3. 基于图片实际内容进行客观分析
4. 保持输出简洁准确
"""

        # 调用AI分析图片
        response = openai_client.chat.completions.create(
            model="qwen-vl-max",
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": image_url}},
                    {"type": "text", "text": analysis_prompt}
                ]
            }],
            temperature=0.1
        )

        # 解析分析结果
        analysis_text = response.choices[0].message.content
        try:
            features = json.loads(analysis_text)
        except json.JSONDecodeError:
            # 如果JSON解析失败，尝试提取JSON部分
            import re
            json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
            if json_match:
                features = json.loads(json_match.group())
            else:
                return jsonify({'success': False, 'error': '图片分析失败'}), 500

        # 使用混合搜索策略：向量搜索 + 特征筛选
        vector_results = []
        if vector_manager:
            try:
                # 第一阶段：向量搜索获取候选集
                # 注意：向量搜索内部已经有阈值筛选，这里获取的是有效候选
                all_vector_results = vector_manager.search_similar_products_by_image(image_url, limit=100)
                logger.info(f"向量搜索找到 {len(all_vector_results)} 个有效候选结果")

                # 向量搜索结果已经过基础筛选，直接使用
                vector_results = all_vector_results

            except Exception as e:
                logger.warning(f"向量搜索失败，回退到传统搜索: {e}")

        # 如果向量搜索有结果，进行特征增强筛选
        if vector_results:
            # 第二阶段：基于产品特征进行精确筛选
            enhanced_results = enhance_search_with_features(vector_results, features)

            # 从MySQL获取完整的产品信息
            connection = get_db_connection()
            if not connection:
                return jsonify({'success': False, 'error': '数据库连接失败'}), 500

            cursor = connection.cursor(dictionary=True)

            # 构建产品ID列表
            product_ids = [str(result['product_id']) for result in enhanced_results]
            if not product_ids:
                logger.info("特征筛选后没有匹配的产品")
                results = []
            else:
                placeholders = ','.join(['%s'] * len(product_ids))

                sql = f"""
                SELECT p.*,
                       JSON_EXTRACT(p.image_features, '$.appearance.main_color') as img_main_color,
                       JSON_EXTRACT(p.image_features, '$.interfaces.input_interface') as img_input_interface,
                       JSON_EXTRACT(p.image_features, '$.cable_properties.outer_material') as img_material,
                       JSON_EXTRACT(p.image_features, '$.basic_info.product_category') as img_category
                FROM products p
                WHERE p.id IN ({placeholders})
                AND p.sales_status LIKE '%销售中%'
                """

                cursor.execute(sql, product_ids)
                results = cursor.fetchall()

                # 将增强后的相似度分数添加到结果中
                enhanced_scores = {result['product_id']: result['enhanced_score'] for result in enhanced_results}
                for product in results:
                    product['similarity_score'] = enhanced_scores.get(product['id'], 0.5)

                # 调试输出相似度分数
                logger.info(f"特征增强后的相似度分数: {enhanced_scores}")
                for product in results[:3]:  # 只输出前3个
                    logger.info(f"产品 {product['id']} ({product['product_name']}) 增强相似度: {product['similarity_score']:.3f}")

                # 按增强相似度降序排序，设置最终阈值
                final_threshold = 0.3  # 特征增强后的阈值
                results = [r for r in results if r['similarity_score'] > final_threshold]
                results = sorted(results, key=lambda x: x['similarity_score'], reverse=True)

                # 不限制最终返回数量，只要符合阈值的都返回
                logger.info(f"最终返回 {len(results)} 个符合阈值的结果")

        else:
            # 回退到传统的特征匹配搜索
            connection = get_db_connection()
            if not connection:
                return jsonify({'success': False, 'error': '数据库连接失败'}), 500

            cursor = connection.cursor(dictionary=True)

            # 构建更智能的搜索逻辑
            sql = """
            SELECT p.*,
                   JSON_EXTRACT(p.image_features, '$.appearance.main_color') as img_main_color,
                   JSON_EXTRACT(p.image_features, '$.interfaces.input_interface') as img_input_interface,
                   JSON_EXTRACT(p.image_features, '$.cable_properties.outer_material') as img_material,
                   JSON_EXTRACT(p.image_features, '$.basic_info.product_category') as img_category
            FROM products p
            WHERE p.image_features IS NOT NULL
            AND p.sales_status LIKE '%销售中%'
            """

            params = []
            conditions = []

            # 产品类别匹配（最重要）
            product_category = features.get('basic_info', {}).get('product_category')
            if product_category and product_category != '其他':
                conditions.append("JSON_EXTRACT(p.image_features, '$.basic_info.product_category') = %s")
                params.append(product_category)

            # 输入接口匹配（重要）
            input_interface = features.get('interfaces', {}).get('input_interface')
            if input_interface and input_interface not in ['未知', '其他']:
                conditions.append("JSON_EXTRACT(p.image_features, '$.interfaces.input_interface') = %s")
                params.append(input_interface)

            # 颜色匹配（次要）
            main_color = features.get('appearance', {}).get('main_color')
            if main_color and main_color != '其他':
                conditions.append("JSON_EXTRACT(p.image_features, '$.appearance.main_color') = %s")
                params.append(main_color)

            # 材质匹配（次要）
            outer_material = features.get('cable_properties', {}).get('outer_material')
            if outer_material and outer_material not in ['其他', '未知']:
                conditions.append("JSON_EXTRACT(p.image_features, '$.cable_properties.outer_material') = %s")
                params.append(outer_material)

            # 如果有匹配条件，使用AND连接
            if conditions:
                sql += " AND (" + " OR ".join(conditions) + ")"

            # 按相关性排序：优先显示更多特征匹配的产品
            sql += """
            ORDER BY (
                CASE WHEN JSON_EXTRACT(p.image_features, '$.basic_info.product_category') = %s THEN 4 ELSE 0 END +
                CASE WHEN JSON_EXTRACT(p.image_features, '$.interfaces.input_interface') = %s THEN 3 ELSE 0 END +
                CASE WHEN JSON_EXTRACT(p.image_features, '$.appearance.main_color') = %s THEN 2 ELSE 0 END +
                CASE WHEN JSON_EXTRACT(p.image_features, '$.cable_properties.outer_material') = %s THEN 1 ELSE 0 END
            ) DESC, p.updated_at DESC
            LIMIT 10
            """

            # 为排序添加参数
            params.extend([
                product_category or '',
                input_interface or '',
                main_color or '',
                outer_material or ''
            ])

            cursor.execute(sql, params)
            results = cursor.fetchall()

            # 计算相似度并添加到结果中
            enhanced_results = []
            for product in results:
                similarity_score = calculate_similarity(features, product)
                product['similarity_score'] = similarity_score
                enhanced_results.append(product)

            # 按相似度重新排序，设置传统搜索的阈值
            traditional_threshold = 0.5  # 传统搜索的相似度阈值
            enhanced_results = list(filter(lambda x: x['similarity_score'] > traditional_threshold, enhanced_results))
            results = sorted(enhanced_results, key=lambda x: x['similarity_score'], reverse=True)

        # 保存搜索历史
        save_search_history(user_id, 'image', '', results, image_url)

        cursor.close()
        connection.close()

        return jsonify({
            'success': True,
            'analyzed_features': features,
            'results': results,
            'result_count': len(results),
            'search_method': 'vector' if vector_results else 'traditional'
        })

    except Exception as e:
        logger.error(f"增强版图片搜索失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/company/info', methods=['GET', 'POST'])
def company_info():
    """用户公司信息管理"""
    try:
        if request.method == 'GET':
            # 获取公司信息
            user_id = request.args.get('user_id')
            if not user_id:
                return jsonify({'success': False, 'error': '缺少用户ID'}), 400

            connection = get_db_connection()
            if not connection:
                return jsonify({'success': False, 'error': '数据库连接失败'}), 500

            cursor = connection.cursor(dictionary=True)
            cursor.execute("SELECT * FROM company_info WHERE user_id = %s", (user_id,))
            company = cursor.fetchone()

            cursor.close()
            connection.close()

            return jsonify({
                'success': True,
                'company_info': company
            })

        elif request.method == 'POST':
            # 保存/更新公司信息
            data = request.json
            user_id = data.get('user_id')

            if not user_id:
                return jsonify({'success': False, 'error': '缺少用户ID'}), 400

            connection = get_db_connection()
            if not connection:
                return jsonify({'success': False, 'error': '数据库连接失败'}), 500

            cursor = connection.cursor()

            # 使用 ON DUPLICATE KEY UPDATE
            sql = """
            INSERT INTO company_info
            (user_id, company_name, company_address, contact_person,
             contact_phone, contact_email, quote_person)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            company_name = VALUES(company_name),
            company_address = VALUES(company_address),
            contact_person = VALUES(contact_person),
            contact_phone = VALUES(contact_phone),
            contact_email = VALUES(contact_email),
            quote_person = VALUES(quote_person),
            updated_at = CURRENT_TIMESTAMP
            """

            cursor.execute(sql, (
                user_id,
                data.get('company_name', ''),
                data.get('company_address', ''),
                data.get('contact_person', ''),
                data.get('contact_phone', ''),
                data.get('contact_email', ''),
                data.get('quote_person', '')
            ))

            connection.commit()
            cursor.close()
            connection.close()

            return jsonify({'success': True, 'message': '公司信息保存成功'})

    except Exception as e:
        logger.error(f"公司信息管理失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/search/history', methods=['GET'])
def search_history():
    """获取搜索历史"""
    try:
        user_id = request.args.get('user_id')
        limit = int(request.args.get('limit', 20))

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor(dictionary=True)
        sql = """
        SELECT * FROM search_history
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT %s
        """

        cursor.execute(sql, (user_id, limit))
        history = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify({
            'success': True,
            'history': history
        })

    except Exception as e:
        logger.error(f"获取搜索历史失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/products/details', methods=['POST'])
def get_product_details():
    """批量获取产品详细信息"""
    try:
        data = request.json
        product_ids = data.get('product_ids', [])

        if not product_ids:
            return jsonify({'success': False, 'error': '缺少产品ID列表'}), 400

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor(dictionary=True)
        placeholders = ','.join(['%s'] * len(product_ids))

        cursor.execute(f"""
            SELECT id, product_name, main_type, sub_model, form_classification,
                   chip_config, product_params, price_tier1, price_tier2, price_tier3,
                   image_url, image_features, sales_status
            FROM products
            WHERE id IN ({placeholders})
        """, product_ids)

        products = cursor.fetchall()
        cursor.close()
        connection.close()

        return jsonify({
            'success': True,
            'products': products
        })

    except Exception as e:
        logger.error(f"获取产品详情失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/quote/generate', methods=['POST'])
def generate_quote():
    """生成报价表"""
    try:
        data = request.json
        user_id = data.get('user_id')
        customer_info = data.get('customer_info', {})
        products = data.get('products', [])

        if not user_id or not products:
            return jsonify({'success': False, 'error': '缺少必要参数'}), 400

        logger.info(f"生成报价表请求: user_id={user_id}, 产品数量={len(products)}")
        logger.info(f"客户信息: {customer_info}")

        # 获取用户公司信息
        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM company_info WHERE user_id = %s", (user_id,))
        company_info = cursor.fetchone()

        if not company_info:
            return jsonify({'success': False, 'error': '请先设置公司信息'}), 400

        # 获取产品详细信息
        product_ids = [p['product_id'] for p in products]
        placeholders = ','.join(['%s'] * len(product_ids))

        cursor.execute(f"""
            SELECT * FROM products
            WHERE id IN ({placeholders})
        """, product_ids)

        product_details = {p['id']: p for p in cursor.fetchall()}

        # 使用报价表模板生成报价单
        quote_generator = QuoteGenerator()

        # 准备客户信息
        customer_data = {
            'company_name': customer_info.get('name', ''),  # 前端发送的是name字段
            'address': customer_info.get('address', ''),
            'contact_person': customer_info.get('contact_person', ''),
            'phone': customer_info.get('phone', ''),
            'email': customer_info.get('email', ''),
            'quantity': customer_info.get('quantity', 1)
        }
        logger.info(f"映射后的客户数据: {customer_data}")

        # 准备产品信息
        products_data = []
        for product_req in products:
            product_detail = product_details.get(product_req['product_id'])
            if not product_detail:
                continue

            quantity = product_req.get('quantity', 1)

            # 根据数量选择价格档位
            if quantity <= 2:
                price = product_detail.get('price_tier1') or 0
            elif quantity <= 500:
                price = product_detail.get('price_tier2') or product_detail.get('price_tier1') or 0
            else:
                price = product_detail.get('price_tier3') or product_detail.get('price_tier2') or product_detail.get('price_tier1') or 0

            products_data.append({
                'product_name': product_detail['product_name'],
                'quantity': customer_data['quantity'],
                'price': price,
                'color': product_req.get('color', ''),
                'image_url': product_detail.get('image_url', '')
            })

        # 生成报价单
        quote_info = {
            'quote_number': f"QT{datetime.now().strftime('%Y%m%d%H%M%S')}"
        }

        quote_filepath = quote_generator.generate_quote(customer_data, products_data, quote_info, company_info)

        # 计算总金额和文件名
        quote_filename = os.path.basename(quote_filepath)

        # 保存报价记录到数据库
        cursor.execute("""
            INSERT INTO quote_records
            (user_id, customer_name, customer_address, customer_contact_person,
             customer_phone, customer_email, quoted_products, quote_file_path, quote_file_name)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            user_id,
            customer_info.get('name', ''),
            customer_info.get('address', ''),
            customer_info.get('contact_person', ''),
            customer_info.get('phone', ''),
            customer_info.get('email', ''),
            json.dumps(products, ensure_ascii=False),
            quote_filepath,
            quote_filename
        ))

        quote_id = cursor.lastrowid
        connection.commit()
        cursor.close()
        connection.close()

        return jsonify({
            'success': True,
            'quote_id': quote_id,
            'file_path': quote_filepath,
            'file_name': quote_filename,
            'product_count': len(products)
        })

    except Exception as e:
        logger.error(f"生成报价表失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/quote/download/<int:quote_id>', methods=['GET'])
def download_quote(quote_id):
    """下载报价表文件"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor(dictionary=True)
        cursor.execute("""
            SELECT quote_file_path, quote_file_name
            FROM quote_records
            WHERE id = %s AND user_id = %s
        """, (quote_id, user_id))

        quote_record = cursor.fetchone()
        cursor.close()
        connection.close()

        if not quote_record:
            return jsonify({'success': False, 'error': '报价记录不存在'}), 404

        file_path = quote_record['quote_file_path']
        file_name = quote_record['quote_file_name']

        if not os.path.exists(file_path):
            return jsonify({'success': False, 'error': '文件不存在'}), 404

        return send_file(
            file_path,
            as_attachment=True,
            download_name=file_name,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )

    except Exception as e:
        logger.error(f"下载报价表失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/quote/history', methods=['GET'])
def quote_history():
    """获取报价历史"""
    try:
        user_id = request.args.get('user_id')
        limit = int(request.args.get('limit', 20))

        if not user_id:
            return jsonify({'success': False, 'error': '缺少用户ID'}), 400

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor(dictionary=True)
        sql = """
        SELECT id, customer_name, customer_contact_person,
               quote_file_name, created_at,
               JSON_LENGTH(quoted_products) as product_count
        FROM quote_records
        WHERE user_id = %s
        ORDER BY created_at DESC
        LIMIT %s
        """

        cursor.execute(sql, (user_id, limit))
        history = cursor.fetchall()

        cursor.close()
        connection.close()

        return jsonify({
            'success': True,
            'history': history
        })

    except Exception as e:
        logger.error(f"获取报价历史失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/vector/sync', methods=['POST'])
def sync_vector_database():
    """同步产品特征到向量数据库"""
    try:
        data = request.json
        user_id = data.get('user_id', 'admin')
        force_sync = data.get('force_sync', False)

        if not vector_manager:
            return jsonify({'success': False, 'error': '向量数据库未初始化'}), 500

        logger.info(f"开始同步向量数据库，用户: {user_id}, 强制同步: {force_sync}")

        # 获取同步前状态
        status_before = vector_manager.get_sync_status()

        # 如果已经同步且不是强制同步，则跳过
        if not force_sync and status_before.get('is_synced', False):
            return jsonify({
                'success': True,
                'message': '数据已同步，无需重复同步',
                'status': status_before
            })

        # 执行同步
        sync_stats = vector_manager.sync_all_products()

        # 获取同步后状态
        status_after = vector_manager.get_sync_status()

        return jsonify({
            'success': True,
            'message': '向量数据库同步完成',
            'sync_stats': sync_stats,
            'status_before': status_before,
            'status_after': status_after
        })

    except Exception as e:
        logger.error(f"同步向量数据库失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/vector/status', methods=['GET'])
def get_vector_sync_status():
    """获取向量数据库同步状态"""
    try:
        if not vector_manager:
            return jsonify({'success': False, 'error': '向量数据库未初始化'}), 500

        status = vector_manager.get_sync_status()

        return jsonify({
            'success': True,
            'status': status
        })

    except Exception as e:
        logger.error(f"获取向量数据库状态失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/vector/search', methods=['POST'])
def vector_search():
    """纯向量搜索接口（用于测试）"""
    try:
        data = request.json
        features = data.get('features', {})
        limit = data.get('limit', 10)

        if not vector_manager:
            return jsonify({'success': False, 'error': '向量数据库未初始化'}), 500

        if not features:
            return jsonify({'success': False, 'error': '缺少搜索特征'}), 400

        # 执行向量搜索
        results = vector_manager.search_similar_products(features, limit)

        return jsonify({
            'success': True,
            'results': results,
            'result_count': len(results)
        })

    except Exception as e:
        logger.error(f"向量搜索失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


def _check_single_vector_status(product_id):
    """内部函数：检查单个产品的向量状态"""
    try:
        if not vector_manager:
            return {'is_vectorized': False, 'sync_time': None}

        # 构造文档ID
        doc_id = f"product_{product_id}"

        # 从向量数据库检查产品是否存在
        results = vector_manager.collection.get(
            ids=[doc_id],
            include=['metadatas']
        )
        print("内部函数：检查单个产品的向量状态 product_id:", product_id, "results:", results)

        is_vectorized = results['ids'] and len(results['ids']) > 0

        sync_time = None
        if is_vectorized and results['metadatas']:
            metadata = results['metadatas'][0]
            sync_time = metadata.get('sync_time', None)

        return {
            'is_vectorized': is_vectorized,
            'sync_time': sync_time
        }

    except Exception as e:
        logger.error(f"检查产品 {product_id} 向量状态失败: {e}")
        return {'is_vectorized': False, 'sync_time': None}

@app.route('/api/vector/status/<int:product_id>', methods=['GET'])
def get_vector_status(product_id):
    """检查产品是否已在向量数据库中向量化"""
    try:
        result = _check_single_vector_status(product_id)

        return jsonify({
            'success': True,
            'is_vectorized': result['is_vectorized'],
            'sync_time': result['sync_time'],
            'product_id': product_id
        })

    except Exception as e:
        logger.error(f"获取向量状态失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/vector/status/batch', methods=['POST'])
def get_vector_status_batch():
    """批量检查产品是否已在向量数据库中向量化 - 已禁用，避免DOM引用问题"""
    logger.warning("批量状态API已被禁用，避免DOM引用问题")
    return jsonify({
        'success': False,
        'error': '批量状态API已被禁用，请使用产品列表API获取状态信息'
    }), 410  # 410 Gone - 资源不再可用

# ==================== 产品管理接口 ====================

@app.route('/api/products', methods=['GET'])
def get_products():
    """获取产品列表（分页）"""
    try:
        page = int(request.args.get('page', 1))
        page_size = int(request.args.get('page_size', 20))
        search = request.args.get('search', '')
        product_type = request.args.get('type', '')
        status = request.args.get('status', '')

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor(dictionary=True)

        # 构建查询条件
        where_conditions = []
        params = []

        if search:
            where_conditions.append("(product_name LIKE %s OR main_type LIKE %s OR sub_model LIKE %s)")
            search_param = f"%{search}%"
            params.extend([search_param, search_param, search_param])

        if product_type:
            where_conditions.append("main_type = %s")
            params.append(product_type)

        if status:
            where_conditions.append("sales_status = %s")
            params.append(status)

        where_clause = " AND ".join(where_conditions) if where_conditions else "1=1"

        # 获取总数
        count_query = f"SELECT COUNT(*) as total FROM products WHERE {where_clause}"
        cursor.execute(count_query, params)
        total = cursor.fetchone()['total']

        # 获取分页数据
        offset = (page - 1) * page_size
        data_query = f"""
            SELECT id, image_name, image_url, product_name, main_type, sub_model,
                   form_classification, online_time, attributes, sales_status,
                   chip_config, product_params, price_tier1, price_tier2, price_tier3,
                   main_color, input_interface, output_interfaces, cable_material,
                   supports_fast_charging, supports_audio, image_features, created_at, updated_at
            FROM products
            WHERE {where_clause}
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """
        cursor.execute(data_query, params + [page_size, offset])
        products = cursor.fetchall()

        cursor.close()
        connection.close()

        # 批量获取向量状态
        if products and vector_manager:
            try:
                product_ids = [str(p['id']) for p in products]
                doc_ids = [f"product_{pid}" for pid in product_ids]

                # 批量查询向量数据库
                logger.info(f"查询向量数据库，doc_ids: {doc_ids}")
                logger.info(f"向量数据库总记录数: {vector_manager.collection.count()}")

                vector_results = vector_manager.collection.get(
                    ids=doc_ids,
                    include=['metadatas']
                )

                logger.info(f"vector_results: {vector_results}")
                logger.info(f"返回的IDs数量: {len(vector_results.get('ids', []))}")

                # 检查向量数据库状态
                if not vector_results.get('ids'):
                    logger.warning("向量数据库批量查询返回空结果，改为逐个查询")
                    # 改为逐个查询每个产品的向量状态
                    for product in products:
                        product_id = str(product['id'])
                        status_result = _check_single_vector_status(product_id)
                        print(" product_id:", product_id, "status_result:", status_result)

                        if status_result['is_vectorized']:
                            product['vector_features_status'] = 'loaded'
                            product['vector_sync_time'] = status_result['sync_time']
                        else:
                            product['vector_features_status'] = 'none'
                            product['vector_sync_time'] = None
                else:
                    print("vector_results:", vector_results)
                    # 为每个产品添加向量状态
                    for product in products:
                        product_id = str(product['id'])
                        doc_id = f"product_{product_id}"

                        if doc_id in vector_results['ids']:
                            doc_index = vector_results['ids'].index(doc_id)
                            metadata = vector_results['metadatas'][doc_index] if doc_index < len(vector_results['metadatas']) else {}
                            product['vector_features_status'] = 'loaded'
                            product['vector_sync_time'] = metadata.get('sync_time', None)
                        else:
                            product['vector_features_status'] = 'none'
                            product['vector_sync_time'] = None

            except Exception as e:
                logger.warning(f"批量获取向量状态失败: {e}")
                # 如果批量查询失败，尝试逐个查询
                try:
                    logger.info("批量查询失败，尝试逐个查询向量状态")
                    for product in products:
                        product_id = str(product['id'])
                        status_result = _check_single_vector_status(product_id)

                        if status_result['is_vectorized']:
                            product['vector_features_status'] = 'loaded'
                            product['vector_sync_time'] = status_result['sync_time']
                        else:
                            product['vector_features_status'] = 'none'
                            product['vector_sync_time'] = None
                except Exception as fallback_e:
                    logger.error(f"逐个查询也失败: {fallback_e}")
                    # 最后的回退：设置默认值
                    for product in products:
                        product['vector_features_status'] = 'none'
                        product['vector_sync_time'] = None
        else:
            # 如果没有向量管理器，设置默认值
            for product in products:
                product['vector_features_status'] = 'none'
                product['vector_sync_time'] = None

        return jsonify({
            'success': True,
            'products': products,
            'total': total,
            'page': page,
            'page_size': page_size
        })

    except Exception as e:
        logger.error(f"获取产品列表失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/products', methods=['POST'])
def create_product():
    """创建新产品"""
    try:
        data = request.json

        # 验证必填字段
        required_fields = ['product_name', 'image_name', 'main_type']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'error': f'缺少必填字段: {field}'}), 400

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor()

        # 检查图片名称是否已存在
        cursor.execute("SELECT id FROM products WHERE image_name = %s", (data['image_name'],))
        if cursor.fetchone():
            cursor.close()
            connection.close()
            return jsonify({'success': False, 'error': '图片名称已存在'}), 400

        # 处理JSON字段
        output_interfaces = data.get('output_interfaces', '')
        if output_interfaces and isinstance(output_interfaces, str):
            try:
                import json
                json.loads(output_interfaces)  # 验证JSON格式
            except:
                output_interfaces = None
        elif not output_interfaces:
            # 如果为空字符串或None，设置为NULL
            output_interfaces = None

        # 处理image_features字段
        image_features = data.get('image_features', '')
        if image_features and isinstance(image_features, str):
            try:
                import json
                json.loads(image_features)  # 验证JSON格式
            except:
                image_features = None
        elif not image_features:
            image_features = None

        # 插入新产品
        insert_sql = """
            INSERT INTO products
            (image_name, image_url, product_name, main_type, sub_model, form_classification,
             online_time, attributes, sales_status, chip_config, product_params,
             price_tier1, price_tier2, price_tier3, main_color, input_interface,
             output_interfaces, cable_material, supports_fast_charging, supports_audio, image_features)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        cursor.execute(insert_sql, (
            data['image_name'],
            data.get('image_url', ''),
            data['product_name'],
            data['main_type'],
            data.get('sub_model', ''),
            data.get('form_classification', ''),
            data.get('online_time', ''),
            data.get('attributes', ''),
            data.get('sales_status', '在售'),
            data.get('chip_config', ''),
            data.get('product_params', ''),
            data.get('price_tier1'),
            data.get('price_tier2'),
            data.get('price_tier3'),
            data.get('main_color', ''),
            data.get('input_interface', ''),
            output_interfaces,
            data.get('cable_material', ''),
            data.get('supports_fast_charging', False),
            data.get('supports_audio', False),
            image_features
        ))

        product_id = cursor.lastrowid
        connection.commit()
        cursor.close()
        connection.close()

        # 如果有图片URL，尝试同步到向量数据库
        if data.get('image_url') and vector_manager:
            try:
                vector_manager.sync_product_to_vector_db(
                    product_id,
                    data['image_url'],
                    data['product_name']
                )
                logger.info(f"产品 {product_id} 已同步到向量数据库")
            except Exception as e:
                logger.warning(f"同步产品 {product_id} 到向量数据库失败: {e}")

        return jsonify({
            'success': True,
            'message': '产品创建成功',
            'product_id': product_id
        })

    except Exception as e:
        logger.error(f"创建产品失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/products/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    """更新产品信息"""
    try:
        data = request.json

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor()

        # 检查产品是否存在
        cursor.execute("SELECT id, image_name FROM products WHERE id = %s", (product_id,))
        existing = cursor.fetchone()
        if not existing:
            cursor.close()
            connection.close()
            return jsonify({'success': False, 'error': '产品不存在'}), 404

        # 如果更新了图片名称，检查是否与其他产品冲突
        if data.get('image_name') and data['image_name'] != existing[1]:
            cursor.execute("SELECT id FROM products WHERE image_name = %s AND id != %s",
                         (data['image_name'], product_id))
            if cursor.fetchone():
                cursor.close()
                connection.close()
                return jsonify({'success': False, 'error': '图片名称已被其他产品使用'}), 400

        # 处理JSON字段
        output_interfaces = data.get('output_interfaces', '')
        if output_interfaces and isinstance(output_interfaces, str):
            try:
                import json
                json.loads(output_interfaces)  # 验证JSON格式
            except:
                output_interfaces = None
        elif not output_interfaces:
            # 如果为空字符串或None，设置为NULL
            output_interfaces = None

        # 处理image_features字段
        image_features = data.get('image_features', '')
        if image_features and isinstance(image_features, str):
            try:
                import json
                json.loads(image_features)  # 验证JSON格式
            except:
                image_features = None
        elif not image_features:
            image_features = None

        # 更新产品信息
        update_sql = """
            UPDATE products SET
                image_name = %s, image_url = %s, product_name = %s, main_type = %s,
                sub_model = %s, form_classification = %s, online_time = %s, attributes = %s,
                sales_status = %s, chip_config = %s, product_params = %s,
                price_tier1 = %s, price_tier2 = %s, price_tier3 = %s,
                main_color = %s, input_interface = %s, output_interfaces = %s, cable_material = %s,
                supports_fast_charging = %s, supports_audio = %s, image_features = %s, updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """

        cursor.execute(update_sql, (
            data.get('image_name', existing[1]),
            data.get('image_url', ''),
            data.get('product_name', ''),
            data.get('main_type', ''),
            data.get('sub_model', ''),
            data.get('form_classification', ''),
            data.get('online_time', ''),
            data.get('attributes', ''),
            data.get('sales_status', '在售'),
            data.get('chip_config', ''),
            data.get('product_params', ''),
            data.get('price_tier1'),
            data.get('price_tier2'),
            data.get('price_tier3'),
            data.get('main_color', ''),
            data.get('input_interface', ''),
            output_interfaces,
            data.get('cable_material', ''),
            data.get('supports_fast_charging', False),
            data.get('supports_audio', False),
            image_features,
            product_id
        ))

        connection.commit()
        cursor.close()
        connection.close()

        # 如果更新了图片URL，重新同步到向量数据库
        if data.get('image_url') and vector_manager:
            try:
                vector_manager.sync_product_to_vector_db(
                    product_id,
                    data['image_url'],
                    data.get('product_name', '')
                )
                logger.info(f"产品 {product_id} 已重新同步到向量数据库")
            except Exception as e:
                logger.warning(f"重新同步产品 {product_id} 到向量数据库失败: {e}")

        return jsonify({
            'success': True,
            'message': '产品更新成功'
        })

    except Exception as e:
        logger.error(f"更新产品失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    """删除产品"""
    try:
        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor()

        # 检查产品是否存在
        cursor.execute("SELECT id FROM products WHERE id = %s", (product_id,))
        if not cursor.fetchone():
            cursor.close()
            connection.close()
            return jsonify({'success': False, 'error': '产品不存在'}), 404

        # 删除产品
        cursor.execute("DELETE FROM products WHERE id = %s", (product_id,))
        connection.commit()
        cursor.close()
        connection.close()

        # 从向量数据库中删除
        if vector_manager:
            try:
                doc_id = f"product_{product_id}"
                vector_manager.collection.delete(ids=[doc_id])
                logger.info(f"产品 {product_id} 已从向量数据库删除")
            except Exception as e:
                logger.warning(f"从向量数据库删除产品 {product_id} 失败: {e}")

        return jsonify({
            'success': True,
            'message': '产品删除成功'
        })

    except Exception as e:
        logger.error(f"删除产品失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/products/batch-delete', methods=['POST'])
def batch_delete_products():
    """批量删除产品"""
    try:
        data = request.json
        product_ids = data.get('product_ids', [])

        if not product_ids:
            return jsonify({'success': False, 'error': '缺少产品ID列表'}), 400

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor()

        # 批量删除产品
        placeholders = ','.join(['%s'] * len(product_ids))
        cursor.execute(f"DELETE FROM products WHERE id IN ({placeholders})", product_ids)
        deleted_count = cursor.rowcount
        connection.commit()
        cursor.close()
        connection.close()

        # 从向量数据库中批量删除
        if vector_manager:
            try:
                doc_ids = [f"product_{pid}" for pid in product_ids]
                vector_manager.collection.delete(ids=doc_ids)
                logger.info(f"批量删除 {len(product_ids)} 个产品的向量数据")
            except Exception as e:
                logger.warning(f"批量删除向量数据失败: {e}")

        return jsonify({
            'success': True,
            'message': f'成功删除 {deleted_count} 个产品'
        })

    except Exception as e:
        logger.error(f"批量删除产品失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/vector/batch-sync', methods=['POST'])
def batch_sync_vector():
    """批量同步产品到向量数据库"""
    try:
        data = request.json
        product_ids = data.get('product_ids', [])
        user_id = data.get('user_id', 'admin')

        if not product_ids:
            return jsonify({'success': False, 'error': '缺少产品ID列表'}), 400

        if not vector_manager:
            return jsonify({'success': False, 'error': '向量数据库未初始化'}), 500

        connection = get_db_connection()
        if not connection:
            return jsonify({'success': False, 'error': '数据库连接失败'}), 500

        cursor = connection.cursor(dictionary=True)

        # 获取指定产品信息
        placeholders = ','.join(['%s'] * len(product_ids))
        cursor.execute(f"""
            SELECT id, product_name, image_url, main_type, sub_model
            FROM products
            WHERE id IN ({placeholders}) AND image_url IS NOT NULL AND image_url != ''
        """, product_ids)

        products = cursor.fetchall()
        cursor.close()
        connection.close()

        success_count = 0
        failed_count = 0

        for product in products:
            try:
                if vector_manager.sync_product_to_vector_db(
                    product['id'],
                    product['image_url'],
                    product['product_name']
                ):
                    success_count += 1
                else:
                    failed_count += 1
            except Exception as e:
                logger.error(f"同步产品 {product['id']} 失败: {e}")
                failed_count += 1

        return jsonify({
            'success': True,
            'message': f'批量同步完成: 成功 {success_count}, 失败 {failed_count}',
            'success_count': success_count,
            'failed_count': failed_count
        })

    except Exception as e:
        logger.error(f"批量同步向量数据失败: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/debug/vector-db', methods=['GET'])
def debug_vector_db():
    """调试向量数据库状态"""
    global vector_manager

    try:
        if not vector_manager:
            return jsonify({
                'success': False,
                'error': 'vector_manager未初始化',
                'suggestion': '请先调用 /api/init 初始化系统'
            })

        debug_info = {
            'vector_db_path': vector_manager.vector_db_path,
            'collection_name': vector_manager.collection.name if vector_manager.collection else 'None',
            'total_count': 0,
            'sample_records': [],
            'mysql_connection_status': vector_manager.mysql_connection is not None,
            'chroma_client_status': vector_manager.chroma_client is not None
        }

        # 获取总记录数
        try:
            debug_info['total_count'] = vector_manager.collection.count()
        except Exception as e:
            debug_info['count_error'] = str(e)

        # 获取样本记录
        try:
            sample_data = vector_manager.collection.get(limit=10, include=['metadatas'])
            debug_info['sample_records'] = [
                {
                    'id': sample_data['ids'][i],
                    'metadata': sample_data['metadatas'][i] if i < len(sample_data['metadatas']) else {}
                }
                for i in range(len(sample_data['ids']))
            ]
        except Exception as e:
            debug_info['sample_error'] = str(e)

        # 检查数据库文件是否存在
        import os
        db_path = vector_manager.vector_db_path
        debug_info['db_path_exists'] = os.path.exists(db_path)
        if os.path.exists(db_path):
            debug_info['db_path_contents'] = os.listdir(db_path)

        # 获取同步状态
        try:
            sync_status = vector_manager.get_sync_status()
            debug_info['sync_status'] = sync_status
        except Exception as e:
            debug_info['sync_status_error'] = str(e)

        return jsonify({
            'success': True,
            'debug_info': debug_info
        })

    except Exception as e:
        logger.error(f"向量数据库调试失败: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        })

@app.route('/api/analyze/image-features', methods=['POST'])
def analyze_image_features():
    """分析图像并生成特征数据"""
    try:
        data = request.json
        image_url = data.get('image_url')

        if not image_url:
            return jsonify({'success': False, 'error': '缺少图片URL'}), 400

        logger.info(f"开始分析图像特征: {image_url}")

        # 导入图像分析模块
        try:
            from scripts.import_image_analysis import analyze_image_with_qwen, parse_json_from_analysis
            from openai import OpenAI
        except ImportError as e:
            logger.error(f"导入模块失败: {e}")
            return jsonify({'success': False, 'error': f'导入模块失败: {str(e)}'}), 500

        # 初始化AI客户端
        api_key = "sk-01f0ae598ab64988b67a124e21036831"  # 这里应该从配置文件读取
        try:
            client = OpenAI(
                api_key=api_key,
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
        except Exception as e:
            logger.error(f"初始化AI客户端失败: {e}")
            return jsonify({'success': False, 'error': f'初始化AI客户端失败: {str(e)}'}), 500

        # 构建分析提示词
        prompt = """
请作为专业的数据线产品分析专家，对图片中的产品进行简洁准确的分析。
请严格按照以下JSON格式输出：

{
  "basic_info": {
    "product_category": "充电线|音频线|数据线|转接头|多功能线",
    "estimated_length": "短线|标准|长线"
  },
  "appearance": {
    "main_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "detail_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "has_brand_logo": true|false,
    "brand_name": "品牌名称或空字符串"
  },
  "interfaces": {
    "input_interface": "Type-C|Type-A|Micro-USB|Lightning|3.5mm音频|HDMI",
    "output_interfaces": ["接口类型列表"],
    "total_ports": 接口总数
  },
  "cable_properties": {
    "outer_material": "编织材质|塑料材质|金属材质|橡胶材质",
    "cable_structure": "一体式|分体式|转接头式"
  },
  "functions": {
    "supports_fast_charging": true|false,
    "supports_audio": true|false,
    "supports_data_transfer": true|false
  }
}

分析要求：
1. 重点关注接口类型、颜色、材质、功能特性
2. 所有字段必须填写，枚举值必须从给定选项选择
3. 基于图片实际内容进行客观分析
4. 保持输出简洁准确
"""

        # 分析图片
        try:
            analysis_result = analyze_image_with_qwen(client, image_url, prompt)
        except Exception as e:
            logger.error(f"调用AI分析失败: {e}")
            return jsonify({'success': False, 'error': f'调用AI分析失败: {str(e)}'}), 500

        if not analysis_result:
            logger.error("AI分析返回空结果")
            return jsonify({'success': False, 'error': 'AI分析返回空结果'}), 500

        # 解析JSON特征
        try:
            features = parse_json_from_analysis(analysis_result)
        except Exception as e:
            logger.error(f"解析分析结果失败: {e}")
            return jsonify({'success': False, 'error': f'解析分析结果失败: {str(e)}'}), 500

        if not features:
            logger.error(f"特征解析失败，原始结果: {analysis_result[:200]}...")
            return jsonify({'success': False, 'error': '特征解析失败，无法从分析结果中提取有效JSON'}), 500

        logger.info(f"图像特征分析成功: {features}")

        return jsonify({
            'success': True,
            'features': features,
            'message': '图像特征分析成功'
        })

    except Exception as e:
        logger.error(f"分析图像特征失败: {e}")
        return jsonify({'success': False, 'error': f'分析图像特征失败: {str(e)}'}), 500

if __name__ == '__main__':
    try:
        # 加载配置
        load_config()

        # 初始化服务
        init_cos_client()
        init_similarity_analyzer()
        init_openai_client()

        # 启动服务
        host = config.get('SERVER', 'host')
        port = config.getint('SERVER', 'port')
        debug = config.getboolean('SERVER', 'debug')

        logger.info(f"启动API服务: http://{host}:{port}")
        app.run(host=host, port=port, debug=debug)

    except Exception as e:
        logger.error(f"服务启动失败: {e}")
        sys.exit(1)