#!/bin/bash

# 小说写作系统启动脚本
# 日志实时输出到终端，Ctrl+C 停止所有服务

set -e

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_ROOT"

# 读取配置
BACKEND_PORT=$(grep -A5 'server:' config.yaml | grep 'port:' | head -1 | awk '{print $2}')
FRONTEND_PORT=$(grep -A3 'client:' config.yaml | grep 'port:' | head -1 | awk '{print $2}')
BACKEND_PORT=${BACKEND_PORT:-8080}
FRONTEND_PORT=${FRONTEND_PORT:-5174}

echo -e "${BLUE}╔══════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║          小说写作系统 - 开发模式              ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════╝${NC}"
echo ""
echo -e "📁 项目目录: ${CYAN}$PROJECT_ROOT${NC}"
echo -e "🔧 后端端口: ${CYAN}$BACKEND_PORT${NC}"
echo -e "🔧 前端端口: ${CYAN}$FRONTEND_PORT${NC}"
echo ""

# 检查端口
check_port() {
    local port=$1
    local name=$2
    if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1; then
        echo -e "${RED}❌ 端口 $port 已被占用 ($name)${NC}"
        echo -e "   请修改 config.yaml 中的端口配置"
        exit 1
    fi
}

echo -e "${YELLOW}🔍 检查端口...${NC}"
check_port $BACKEND_PORT "后端"
check_port $FRONTEND_PORT "前端"
echo -e "${GREEN}✅ 端口可用${NC}"
echo ""

# 创建数据目录
mkdir -p data/projects data/templates data/logs

# 清理函数
cleanup() {
    echo ""
    echo -e "${YELLOW}🛑 正在停止服务...${NC}"
    
    # 停止所有子进程
    jobs -p | xargs -r kill 2>/dev/null || true
    
    echo -e "${GREEN}✅ 服务已停止${NC}"
    exit 0
}

# 捕获中断信号
trap cleanup INT TERM

# 启动后端
echo -e "${YELLOW}📦 启动后端...${NC}"
cd "$PROJECT_ROOT/backend"

if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv --without-pip venv
fi

source venv/bin/activate

# 设置环境变量（解决Python 3.14的pyexpat问题）
export DYLD_LIBRARY_PATH=/opt/homebrew/lib:$DYLD_LIBRARY_PATH

# 后端日志加前缀输出
(
    python main.py 2>&1 | while IFS= read -r line; do
        echo -e "${GREEN}[后端]${NC} $line"
    done
) &
BACKEND_PID=$!

cd "$PROJECT_ROOT"

# 等待后端启动
sleep 2

# 检查后端是否启动成功
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo -e "${RED}❌ 后端启动失败${NC}"
    exit 1
fi

# 启动前端
echo -e "${YELLOW}📦 启动前端...${NC}"
cd "$PROJECT_ROOT/frontend"

if [ ! -d "node_modules" ]; then
    echo "📦 安装依赖..."
    npm install --silent
fi

# 前端日志加前缀输出
(
    npm run dev 2>&1 | while IFS= read -r line; do
        echo -e "${CYAN}[前端]${NC} $line"
    done
) &
FRONTEND_PID=$!

cd "$PROJECT_ROOT"

# 等待前端启动
sleep 3

# 检查前端是否启动成功
if ! kill -0 $FRONTEND_PID 2>/dev/null; then
    echo -e "${RED}❌ 前端启动失败${NC}"
    kill $BACKEND_PID 2>/dev/null
    exit 1
fi

echo ""
echo -e "${BLUE}╔══════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║            🌟 启动成功！                      ║${NC}"
echo -e "${BLUE}╠══════════════════════════════════════════════╣${NC}"
echo -e "${BLUE}║  前端: ${GREEN}http://127.0.0.1:$FRONTEND_PORT${BLUE}              ║${NC}"
echo -e "${BLUE}║  后端: ${GREEN}http://127.0.0.1:$BACKEND_PORT${BLUE}              ║${NC}"
echo -e "${BLUE}║  API:  ${GREEN}http://127.0.0.1:$BACKEND_PORT/docs${BLUE}         ║${NC}"
echo -e "${BLUE}╠══════════════════════════════════════════════╣${NC}"
echo -e "${BLUE}║  ${YELLOW}Ctrl+C 停止服务${BLUE}                              ║${NC}"
echo -e "${BLUE}╚══════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${CYAN}────────────── 日志输出 ──────────────${NC}"
echo ""

# 等待子进程
wait
