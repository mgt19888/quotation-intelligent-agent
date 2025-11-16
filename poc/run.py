#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
启动脚本，用于运行产品目录图片提取工具
"""

import os
import sys
import subprocess

def main():
    """主函数"""
    # 获取当前脚本所在目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    
    # 检查是否已安装依赖
    try:
        import pandas
        import openpyxl
        from PIL import Image
    except ImportError:
        print("正在安装依赖项...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", 
                              os.path.join(current_dir, "requirements.txt")])
        print("依赖项安装完成！")
    
    # 运行主脚本
    print("正在启动产品目录图片提取工具...")
    extract_script = os.path.join(current_dir, "extract_product_info.py")
    subprocess.check_call([sys.executable, extract_script])
    
    # 打印完成信息
    print("\n处理完成！")
    print(f"图片已保存到: {os.path.join(current_dir, 'product_images')}")
    print(f"产品信息表已保存到: {os.path.join(current_dir, 'product_info.md')}")
    
    input("按Enter键退出...")

if __name__ == "__main__":
    main() 