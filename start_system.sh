#!/bin/bash

# 产品相似度分析系统一键启动脚本

echo "🚀 启动产品相似度分析系统"
echo "================================"

# 检查当前目录
if [ ! -d "poc" ] || [ ! -d "mock-system/fronted" ]; then
    echo "❌ 错误：请在项目根目录运行此脚本"
    echo "   当前目录应包含 poc/ 和 mock-system/fronted/ 目录"
    exit 1
fi

# 检查Python环境
echo "🐍 检查Python环境..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安装"
    exit 1
fi

# 检查Node.js环境
echo "📦 检查Node.js环境..."
if ! command -v npm &> /dev/null; then
    echo "❌ npm 未安装"
    exit 1
fi

# 创建日志目录
mkdir -p logs

# 启动后端服务
echo "🔧 启动后端API服务..."
cd poc
python3 start_api.py > ../logs/backend.log 2>&1 &
BACKEND_PID=$!
cd ..

echo "   后端服务PID: $BACKEND_PID"
echo "   日志文件: logs/backend.log"


# 等待后端服务启动
echo "⏳ 等待后端服务启动..."
sleep 5

# 检查后端服务是否启动成功
if curl -s http://localhost:8080 > /dev/null; then
    echo "✅ 后端服务启动成功 (http://localhost:8080)"
else
    echo "❌ 后端服务启动失败"
    echo "📋 查看后端日志:"
    tail -20 logs/backend.log
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

# 启动前端服务
echo "🎨 启动前端服务..."
cd mock-system/fronted

# 检查是否已安装依赖
if [ ! -d "node_modules" ]; then
    echo "📦 安装前端依赖..."
    npm install
fi

# 启动前端开发服务器
npm run dev > ../../logs/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ../..

echo "   前端服务PID: $FRONTEND_PID"
echo "   日志文件: logs/frontend.log"

# 等待前端服务启动
echo "⏳ 等待前端服务启动..."
sleep 10

# 检查前端服务是否启动成功
if curl -s http://localhost:3000 > /dev/null; then
    echo "✅ 前端服务启动成功 (http://localhost:3000)"
else
    echo "❌ 前端服务启动失败"
    echo "📋 查看前端日志:"
    tail -20 logs/frontend.log
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit 1
fi

# 保存进程ID到文件
echo $BACKEND_PID > logs/backend.pid
echo $FRONTEND_PID > logs/frontend.pid

echo ""
echo "🎉 系统启动完成！"
echo "================================"
echo "📡 后端API服务: http://localhost:8080"
echo "🌐 前端界面: http://localhost:3000"
echo "🔍 相似度分析页面: http://localhost:3000/similarity"
echo ""
echo "📋 管理命令:"
echo "   查看后端日志: tail -f logs/backend.log"
echo "   查看前端日志: tail -f logs/frontend.log"
echo "   停止服务: ./stop_system.sh"
echo ""
echo "💡 使用说明:"
echo "   1. 访问 http://localhost:3000/similarity"
echo "   2. 检查左侧边栏的系统状态"
echo "   3. 上传待分析的产品图片"
echo "   4. 查看AI分析结果和相似产品匹配"
echo ""
echo "按 Ctrl+C 或运行 ./stop_system.sh 停止服务"

# 等待用户中断
wait 