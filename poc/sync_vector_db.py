#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
向量数据库同步脚本
用于将MySQL中的图像特征同步到向量数据库
"""

import os
import sys
import argparse
import logging
from vector_db_manager import VectorDBManager

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 数据库配置
DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '02210818',
    'database': 'quotation_system',
    'charset': 'utf8mb4'
}

def sync_all_products():
    """同步所有产品"""
    print("🚀 开始同步所有产品特征到向量数据库")
    print("=" * 60)
    
    try:
        # 初始化向量数据库管理器
        vector_manager = VectorDBManager(DB_CONFIG)
        
        # 获取同步前状态
        print("📊 同步前状态:")
        status = vector_manager.get_sync_status()
        print(f"   MySQL产品数: {status.get('mysql_products', 0)}")
        print(f"   向量记录数: {status.get('vector_records', 0)}")
        print(f"   同步率: {status.get('sync_ratio', 0):.2%}")
        
        # 执行同步
        print("\n🔄 开始同步...")
        stats = vector_manager.sync_all_products()
        
        if stats.get('failed') == -1:
            print("❌ 同步过程中发生严重错误")
            return False
        
        # 显示同步结果
        print(f"\n✅ 同步完成!")
        print(f"   成功: {stats['success']} 个")
        print(f"   失败: {stats['failed']} 个")
        print(f"   跳过: {stats['skipped']} 个")
        
        # 获取同步后状态
        print("\n📊 同步后状态:")
        status = vector_manager.get_sync_status()
        print(f"   MySQL产品数: {status.get('mysql_products', 0)}")
        print(f"   向量记录数: {status.get('vector_records', 0)}")
        print(f"   同步率: {status.get('sync_ratio', 0):.2%}")
        
        if status.get('is_synced'):
            print("🎉 数据已完全同步!")
        else:
            print("⚠️  数据未完全同步，可能需要重新运行")
        
        vector_manager.close()
        return True
        
    except Exception as e:
        logger.error(f"同步失败: {e}")
        print(f"❌ 同步失败: {e}")
        return False

def check_sync_status():
    """检查同步状态"""
    print("📊 检查向量数据库同步状态")
    print("=" * 60)
    
    try:
        vector_manager = VectorDBManager(DB_CONFIG)
        status = vector_manager.get_sync_status()
        
        if 'error' in status:
            print(f"❌ 获取状态失败: {status['error']}")
            return False
        
        print(f"MySQL产品数量: {status['mysql_products']}")
        print(f"向量记录数量: {status['vector_records']}")
        print(f"同步率: {status['sync_ratio']:.2%}")
        
        if status['is_synced']:
            print("✅ 数据已完全同步")
        else:
            missing = status['mysql_products'] - status['vector_records']
            print(f"⚠️  缺少 {missing} 条记录，建议运行同步")
        
        vector_manager.close()
        return True
        
    except Exception as e:
        logger.error(f"检查状态失败: {e}")
        print(f"❌ 检查状态失败: {e}")
        return False

def test_vector_search():
    """测试向量搜索功能"""
    print("🔍 测试向量搜索功能")
    print("=" * 60)
    
    try:
        vector_manager = VectorDBManager(DB_CONFIG)
        
        # 创建测试查询特征
        test_features = {
            "basic_info": {
                "product_category": "充电线"
            },
            "appearance": {
                "main_color": "黑色"
            },
            "interfaces": {
                "input_interface": "Type-C"
            },
            "cable_properties": {
                "outer_material": "编织材质"
            },
            "functions": {
                "supports_fast_charging": True,
                "supports_audio": False
            }
        }
        
        print("🔍 搜索特征:")
        print(f"   产品类别: {test_features['basic_info']['product_category']}")
        print(f"   颜色: {test_features['appearance']['main_color']}")
        print(f"   接口: {test_features['interfaces']['input_interface']}")
        print(f"   材质: {test_features['cable_properties']['outer_material']}")
        print(f"   支持快充: {'是' if test_features['functions']['supports_fast_charging'] else '否'}")
        
        # 执行搜索
        results = vector_manager.search_similar_products(test_features, limit=5)
        
        if results:
            print(f"\n✅ 找到 {len(results)} 个相似产品:")
            for i, product in enumerate(results, 1):
                print(f"   {i}. {product['product_name']}")
                print(f"      相似度: {product['similarity_score']:.3f}")
                print(f"      产品ID: {product['product_id']}")
        else:
            print("❌ 未找到相似产品")
        
        vector_manager.close()
        return True
        
    except Exception as e:
        logger.error(f"测试搜索失败: {e}")
        print(f"❌ 测试搜索失败: {e}")
        return False

def reset_vector_db():
    """重置向量数据库"""
    print("🗑️  重置向量数据库")
    print("=" * 60)
    
    confirm = input("⚠️  这将删除所有向量数据，确认继续? (y/N): ").strip().lower()
    if confirm != 'y':
        print("操作已取消")
        return False
    
    try:
        vector_manager = VectorDBManager(DB_CONFIG)
        
        # 删除集合
        vector_manager.chroma_client.delete_collection("product_features")
        print("✅ 向量数据库已重置")
        
        # 重新创建集合
        vector_manager._init_vector_db()
        print("✅ 向量数据库已重新初始化")
        
        vector_manager.close()
        return True
        
    except Exception as e:
        logger.error(f"重置失败: {e}")
        print(f"❌ 重置失败: {e}")
        return False

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='向量数据库同步工具')
    parser.add_argument('action', choices=['sync', 'status', 'test', 'reset'], 
                       help='执行的操作: sync(同步), status(状态), test(测试), reset(重置)')
    
    args = parser.parse_args()
    
    print("🔧 向量数据库同步工具")
    print("=" * 60)
    
    success = False
    
    if args.action == 'sync':
        success = sync_all_products()
    elif args.action == 'status':
        success = check_sync_status()
    elif args.action == 'test':
        success = test_vector_search()
    elif args.action == 'reset':
        success = reset_vector_db()
    
    if success:
        print("\n🎉 操作完成!")
    else:
        print("\n❌ 操作失败!")
        sys.exit(1)

if __name__ == "__main__":
    main()
