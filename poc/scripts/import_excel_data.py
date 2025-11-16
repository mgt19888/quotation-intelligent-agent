#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Excel数据导入脚本
将副本销售产品目录.xlsx中的数据导入到MySQL数据库
"""

import os
import sys
import pandas as pd
import mysql.connector
from mysql.connector import Error
import json
from datetime import datetime
import logging

# 添加父目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ExcelDataImporter:
    def __init__(self, db_config):
        """初始化导入器"""
        self.db_config = db_config
        self.connection = None
        
    def connect_database(self):
        """连接数据库"""
        try:
            self.connection = mysql.connector.connect(**self.db_config)
            logger.info("数据库连接成功")
            return True
        except Error as e:
            logger.error(f"数据库连接失败: {e}")
            return False
    
    def create_tables(self):
        """创建数据库表"""
        create_products_table = """
        CREATE TABLE IF NOT EXISTS products (
            id INT PRIMARY KEY AUTO_INCREMENT,
            image_name VARCHAR(255) NOT NULL,
            image_url TEXT,

            -- 基本产品信息
            product_name VARCHAR(255),
            main_type VARCHAR(100),
            sub_model VARCHAR(100),
            form_classification VARCHAR(255),
            online_time VARCHAR(50),
            attributes VARCHAR(50),
            sales_status VARCHAR(50),
            chip_config VARCHAR(255),
            product_params TEXT,

            -- 价格信息
            price_tier1 DECIMAL(10,2) COMMENT '一档(2PCS以下)',
            price_tier2 DECIMAL(10,2) COMMENT '二档(500PCS以内)',
            price_tier3 DECIMAL(10,2) COMMENT '三档(3000PCS以上)',

            -- 图片特征 (JSON格式)
            image_features JSON COMMENT '图片分析特征',

            -- 核心硬件特征
            main_color VARCHAR(50),
            input_interface VARCHAR(50),
            output_interfaces JSON,
            cable_material VARCHAR(50),
            supports_fast_charging BOOLEAN DEFAULT FALSE,
            supports_audio BOOLEAN DEFAULT FALSE,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

            -- 复合唯一键：产品名称 + 主类型 + 次型号
            UNIQUE KEY uk_product_variant (product_name, main_type, sub_model),

            -- 索引
            INDEX idx_image_name (image_name),
            INDEX idx_main_type (main_type),
            INDEX idx_form_classification (form_classification),
            INDEX idx_chip_config (chip_config),
            INDEX idx_main_color (main_color),
            INDEX idx_input_interface (input_interface),
            FULLTEXT idx_product_params (product_params)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
        """
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(create_products_table)
            self.connection.commit()
            logger.info("数据库表创建成功")
            return True
        except Error as e:
            logger.error(f"创建表失败: {e}")
            return False
    
    def clean_price_value(self, value):
        """清理价格数据"""
        if pd.isna(value) or value == '' or str(value).strip() == '':
            return None
        try:
            # 移除可能的空格和非数字字符
            clean_value = str(value).strip()
            if clean_value == 'nan' or clean_value.lower() == 'none':
                return None
            return float(clean_value)
        except (ValueError, TypeError):
            return None

    def construct_cos_url(self, image_name):
        """构造腾讯云COS图片地址"""
        if not image_name:
            return None
        base_url = "https://qimai-1302904596.cos.ap-guangzhou.myqcloud.com/%E5%AF%B9%E6%A0%87%E5%9B%BE%E7%89%87%2F"
        return base_url + image_name

    def get_existing_product_variants(self):
        """获取数据库中已存在的产品变体（产品名+主类型+次型号组合）"""
        try:
            cursor = self.connection.cursor(dictionary=True)

            # 查询已存在的产品变体组合
            cursor.execute("""
                SELECT product_name, main_type, sub_model
                FROM products
                WHERE product_name IS NOT NULL
            """)

            existing_variants = set()
            for row in cursor.fetchall():
                # 创建唯一标识：产品名+主类型+次型号
                variant_key = (
                    row['product_name'] or '',
                    row['main_type'] or '',
                    row['sub_model'] or ''
                )
                existing_variants.add(variant_key)

            logger.info(f"数据库中已存在 {len(existing_variants)} 个不同的产品变体")
            return existing_variants

        except Error as e:
            logger.error(f"查询已存在产品变体失败: {e}")
            return set()

    def create_product_variant_key(self, product_name, main_type, sub_model):
        """创建产品变体唯一标识"""
        return (
            str(product_name).strip() if pd.notna(product_name) else '',
            str(main_type).strip() if pd.notna(main_type) else '',
            str(sub_model).strip() if pd.notna(sub_model) else ''
        )
    
    def import_excel_data(self, excel_path, incremental=True):
        """导入Excel数据"""
        try:
            # 读取Excel文件
            logger.info(f"正在读取Excel文件: {excel_path}")
            df = pd.read_excel(excel_path, header=0)

            # 清理列名
            df.columns = df.columns.str.strip()
            logger.info(f"Excel文件读取成功，共 {len(df)} 行数据")

            # 获取已存在的产品变体（用于增量导入）
            existing_variants = set()
            if incremental:
                existing_variants = self.get_existing_product_variants()

            # 准备插入SQL - 包含image_url字段
            insert_sql = """
            INSERT INTO products
            (image_name, image_url, product_name, main_type, sub_model, form_classification,
             online_time, attributes, sales_status, chip_config, product_params,
             price_tier1, price_tier2, price_tier3)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
            image_url = VALUES(image_url),
            main_type = VALUES(main_type),
            sub_model = VALUES(sub_model),
            form_classification = VALUES(form_classification),
            online_time = VALUES(online_time),
            attributes = VALUES(attributes),
            sales_status = VALUES(sales_status),
            chip_config = VALUES(chip_config),
            product_params = VALUES(product_params),
            price_tier1 = VALUES(price_tier1),
            price_tier2 = VALUES(price_tier2),
            price_tier3 = VALUES(price_tier3),
            updated_at = CURRENT_TIMESTAMP
            """
            
            cursor = self.connection.cursor()
            success_count = 0
            error_count = 0
            skipped_count = 0

            for index, row in df.iterrows():
                try:
                    # 检查必要字段
                    if pd.isna(row['名称']) or str(row['名称']).strip() == '':
                        continue

                    product_name = str(row['名称']).strip()
                    main_type = str(row['主类型']).strip() if pd.notna(row['主类型']) else ''
                    sub_model = str(row['次型号']).strip() if pd.notna(row['次型号']) else ''

                    # 创建产品变体唯一标识
                    variant_key = self.create_product_variant_key(product_name, main_type, sub_model)

                    # 增量导入：跳过已存在的产品变体（除非是强制全量导入）
                    if incremental and variant_key in existing_variants:
                        skipped_count += 1
                        continue

                    # 构造图片名称和URL
                    image_name = f"{product_name}.png"
                    image_url = self.construct_cos_url(image_name)

                    # 处理价格数据 - 参考extract_product_info.py的逻辑
                    price1 = None
                    price2 = None
                    price3 = None

                    # 尝试从不同的列位置获取价格信息
                    try:
                        # 首先尝试按列名获取
                        if '一档(2PCS以下)' in df.columns:
                            price1 = self.clean_price_value(row.get('一档(2PCS以下)', ''))
                        if '二档(500PCS以内)' in df.columns:
                            price2 = self.clean_price_value(row.get('二档(500PCS以内)', ''))
                        if '三档(3000PCS以上)' in df.columns:
                            price3 = self.clean_price_value(row.get('三档(3000PCS以上)', ''))

                        # 如果按列名获取失败，尝试按位置获取（参考extract_product_info.py）
                        if price1 is None and len(row) > 26:
                            price1 = self.clean_price_value(row.iloc[26])
                        if price2 is None and len(row) > 27:
                            price2 = self.clean_price_value(row.iloc[27])
                        if price3 is None and len(row) > 28:
                            price3 = self.clean_price_value(row.iloc[28])

                    except Exception as e:
                        logger.warning(f"提取价格信息时出错 (行 {index + 1}): {e}")

                    # 处理时间字段
                    online_time = str(row['上线时间']) if pd.notna(row['上线时间']) else None
                    if online_time and online_time.lower() in ['nan', 'none', '']:
                        online_time = None

                    # 执行插入
                    cursor.execute(insert_sql, (
                        image_name,  # image_name
                        image_url,   # image_url
                        product_name,  # product_name
                        main_type if main_type else None,  # main_type
                        sub_model if sub_model else None,  # sub_model
                        str(row['形态分类']).strip() if pd.notna(row['形态分类']) else None,  # form_classification
                        online_time,  # online_time
                        str(row['属性']).strip() if pd.notna(row['属性']) else None,  # attributes
                        str(row['销售状态']).strip() if pd.notna(row['销售状态']) else None,  # sales_status
                        str(row['芯片配置']).strip() if pd.notna(row['芯片配置']) else None,  # chip_config
                        str(row['产品参数']).strip() if pd.notna(row['产品参数']) else None,  # product_params
                        price1,  # price_tier1
                        price2,  # price_tier2
                        price3   # price_tier3
                    ))
                    success_count += 1

                    if success_count % 100 == 0:
                        logger.info(f"已处理 {success_count} 条记录")

                except Exception as e:
                    error_count += 1
                    logger.warning(f"处理第 {index + 1} 行数据时出错: {e}")
                    continue
            
            # 提交事务
            self.connection.commit()
            logger.info(f"数据导入完成! 成功: {success_count} 条, 错误: {error_count} 条, 跳过: {skipped_count} 条")
            return True
            
        except Exception as e:
            logger.error(f"导入Excel数据失败: {e}")
            if self.connection:
                self.connection.rollback()
            return False
    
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
    
    # Excel文件路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(os.path.dirname(current_dir))
    excel_path = os.path.join(parent_dir, "副本销售产品目录.xlsx")
    
    if not os.path.exists(excel_path):
        logger.error(f"Excel文件不存在: {excel_path}")
        return
    
    print("=" * 60)
    print("Excel数据导入工具")
    print("=" * 60)
    print("1. 增量导入 (只导入新产品)")
    print("2. 全量导入 (导入所有产品，覆盖已存在的)")
    print("=" * 60)

    choice = input("请选择导入模式 (1/2): ").strip()
    incremental = choice != '2'

    mode_text = "增量导入" if incremental else "全量导入"
    print(f"\n开始执行 {mode_text}...")

    # 创建导入器并执行导入
    importer = ExcelDataImporter(db_config)

    try:
        if importer.connect_database():
            if importer.create_tables():
                if importer.import_excel_data(excel_path, incremental=incremental):
                    print(f"\n{mode_text}完成!")
                else:
                    print(f"\n{mode_text}失败!")
    finally:
        importer.close_connection()

if __name__ == "__main__":
    main()
