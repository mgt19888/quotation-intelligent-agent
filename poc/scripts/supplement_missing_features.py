#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
补充缺失的产品特征数据
"""

import os
import sys
import json
import logging
import mysql.connector
from mysql.connector import Error
from openai import OpenAI

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 数据库配置
DB_CONFIG = {
    'host': '101.126.132.177',
    'user': 'quotation_system',
    'password': 'nnCHwKWCaXL7WWmw',
    'database': 'quotation_system',
    'charset': 'utf8mb4'
}

class FeatureSupplementer:
    def __init__(self):
        self.connection = None
        self.openai_client = None
        self._init_db_connection()
        self._init_openai_client()
    
    def _init_db_connection(self):
        """初始化数据库连接"""
        try:
            self.connection = mysql.connector.connect(**DB_CONFIG)
            logger.info("数据库连接成功")
        except Error as e:
            logger.error(f"数据库连接失败: {e}")
            raise
    
    def _init_openai_client(self):
        """初始化OpenAI客户端"""
        try:
            self.openai_client = OpenAI(
                api_key="sk-01f0ae598ab64988b67a124e21036831",
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
            logger.info("OpenAI客户端初始化成功")
        except Exception as e:
            logger.error(f"OpenAI客户端初始化失败: {e}")
            raise
    
    def get_missing_features_products(self):
        """获取缺失特征的产品"""
        try:
            cursor = self.connection.cursor(dictionary=True)
            
            sql = """
            SELECT id, product_name, image_url, main_type, sub_model, 
                   form_classification, chip_config, product_params
            FROM products 
            WHERE sales_status LIKE '%销售中%' 
            AND image_features IS NULL
            ORDER BY id
            """
            
            cursor.execute(sql)
            products = cursor.fetchall()
            cursor.close()
            
            logger.info(f"找到 {len(products)} 个缺失特征的产品")
            return products
            
        except Error as e:
            logger.error(f"查询缺失特征产品失败: {e}")
            return []
    
    def analyze_product_features(self, product):
        """分析单个产品的特征"""
        try:
            image_url = product['image_url']
            if not image_url:
                logger.warning(f"产品 {product['id']} 没有图片URL")
                return None
            
            # 构建分析提示词
            analysis_prompt = f"""
请作为专业的数据线产品分析专家，对图片中的产品进行详细分析。

产品信息参考：
- 产品名称：{product['product_name']}
- 主类型：{product['main_type']}
- 次型号：{product['sub_model']}
- 形态分类：{product['form_classification']}
- 芯片配置：{product['chip_config']}
- 产品参数：{product['product_params']}

请严格按照以下JSON格式输出：

{{
  "basic_info": {{
    "product_category": "充电线|音频线|数据线|转接头|多功能线|HDMI线|VGA线",
    "estimated_length": "短线|标准|长线"
  }},
  "appearance": {{
    "main_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "detail_color": "黑色|白色|灰色|银色|金色|蓝色|红色|其他",
    "has_brand_logo": true|false,
    "brand_name": "品牌名称或空字符串"
  }},
  "interfaces": {{
    "input_interface": "Type-C|Type-A|Micro-USB|Lightning|3.5mm音频|HDMI|VGA",
    "output_interfaces": ["接口类型列表"],
    "total_ports": 接口总数
  }},
  "cable_properties": {{
    "outer_material": "编织材质|塑料材质|金属材质|橡胶材质",
    "cable_structure": "一体式|分体式|转接头式"
  }},
  "functions": {{
    "supports_fast_charging": true|false,
    "supports_audio": true|false,
    "supports_data_transfer": true|false
  }}
}}

分析要求：
1. 结合图片内容和产品信息进行综合分析
2. 重点关注接口类型、颜色、材质、功能特性
3. 所有字段必须填写，枚举值必须从给定选项选择
4. 保持输出简洁准确
"""
            
            # 调用AI分析
            response = self.openai_client.chat.completions.create(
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
            
            # 解析结果
            analysis_text = response.choices[0].message.content
            try:
                features = json.loads(analysis_text)
                logger.info(f"产品 {product['id']} 特征分析成功")
                return features
            except json.JSONDecodeError:
                # 尝试提取JSON部分
                import re
                json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
                if json_match:
                    features = json.loads(json_match.group())
                    logger.info(f"产品 {product['id']} 特征分析成功（提取JSON）")
                    return features
                else:
                    logger.error(f"产品 {product['id']} 特征分析失败：无法解析JSON")
                    return None
                    
        except Exception as e:
            logger.error(f"产品 {product['id']} 特征分析失败: {e}")
            return None
    
    def update_product_features(self, product_id, features):
        """更新产品特征到数据库"""
        try:
            cursor = self.connection.cursor()
            
            sql = """
            UPDATE products 
            SET image_features = %s,
                main_color = %s,
                input_interface = %s,
                output_interfaces = %s,
                supports_fast_charging = %s,
                supports_audio = %s
            WHERE id = %s
            """
            
            # 提取核心字段
            main_color = features.get('appearance', {}).get('main_color', '')
            input_interface = features.get('interfaces', {}).get('input_interface', '')
            output_interfaces = json.dumps(features.get('interfaces', {}).get('output_interfaces', []))
            supports_fast_charging = features.get('functions', {}).get('supports_fast_charging', False)
            supports_audio = features.get('functions', {}).get('supports_audio', False)
            
            cursor.execute(sql, (
                json.dumps(features, ensure_ascii=False),
                main_color,
                input_interface,
                output_interfaces,
                supports_fast_charging,
                supports_audio,
                product_id
            ))
            
            self.connection.commit()
            cursor.close()
            
            logger.info(f"产品 {product_id} 特征更新成功")
            return True
            
        except Error as e:
            logger.error(f"产品 {product_id} 特征更新失败: {e}")
            return False
    
    def supplement_all_missing_features(self):
        """补充所有缺失的特征"""
        products = self.get_missing_features_products()
        
        if not products:
            logger.info("没有需要补充特征的产品")
            return
        
        success_count = 0
        failed_count = 0
        
        for product in products:
            logger.info(f"正在处理产品 {product['id']}: {product['product_name']}")
            
            # 分析特征
            features = self.analyze_product_features(product)
            if not features:
                failed_count += 1
                continue
            
            # 更新到数据库
            if self.update_product_features(product['id'], features):
                success_count += 1
            else:
                failed_count += 1
        
        logger.info(f"特征补充完成：成功 {success_count}，失败 {failed_count}")
    
    def close(self):
        """关闭连接"""
        if self.connection:
            self.connection.close()

def main():
    """主函数"""
    supplementer = FeatureSupplementer()
    
    try:
        supplementer.supplement_all_missing_features()
    finally:
        supplementer.close()

if __name__ == "__main__":
    main()
