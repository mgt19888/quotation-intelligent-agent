#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
向量数据库初始化脚本
用于将MySQL中的产品数据同步到向量数据库
"""

import sys
import os
import logging
from text_vector_manager import TextVectorManager

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """主函数"""
    print("=" * 60)
    print("向量数据库初始化脚本")
    print("=" * 60)
    
    try:
        # 初始化文本向量管理器
        print("1. 初始化文本向量管理器...")
        manager = TextVectorManager()
        
        # 获取当前统计信息
        print("2. 获取当前向量数据库统计...")
        stats = manager.get_collection_stats()
        print(f"   当前产品数量: {stats.get('total_products', 0)}")
        print(f"   模型名称: {stats.get('model_name', 'Unknown')}")
        print(f"   数据库路径: {stats.get('db_path', 'Unknown')}")
        
        # 同步数据
        print("3. 开始同步产品数据...")
        print("   这可能需要几分钟时间，请耐心等待...")
        
        synced_count = manager.sync_from_mysql()
        
        if synced_count > 0:
            print(f"✅ 同步成功！共处理 {synced_count} 个产品")
            
            # 获取更新后的统计信息
            updated_stats = manager.get_collection_stats()
            print(f"   更新后产品数量: {updated_stats.get('total_products', 0)}")
            
            # 测试搜索功能
            print("4. 测试搜索功能...")
            test_queries = [
                "USB Type-C 数据线",
                "快充线",
                "编织线材",
                "苹果数据线"
            ]
            
            for query in test_queries:
                print(f"   测试查询: '{query}'")
                results = manager.search_products(query, n_results=3)
                if results:
                    for i, result in enumerate(results[:2], 1):
                        print(f"     {i}. {result['product_name']} (相似度: {result['similarity_score']:.3f})")
                else:
                    print("     未找到相关产品")
                print()
            
            print("=" * 60)
            print("✅ 向量数据库初始化完成！")
            print("现在可以使用向量搜索功能了。")
            print("=" * 60)
            
        else:
            print("❌ 同步失败，没有产品被处理")
            return 1
            
    except Exception as e:
        logger.error(f"初始化失败: {e}")
        print(f"❌ 初始化失败: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
