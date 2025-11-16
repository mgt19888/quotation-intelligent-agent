#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
启动AI智能搜索测试
"""

import subprocess
import time
import sys
import os

def start_api_server():
    """启动API服务器"""
    print("启动API服务器...")
    try:
        # 启动API服务器
        process = subprocess.Popen([
            sys.executable, "similarity_api.py"
        ], cwd=os.path.dirname(__file__))
        
        # 等待服务器启动
        print("等待服务器启动...")
        time.sleep(5)
        
        return process
    except Exception as e:
        print(f"启动API服务器失败: {e}")
        return None

def run_tests():
    """运行测试"""
    print("运行AI搜索测试...")
    try:
        subprocess.run([
            sys.executable, "test_ai_search.py"
        ], cwd=os.path.dirname(__file__))
    except Exception as e:
        print(f"运行测试失败: {e}")

def main():
    print("=" * 60)
    print("AI智能搜索系统测试")
    print("=" * 60)
    
    # 启动API服务器
    api_process = start_api_server()
    
    if api_process:
        try:
            # 运行测试
            run_tests()
        finally:
            # 停止API服务器
            print("停止API服务器...")
            api_process.terminate()
            api_process.wait()
    else:
        print("无法启动API服务器，请手动启动后运行测试")

if __name__ == "__main__":
    main()
