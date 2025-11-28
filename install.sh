#!/bin/bash
# 安装脚本 - 解决依赖安装问题

echo "开始安装项目依赖..."

# 设置pip超时时间（秒）
export PIP_DEFAULT_TIMEOUT=300
export PIP_TIMEOUT=300

# 清除pip缓存
echo "清除pip缓存..."
pip cache purge 2>/dev/null || true

# 检查是否使用国内镜像
USE_MIRROR=${USE_MIRROR:-""}
if [ -z "$USE_MIRROR" ]; then
    echo ""
    echo "是否使用国内镜像源？(可以加速下载，推荐在中国大陆使用)"
    echo "输入 'y' 使用清华镜像，直接回车跳过"
    read -t 5 -p "> " USE_MIRROR || USE_MIRROR=""
fi

if [ "$USE_MIRROR" = "y" ] || [ "$USE_MIRROR" = "Y" ]; then
    echo "使用清华镜像源..."
    PIP_INDEX_URL="https://pypi.tuna.tsinghua.edu.cn/simple"
    PIP_EXTRA_INDEX_URL=""
else
    PIP_INDEX_URL=""
    PIP_EXTRA_INDEX_URL=""
fi

# 首先安装PyTorch（推荐方式）
echo ""
echo "安装PyTorch和torchvision..."
# 检查是否有CUDA
if command -v nvidia-smi &> /dev/null; then
    echo "检测到NVIDIA GPU，安装CUDA版本的PyTorch..."
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
else
    echo "未检测到GPU，安装CPU版本的PyTorch..."
    pip install torch torchvision
fi

# 安装其他依赖（排除torch和torchvision）
echo ""
echo "安装其他依赖..."

# 构建pip安装命令
PIP_CMD="pip install --no-cache-dir --timeout 300"
if [ -n "$PIP_INDEX_URL" ]; then
    PIP_CMD="$PIP_CMD -i $PIP_INDEX_URL"
fi

# 先安装基础依赖（较小，不容易超时）
echo "安装基础依赖..."
$PIP_CMD numpy>=1.24.0 pillow>=9.5.0 tqdm>=4.65.0 pyyaml>=6.0

# 尝试安装pybullet（可能较大，需要更长时间）
echo ""
echo "安装PyBullet（可能需要较长时间，请耐心等待）..."
RETRY_COUNT=0
MAX_RETRIES=3
while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if $PIP_CMD pybullet>=3.25; then
        echo "PyBullet安装成功！"
        break
    else
        RETRY_COUNT=$((RETRY_COUNT + 1))
        if [ $RETRY_COUNT -lt $MAX_RETRIES ]; then
            echo "安装失败，重试 $RETRY_COUNT/$MAX_RETRIES..."
            sleep 5
        else
            echo "警告：PyBullet安装失败，请稍后手动安装："
            echo "  pip install pybullet pybullet-data"
        fi
    fi
done

# 注意：pybullet会自动下载所需的数据文件，无需单独安装pybullet-data
echo "PyBullet数据文件将在首次使用时自动下载"

# 安装其他依赖
echo ""
echo "安装其他依赖包..."
$PIP_CMD \
    pddlpy>=0.1.0 \
    opencv-python>=4.8.0 \
    scipy>=1.10.0 \
    matplotlib>=3.7.0 \
    seaborn>=0.12.0 \
    tensorboard>=2.13.0

echo ""
echo "安装完成！"
echo ""
echo "验证安装："
python3 -c "import torch; print(f'PyTorch版本: {torch.__version__}')" 2>/dev/null || python -c "import torch; print(f'PyTorch版本: {torch.__version__}')"
python3 -c "import torch; print(f'CUDA可用: {torch.cuda.is_available()}')" 2>/dev/null || python -c "import torch; print(f'CUDA可用: {torch.cuda.is_available()}')" 2>/dev/null || echo "CUDA不可用（使用CPU版本）"

