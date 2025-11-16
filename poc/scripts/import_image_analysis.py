#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片分析数据导入脚本
直接分析产品图片并将结构化特征保存到MySQL数据库
参考 batch_analyze_images.py 的逻辑，生成JSON后直接保存到products数据库的image_features字段
"""

import os
import sys
import mysql.connector
from mysql.connector import Error
import json
import re
from openai import OpenAI
import logging
import time

# 添加父目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def analyze_image_with_qwen(client, image_url, prompt):
    """使用阿里百练的qwen-vl-max模型分析图片"""
    try:
        completion = client.chat.completions.create(
            model="qwen-vl-max",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": image_url
                            }
                        },
                        {
                            "type": "text",
                            "text": prompt
                        }
                    ]
                }
            ],
            temperature=0.1
        )

        return completion.choices[0].message.content

    except Exception as e:
        logger.error(f"分析图片失败 {image_url}: {e}")
        return None

def parse_json_from_analysis(analysis_text):
    """从分析文本中提取JSON"""
    if not analysis_text:
        return None

    try:
        # 尝试直接解析JSON
        return json.loads(analysis_text)
    except json.JSONDecodeError:
        # 如果直接解析失败，尝试提取JSON部分
        json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group())
            except json.JSONDecodeError:
                pass

        logger.warning(f"无法解析JSON: {analysis_text[:100]}...")
        return None

class ImageAnalysisImporter:
    def __init__(self, db_config, api_key=None):
        """初始化导入器"""
        self.db_config = db_config
        self.connection = None

        # 初始化OpenAI客户端
        if api_key:
            self.client = OpenAI(
                api_key=api_key,
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
            )
        else:
            self.client = None
            logger.warning("未提供API密钥，将跳过图片分析")
    
    def connect_database(self):
        """连接数据库"""
        try:
            self.connection = mysql.connector.connect(**self.db_config)
            logger.info("数据库连接成功")
            return True
        except Error as e:
            logger.error(f"数据库连接失败: {e}")
            return False
    
    def get_analysis_prompt(self):
        """获取图片分析提示词"""
        return """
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

    def get_products_need_analysis(self):
        """获取需要分析的产品列表"""
        try:
            cursor = self.connection.cursor(dictionary=True)

            # 查询有图片但没有特征分析的产品
            sql = """
            SELECT id, image_name, image_url, product_name
            FROM products
            WHERE image_name IS NOT NULL
            AND image_name != ''
            AND (image_features IS NULL OR JSON_LENGTH(image_features) = 0)
            ORDER BY id
            """

            cursor.execute(sql)
            products = cursor.fetchall()

            logger.info(f"找到 {len(products)} 个需要分析的产品")
            return products

        except Error as e:
            logger.error(f"查询需要分析的产品失败: {e}")
            return []

    def analyze_and_save_product(self, product):
        """分析单个产品并保存特征"""
        try:
            image_name = product['image_name']
            image_url = product['image_url']
            product_id = product['id']
            product_name = product['product_name']

            logger.info(f"正在分析产品: {product_name} ({image_name})")

            # 分析图片
            prompt = self.get_analysis_prompt()
            analysis_result = analyze_image_with_qwen(self.client, image_url, prompt)

            if not analysis_result:
                logger.warning(f"图片分析失败: {image_name}")
                return False

            # 解析JSON特征
            features = parse_json_from_analysis(analysis_result)

            if not features:
                logger.warning(f"特征解析失败: {image_name}")
                return False

            # 保存到数据库
            cursor = self.connection.cursor()
            update_sql = """
            UPDATE products
            SET image_features = %s,
                main_color = %s,
                input_interface = %s,
                output_interfaces = %s,
                cable_material = %s,
                supports_fast_charging = %s,
                supports_audio = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """

            # 提取核心特征用于快速查询
            main_color = features.get('appearance', {}).get('main_color', '')
            input_interface = features.get('interfaces', {}).get('input_interface', '')
            output_interfaces = json.dumps(features.get('interfaces', {}).get('output_interfaces', []), ensure_ascii=False)
            cable_material = features.get('cable_properties', {}).get('outer_material', '')
            supports_fast_charging = features.get('functions', {}).get('supports_fast_charging', False)
            supports_audio = features.get('functions', {}).get('supports_audio', False)

            cursor.execute(update_sql, (
                json.dumps(features, ensure_ascii=False),
                main_color,
                input_interface,
                output_interfaces,
                cable_material,
                supports_fast_charging,
                supports_audio,
                product_id
            ))

            self.connection.commit()
            logger.info(f"✅ 分析完成: {product_name}")
            return True

        except Exception as e:
            logger.error(f"分析产品失败 {product.get('product_name', 'unknown')}: {e}")
            return False
    
    def run_analysis(self):
        """运行图片分析流程"""
        if not self.client:
            logger.error("未提供API密钥，无法进行图片分析")
            return False

        # 获取需要分析的产品
        products = self.get_products_need_analysis()

        if not products:
            logger.info("没有需要分析的产品")
            return True

        logger.info(f"开始分析 {len(products)} 个产品...")

        success_count = 0
        error_count = 0

        for i, product in enumerate(products):
            logger.info(f"进度: {i+1}/{len(products)}")

            if self.analyze_and_save_product(product):
                success_count += 1
            else:
                error_count += 1

            # 添加延迟避免API限制
            if i < len(products) - 1:  # 最后一个不需要延迟
                time.sleep(1)

        logger.info(f"图片分析完成! 成功: {success_count} 个, 失败: {error_count} 个")
        return error_count == 0
    
    def close_connection(self):
        """关闭数据库连接"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
            logger.info("数据库连接已关闭")

def main():
    """主函数"""
    # 数据库配置
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': '02210818',
        'database': 'quotation_system',
        'charset': 'utf8mb4',
        'autocommit': False
    }

    # API密钥（用于图片分析）
    api_key = "sk-01f0ae598ab64988b67a124e21036831"  # 请修改为您的API密钥

    print("=" * 60)
    print("智能产品图片分析工具")
    print("=" * 60)
    print()

    # 创建导入器并执行分析
    importer = ImageAnalysisImporter(db_config, api_key)

    try:
        if importer.connect_database():
            if importer.run_analysis():
                print("\n" + "=" * 60)
                print("图片分析完成! 所有产品特征已保存到数据库。")
                print("=" * 60)
            else:
                print("\n" + "=" * 60)
                print("图片分析完成，但有部分失败。请检查日志。")
                print("=" * 60)
        else:
            print("数据库连接失败，请检查配置")
    finally:
        importer.close_connection()

if __name__ == "__main__":
    # 添加time导入
    import time
    main()
