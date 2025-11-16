#!/bin/bash

# 产品相似度分析系统停止脚本

echo "🛑 停止产品相似度分析系统"
echo "================================"

# 检查PID文件是否存在
if [ ! -f "logs/backend.pid" ] && [ ! -f "logs/frontend.pid" ]; then
    echo "⚠️ 未找到运行中的服务"
    exit 0
fi

# 停止后端服务
if [ -f "logs/backend.pid" ]; then
    BACKEND_PID=$(cat logs/backend.pid)
    echo "🔧 停止后端服务 (PID: $BACKEND_PID)..."
    
    if kill $BACKEND_PID 2>/dev/null; then
        echo "✅ 后端服务已停止"
    else
        echo "⚠️ 后端服务可能已经停止"
    fi
    
    rm -f logs/backend.pid
fi

# 停止前端服务
if [ -f "logs/frontend.pid" ]; then
    FRONTEND_PID=$(cat logs/frontend.pid)
    echo "🎨 停止前端服务 (PID: $FRONTEND_PID)..."
    
    if kill $FRONTEND_PID 2>/dev/null; then
        echo "✅ 前端服务已停止"
    else
        echo "⚠️ 前端服务可能已经停止"
    fi
    
    rm -f logs/frontend.pid
fi

# 清理可能残留的进程
echo "🧹 清理残留进程..."

# 查找并停止可能的Python API进程
PYTHON_PIDS=$(pgrep -f "start_api.py")
if [ ! -z "$PYTHON_PIDS" ]; then
    echo "   停止Python API进程: $PYTHON_PIDS"
    kill $PYTHON_PIDS 2>/dev/null
fi

# 查找并停止可能的Node.js进程
NODE_PIDS=$(pgrep -f "vite.*dev")
if [ ! -z "$NODE_PIDS" ]; then
    echo "   停止Node.js开发服务器: $NODE_PIDS"
    kill $NODE_PIDS 2>/dev/null
fi

# 等待进程结束
sleep 2

# 强制停止如果还有残留
PYTHON_PIDS=$(pgrep -f "start_api.py")
if [ ! -z "$PYTHON_PIDS" ]; then
    echo "   强制停止Python进程: $PYTHON_PIDS"
    kill -9 $PYTHON_PIDS 2>/dev/null
fi

NODE_PIDS=$(pgrep -f "vite.*dev")
if [ ! -z "$NODE_PIDS" ]; then
    echo "   强制停止Node.js进程: $NODE_PIDS"
    kill -9 $NODE_PIDS 2>/dev/null
fi

echo ""
echo "✅ 所有服务已停止"
echo "📋 日志文件保留在 logs/ 目录中"
echo "🚀 重新启动请运行: ./start_system.sh" 