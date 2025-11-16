#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据导入执行脚本
按顺序执行数据库创建、Excel数据导入、图片分析数据导入
"""

import os
import sys
import subprocess
import mysql.connector
from mysql.connector import Error
import logging

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DataImportRunner:
    def __init__(self, db_config):
        """初始化导入执行器"""
        self.db_config = db_config
        self.script_dir = os.path.dirname(os.path.abspath(__file__))
    
    def create_database(self):
        """创建数据库和表"""
        logger.info("开始创建数据库和表...")
        
        try:
            # 连接MySQL服务器（不指定数据库）
            server_config = self.db_config.copy()
            database_name = server_config.pop('database')
            
            connection = mysql.connector.connect(**server_config)
            cursor = connection.cursor()
            
            # 创建数据库
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            logger.info(f"数据库 {database_name} 创建成功")
            
            # 使用数据库
            cursor.execute(f"USE {database_name}")
            
            # 读取并执行SQL脚本
            sql_file = os.path.join(self.script_dir, "create_database.sql")
            if os.path.exists(sql_file):
                with open(sql_file, 'r', encoding='utf-8') as f:
                    sql_content = f.read()
                
                # 分割SQL语句并执行
                sql_statements = sql_content.split(';')
                for statement in sql_statements:
                    statement = statement.strip()
                    if statement and not statement.startswith('--'):
                        try:
                            cursor.execute(statement)
                        except Error as e:
                            if "already exists" not in str(e).lower():
                                logger.warning(f"执行SQL语句时出现警告: {e}")
                
                connection.commit()
                logger.info("数据库表创建成功")
            else:
                logger.error(f"SQL脚本文件不存在: {sql_file}")
                return False
            
            cursor.close()
            connection.close()
            return True
            
        except Error as e:
            logger.error(f"创建数据库失败: {e}")
            return False
    
    def run_excel_import(self):
        """运行Excel数据导入"""
        logger.info("开始导入Excel数据...")
        
        try:
            excel_import_script = os.path.join(self.script_dir, "import_excel_data.py")
            if not os.path.exists(excel_import_script):
                logger.error(f"Excel导入脚本不存在: {excel_import_script}")
                return False
            
            # 修改脚本中的数据库配置
            self.update_script_config(excel_import_script)
            
            # 执行脚本
            result = subprocess.run([sys.executable, excel_import_script], 
                                  capture_output=True, text=True, cwd=self.script_dir)
            
            if result.returncode == 0:
                logger.info("Excel数据导入成功")
                logger.info(result.stdout)
                return True
            else:
                logger.error(f"Excel数据导入失败: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"运行Excel导入脚本失败: {e}")
            return False
    
    def run_image_analysis_import(self):
        """运行图片分析数据导入"""
        logger.info("开始导入图片分析数据...")
        
        try:
            image_import_script = os.path.join(self.script_dir, "import_image_analysis.py")
            if not os.path.exists(image_import_script):
                logger.error(f"图片分析导入脚本不存在: {image_import_script}")
                return False
            
            # 修改脚本中的数据库配置
            self.update_script_config(image_import_script)
            
            # 执行脚本
            result = subprocess.run([sys.executable, image_import_script], 
                                  capture_output=True, text=True, cwd=self.script_dir)
            
            if result.returncode == 0:
                logger.info("图片分析数据导入成功")
                logger.info(result.stdout)
                return True
            else:
                logger.error(f"图片分析数据导入失败: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"运行图片分析导入脚本失败: {e}")
            return False
    
    def update_script_config(self, script_path):
        """更新脚本中的数据库配置"""
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 替换数据库配置
            config_str = f"""    db_config = {{
        'host': '{self.db_config['host']}',
        'user': '{self.db_config['user']}',
        'password': '{self.db_config['password']}',
        'database': '{self.db_config['database']}',
        'charset': 'utf8mb4',
        'autocommit': False
    }}"""
            
            # 使用正则表达式替换配置
            import re
            pattern = r'db_config = \{[^}]+\}'
            content = re.sub(pattern, config_str.strip(), content, flags=re.DOTALL)
            
            with open(script_path, 'w', encoding='utf-8') as f:
                f.write(content)
                
            logger.info(f"已更新脚本配置: {script_path}")
            
        except Exception as e:
            logger.warning(f"更新脚本配置失败: {e}")
    
    def verify_import(self):
        """验证导入结果"""
        logger.info("验证导入结果...")
        
        try:
            connection = mysql.connector.connect(**self.db_config)
            cursor = connection.cursor()
            
            # 检查产品表
            cursor.execute("SELECT COUNT(*) FROM products")
            product_count = cursor.fetchone()[0]
            logger.info(f"产品表记录数: {product_count}")
            
            # 检查有图片特征的产品数
            cursor.execute("SELECT COUNT(*) FROM products WHERE image_features IS NOT NULL")
            feature_count = cursor.fetchone()[0]
            logger.info(f"有图片特征的产品数: {feature_count}")
            
            # 检查在售产品数
            cursor.execute("SELECT COUNT(*) FROM products WHERE sales_status LIKE '%销售中%'")
            active_count = cursor.fetchone()[0]
            logger.info(f"在售产品数: {active_count}")
            
            cursor.close()
            connection.close()
            
            return True
            
        except Error as e:
            logger.error(f"验证导入结果失败: {e}")
            return False
    
    def run_all(self):
        """执行完整的导入流程"""
        logger.info("开始执行完整的数据导入流程...")
        
        steps = [
            ("创建数据库", self.create_database),
            ("导入Excel数据", self.run_excel_import),
            ("导入图片分析数据", self.run_image_analysis_import),
            ("验证导入结果", self.verify_import)
        ]
        
        for step_name, step_func in steps:
            logger.info(f"执行步骤: {step_name}")
            if not step_func():
                logger.error(f"步骤失败: {step_name}")
                return False
            logger.info(f"步骤完成: {step_name}")
        
        logger.info("所有导入步骤完成!")
        return True

def main():
    """主函数"""
    # 数据库配置 - 请根据实际情况修改
    db_config = {
        'host': 'localhost',
        'user': 'root',  # 请修改为您的数据库用户名
        'password': '02210818',  # 请修改为您的数据库密码
        'database': 'quotation_system',  # 数据库名
        'charset': 'utf8mb4'
    }
    
    print("=" * 60)
    print("智能产品相似度分析系统 - 数据导入工具")
    print("=" * 60)
    print()
    
    # 提示用户确认配置
    print("当前数据库配置:")
    print(f"  主机: {db_config['host']}")
    print(f"  用户: {db_config['user']}")
    print(f"  数据库: {db_config['database']}")
    print()
    
    confirm = input("请确认配置是否正确 (y/N): ").strip().lower()
    if confirm != 'y':
        print("请修改脚本中的数据库配置后重新运行")
        return
    
    # 创建导入执行器并运行
    runner = DataImportRunner(db_config)
    
    if runner.run_all():
        print("\n" + "=" * 60)
        print("数据导入完成! 系统已准备就绪。")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("数据导入失败! 请检查错误日志。")
        print("=" * 60)

if __name__ == "__main__":
    main()
