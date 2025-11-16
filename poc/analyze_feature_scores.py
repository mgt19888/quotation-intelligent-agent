#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析特征匹配分数，理解为什么BA10排名不是第一
"""

import json
import logging
import mysql.connector
from mysql.connector import Error

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_db_connection():
    """获取数据库连接"""
    try:
        connection = mysql.connector.connect(
            host='localhost',
            database='quotation_agent',
            user='root',
            password='123456',
            charset='utf8mb4',
            collation='utf8mb4_unicode_ci'
        )
        return connection
    except Error as e:
        logger.error(f"数据库连接失败: {e}")
        return None

def calculate_feature_similarity_debug(analyzed_features, product_features, product_name):
    """
    计算特征相似度（调试版本）
    """
    try:
        logger.info(f"\n=== 分析产品 {product_name} 的特征匹配 ===")
        
        # 首先检查total_ports是否匹配（严格要求）
        analyzed_total_ports = analyzed_features.get('interfaces', {}).get('total_ports')
        product_total_ports = product_features.get('interfaces', {}).get('total_ports')
        
        logger.info(f"端口数匹配: AI分析={analyzed_total_ports}, 产品={product_total_ports}")
        
        if (analyzed_total_ports is not None and
            product_total_ports is not None and
            analyzed_total_ports != product_total_ports):
            logger.info(f"❌ 端口数不匹配，返回0分")
            return 0.0

        similarity_score = 0.0
        max_possible_score = 0.0

        # 1. 产品类别匹配（权重：40%，最重要）
        analyzed_category = analyzed_features.get('basic_info', {}).get('product_category', '').lower()
        product_category = product_features.get('basic_info', {}).get('product_category', '').lower()
        category_weight = 0.4
        max_possible_score += category_weight
        
        logger.info(f"类别匹配: AI分析='{analyzed_category}', 产品='{product_category}'")

        category_score = 0
        if analyzed_category and product_category:
            if analyzed_category == product_category:
                category_score = category_weight  # 完全匹配
                logger.info(f"  ✅ 完全匹配: +{category_score:.3f}")
            elif analyzed_category in product_category or product_category in analyzed_category:
                category_score = category_weight * 0.7  # 部分匹配
                logger.info(f"  ⚠️  部分匹配: +{category_score:.3f}")
            elif any(keyword in product_category for keyword in ['线', '充电', '数据'] if keyword in analyzed_category):
                category_score = category_weight * 0.5  # 相关匹配
                logger.info(f"  🔸 相关匹配: +{category_score:.3f}")
            else:
                logger.info(f"  ❌ 不匹配: +0")
        similarity_score += category_score

        # 2. 接口类型匹配（权重：30%，很重要）
        analyzed_input = analyzed_features.get('interfaces', {}).get('input_interface', '').lower()
        product_input = product_features.get('interfaces', {}).get('input_interface', '').lower()
        interface_weight = 0.3
        max_possible_score += interface_weight
        
        logger.info(f"接口匹配: AI分析='{analyzed_input}', 产品='{product_input}'")

        interface_score = 0
        if analyzed_input and product_input:
            if analyzed_input == product_input:
                interface_score = interface_weight  # 完全匹配
                logger.info(f"  ✅ 完全匹配: +{interface_score:.3f}")
            elif analyzed_input in product_input or product_input in analyzed_input:
                interface_score = interface_weight * 0.8  # 部分匹配
                logger.info(f"  ⚠️  部分匹配: +{interface_score:.3f}")
            elif any(keyword in product_input for keyword in ['type-c', 'usb', 'lightning'] if keyword in analyzed_input):
                interface_score = interface_weight * 0.6  # 相关匹配
                logger.info(f"  🔸 相关匹配: +{interface_score:.3f}")
            else:
                logger.info(f"  ❌ 不匹配: +0")
        similarity_score += interface_score

        # 3. 颜色匹配（权重：15%，中等重要）
        analyzed_color = analyzed_features.get('appearance', {}).get('main_color', '').lower()
        product_color = product_features.get('appearance', {}).get('main_color', '').lower()
        color_weight = 0.15
        max_possible_score += color_weight
        
        logger.info(f"颜色匹配: AI分析='{analyzed_color}', 产品='{product_color}'")

        color_score = 0
        if analyzed_color and product_color:
            if analyzed_color == product_color:
                color_score = color_weight  # 完全匹配
                logger.info(f"  ✅ 完全匹配: +{color_score:.3f}")
            elif analyzed_color in product_color or product_color in analyzed_color:
                color_score = color_weight * 0.7  # 部分匹配
                logger.info(f"  ⚠️  部分匹配: +{color_score:.3f}")
            else:
                logger.info(f"  ❌ 不匹配: +0")
        similarity_score += color_score

        # 4. 材质匹配（权重：10%，较重要）
        analyzed_material = analyzed_features.get('cable_properties', {}).get('outer_material', '').lower()
        product_material = product_features.get('cable_properties', {}).get('outer_material', '').lower()
        material_weight = 0.1
        max_possible_score += material_weight
        
        logger.info(f"材质匹配: AI分析='{analyzed_material}', 产品='{product_material}'")

        material_score = 0
        if analyzed_material and product_material:
            if analyzed_material == product_material:
                material_score = material_weight  # 完全匹配
                logger.info(f"  ✅ 完全匹配: +{material_score:.3f}")
            elif analyzed_material in product_material or product_material in analyzed_material:
                material_score = material_weight * 0.8  # 部分匹配
                logger.info(f"  ⚠️  部分匹配: +{material_score:.3f}")
            else:
                logger.info(f"  ❌ 不匹配: +0")
        similarity_score += material_score

        # 5. 功能特性匹配（权重：5%，加分项）
        analyzed_functions = analyzed_features.get('functions', {})
        product_functions = product_features.get('functions', {})
        function_weight = 0.05
        max_possible_score += function_weight
        
        logger.info(f"功能匹配: AI分析={analyzed_functions}, 产品={product_functions}")

        function_score = 0
        if analyzed_functions and product_functions:
            matches = 0
            total = 0
            for key in ['supports_audio', 'supports_data_transfer', 'supports_fast_charging']:
                if key in analyzed_functions and key in product_functions:
                    total += 1
                    if analyzed_functions[key] == product_functions[key]:
                        matches += 1
            
            if total > 0:
                function_score = function_weight * (matches / total)
                logger.info(f"  功能匹配度: {matches}/{total} = {matches/total:.1%}, +{function_score:.3f}")
        similarity_score += function_score

        # 归一化到0-1范围
        if max_possible_score > 0:
            normalized_score = similarity_score / max_possible_score
        else:
            normalized_score = 0.0

        logger.info(f"总分: {similarity_score:.3f}/{max_possible_score:.3f} = {normalized_score:.3f}")
        return normalized_score

    except Exception as e:
        logger.error(f"特征相似度计算失败: {e}")
        return 0.0

def analyze_top_products():
    """分析排名前几的产品的特征匹配情况"""
    
    # AI分析的特征（从之前的测试结果中获取）
    analyzed_features = {
        "basic_info": {
            "product_category": "多功能线"
        },
        "interfaces": {
            "input_interface": "Type-C",
            "output_interfaces": ["3.5mm音频"],
            "total_ports": 2
        },
        "appearance": {
            "main_color": "黑色",
            "detail_color": "银色"
        },
        "cable_properties": {
            "outer_material": "编织材质"
        },
        "functions": {
            "supports_audio": True,
            "supports_data_transfer": False,
            "supports_fast_charging": False
        }
    }
    
    # 要分析的产品列表（按排名顺序）
    products_to_analyze = [
        ('BJ06-PRO', 102),
        ('BA07', 52),
        ('BB06', 74),
        ('BB03', 71),
        ('BC01', 78),
        ('BA10', 55)  # 我们关心的产品
    ]
    
    connection = get_db_connection()
    if not connection:
        logger.error("无法连接数据库")
        return
    
    cursor = connection.cursor(dictionary=True)
    
    for product_name, product_id in products_to_analyze:
        try:
            # 获取产品的特征数据
            sql = "SELECT image_features FROM products WHERE id = %s"
            cursor.execute(sql, (product_id,))
            result = cursor.fetchone()
            
            if result and result['image_features']:
                product_features = json.loads(result['image_features'])
                feature_score = calculate_feature_similarity_debug(analyzed_features, product_features, product_name)
                logger.info(f"🎯 {product_name} 最终特征相似度: {feature_score:.3f}")
            else:
                logger.warning(f"产品 {product_name} 没有特征数据")
                
        except Exception as e:
            logger.error(f"分析产品 {product_name} 时出错: {e}")
    
    cursor.close()
    connection.close()

def main():
    """主函数"""
    logger.info("开始分析特征匹配分数...")
    analyze_top_products()
    
    logger.info("\n" + "="*80)
    logger.info("分析总结:")
    logger.info("1. 检查每个产品的特征匹配详情")
    logger.info("2. 理解为什么某些产品排名更高")
    logger.info("3. 找出BA10排名不是第一的原因")
    logger.info("="*80)

if __name__ == "__main__":
    main()
