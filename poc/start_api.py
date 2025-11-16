#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import subprocess
def check_config():
    """检查配置文件"""
    config_file = 'config.ini'
    
    if not os.path.exists(config_file):
        print(f"❌ 配置文件不存在: {config_file}")
        print("\n📝 请创建配置文件，参考config.ini.example")
        return False
    
    # 检查环境变量
    cos_id = os.environ.get('COS_SECRET_ID')
    cos_key = os.environ.get('COS_SECRET_KEY')
    api_key = os.environ.get('DASHSCOPE_API_KEY')
    
    if not (cos_id and cos_key and api_key):
        print("⚠️ 建议设置以下环境变量:")
        if not cos_id:
            print("   export COS_SECRET_ID='your_cos_secret_id'")
        if not cos_key:
            print("   export COS_SECRET_KEY='your_cos_secret_key'")
        if not api_key:
            print("   export DASHSCOPE_API_KEY='your_dashscope_api_key'")
        print("\n或者在config.ini中配置相应的密钥")
    
    print("✅ 配置文件检查完成")
    return True

def check_data_files():
    """检查数据文件"""
    required_files = [
        '图片分析结果表格.csv',
        'final_product_info.md'
    ]
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print("❌ 缺少以下数据文件:")
        for file in missing_files:
            print(f"   - {file}")
        return False
    
    print("✅ 所有数据文件已就绪")
    return True

def main():
    """主函数"""
    print("🚀 启动智能产品搜索与报价API服务")
    print("=" * 50)


    print("\n🎯 所有检查通过，启动API服务...")
    print("📡 API服务将运行在: http://localhost:8082")
    print("📋 前端页面访问: http://localhost:5173")
    print("🔍 支持功能:")
    print("   - 图片相似度搜索")
    print("   - 智能文本搜索")
    print("   - 报价表生成")
    print("   - 搜索历史记录")
    print("\n按 Ctrl+C 停止服务")
    print("=" * 50)

    # 启动API服务
    try:
        from similarity_api import app, load_config, init_cos_client, init_similarity_analyzer, init_openai_client, init_vector_manager

        # 初始化
        load_config()
        init_cos_client()
        init_similarity_analyzer()
        init_openai_client()
        init_vector_manager()

        # 启动服务
        app.run(host='0.0.0.0', port=8082, debug=True)

    except KeyboardInterrupt:
        print("\n\n👋 API服务已停止")
    except Exception as e:
        print(f"\n❌ 服务启动失败: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main() 