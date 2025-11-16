#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查BA13是否在向量数据库中
"""

import logging
import sys
import os

# 添加当前目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def check_ba13_in_vector_db():
    """检查BA13是否在向量数据库中"""
    logger.info("=== 检查BA13是否在向量数据库中 ===")
    
    try:
        from vector_db_manager import VectorDBManager
        
        # 数据库配置
        DB_CONFIG = {
            'host': 'localhost',
            'user': 'root',
            'password': '02210818',
            'database': 'quotation_system',
            'charset': 'utf8mb4'
        }
        
        # 初始化向量数据库管理器
        vector_manager = VectorDBManager(DB_CONFIG)
        
        # 获取向量数据库统计信息
        logger.info("向量数据库统计信息:")
        try:
            # 获取集合信息
            collection = vector_manager.collection
            if collection:
                count = collection.count()
                logger.info(f"  向量记录总数: {count}")
                
                # 查询BA13相关的记录
                logger.info("\n查询BA13相关记录:")
                
                # 方法1: 通过metadata查询
                try:
                    results = collection.get(
                        where={"product_id": "58"}  # BA13的产品ID是58
                    )
                    
                    if results and results['ids']:
                        logger.info(f"✅ 找到BA13记录: {len(results['ids'])} 条")
                        for i, record_id in enumerate(results['ids']):
                            metadata = results['metadatas'][i] if results['metadatas'] else {}
                            logger.info(f"  记录{i+1}: ID={record_id}")
                            logger.info(f"    产品ID: {metadata.get('product_id', 'N/A')}")
                            logger.info(f"    产品名: {metadata.get('product_name', 'N/A')}")
                            logger.info(f"    图片URL: {metadata.get('image_url', 'N/A')}")
                    else:
                        logger.info("❌ 未找到BA13记录")
                        
                        # 尝试查询所有BA开头的产品
                        logger.info("\n查询所有BA开头的产品:")
                        try:
                            all_results = collection.get()
                            if all_results and all_results['metadatas']:
                                ba_products = []
                                for metadata in all_results['metadatas']:
                                    if metadata and metadata.get('product_name', '').startswith('BA'):
                                        ba_products.append(metadata)
                                
                                logger.info(f"找到 {len(ba_products)} 个BA开头的产品:")
                                for product in sorted(ba_products, key=lambda x: x.get('product_name', '')):
                                    logger.info(f"  {product.get('product_name', 'N/A')} (ID: {product.get('product_id', 'N/A')})")
                                    
                                # 检查是否有BA13
                                ba13_found = any(p.get('product_name') == 'BA13' for p in ba_products)
                                if ba13_found:
                                    logger.info("✅ BA13在向量数据库中")
                                else:
                                    logger.info("❌ BA13不在向量数据库中")
                            else:
                                logger.info("无法获取向量数据库内容")
                        except Exception as e:
                            logger.error(f"查询所有产品失败: {e}")
                            
                except Exception as e:
                    logger.error(f"查询BA13记录失败: {e}")
            else:
                logger.error("无法访问向量数据库集合")
                
        except Exception as e:
            logger.error(f"获取向量数据库统计失败: {e}")
        
        vector_manager.close()
        
    except ImportError as e:
        logger.error(f"无法导入向量数据库管理器: {e}")
    except Exception as e:
        logger.error(f"检查向量数据库失败: {e}")

def test_vector_search_for_ba13():
    """测试向量搜索是否能找到BA13"""
    logger.info("\n=== 测试向量搜索是否能找到BA13 ===")
    
    try:
        from vector_db_manager import VectorDBManager
        
        # 数据库配置
        DB_CONFIG = {
            'host': 'localhost',
            'user': 'root',
            'password': '02210818',
            'database': 'quotation_system',
            'charset': 'utf8mb4'
        }
        
        # 初始化向量数据库管理器
        vector_manager = VectorDBManager(DB_CONFIG)
        
        # 使用BA13的图片URL进行搜索
        ba13_image_url = "https://qimai-1302904596.cos.ap-guangzhou.myqcloud.com/%E5%AF%B9%E6%A0%87%E5%9B%BE%E7%89%87%2FBA13.png"
        
        logger.info(f"使用BA13官方图片进行向量搜索:")
        logger.info(f"图片URL: {ba13_image_url}")
        
        # 进行向量搜索
        results = vector_manager.search_similar_products_by_image(ba13_image_url, limit=20)
        
        if results:
            logger.info(f"向量搜索返回 {len(results)} 个结果:")
            
            ba13_found = False
            for i, result in enumerate(results, 1):
                product_id = result.get('product_id', 'N/A')
                product_name = result.get('metadata', {}).get('product_name', 'N/A')
                similarity = result.get('similarity_score', 0)
                
                logger.info(f"  第{i}名: {product_name} (ID: {product_id}, 相似度: {similarity:.3f})")
                
                if product_name == 'BA13' or product_id == '58':
                    ba13_found = True
                    logger.info(f"    ✅ 找到BA13！排名第{i}位")
            
            if not ba13_found:
                logger.info("❌ 向量搜索结果中没有BA13")
        else:
            logger.info("❌ 向量搜索没有返回任何结果")
        
        vector_manager.close()
        
    except Exception as e:
        logger.error(f"向量搜索测试失败: {e}")

def suggest_solutions():
    """建议解决方案"""
    logger.info("\n" + "="*80)
    logger.info("问题诊断和解决方案:")
    logger.info("="*80)
    
    logger.info("可能的问题:")
    logger.info("1. BA13不在向量数据库中")
    logger.info("2. BA13的图片向量质量较低")
    logger.info("3. 向量搜索阈值过高 (当前0.25)")
    logger.info("4. BA13的图片URL无法访问")
    
    logger.info("\n解决方案:")
    logger.info("1. 重新同步向量数据库:")
    logger.info("   python sync_vector_db.py")
    
    logger.info("2. 临时降低向量搜索阈值:")
    logger.info("   修改 vector_db_manager.py 中的 vector_threshold 从 0.25 降到 0.15")
    
    logger.info("3. 检查BA13图片是否可访问:")
    logger.info("   https://qimai-1302904596.cos.ap-guangzhou.myqcloud.com/%E5%AF%B9%E6%A0%87%E5%9B%BE%E7%89%87%2FBA13.png")
    
    logger.info("4. 手动添加BA13到向量数据库")

def main():
    """主函数"""
    logger.info("开始检查BA13在向量数据库中的情况...")
    
    # 1. 检查BA13是否在向量数据库中
    check_ba13_in_vector_db()
    
    # 2. 测试向量搜索
    test_vector_search_for_ba13()
    
    # 3. 建议解决方案
    suggest_solutions()

if __name__ == "__main__":
    main()
