#!/bin/bash

# 综合对比实验运行脚本

echo "=========================================="
echo "综合对比实验"
echo "=========================================="
echo ""

# 设置环境变量
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# 检查模型文件
MODEL_PATH="checkpoints/best_model.pth"
if [ ! -f "$MODEL_PATH" ]; then
    echo "警告: 模型文件不存在: $MODEL_PATH"
    echo "将使用随机初始化的模型"
fi

# 是否使用模拟数据
MOCK_DATA_PATH=${MOCK_DATA_PATH:-}
if [ -n "$MOCK_DATA_PATH" ]; then
    echo "使用模拟结果文件: $MOCK_DATA_PATH"
    MOCK_ARG="--mock_data_path $MOCK_DATA_PATH"
else
    MOCK_ARG=""
fi

# 创建输出目录
OUTPUT_DIR="experiments/results/comprehensive"
mkdir -p "$OUTPUT_DIR"

# 运行对比实验
echo "开始运行综合对比实验..."
echo ""

python3 experiments/comprehensive_comparison.py \
    --model_path "$MODEL_PATH" \
    --num_trials 50 \
    --output_dir "$OUTPUT_DIR" \
    $MOCK_ARG

# 检查执行结果
if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "实验完成!"
    echo "=========================================="
    echo ""
    echo "结果保存在: $OUTPUT_DIR"
    echo ""
    echo "生成的文件:"
    ls -lh "$OUTPUT_DIR"
else
    echo ""
    echo "=========================================="
    echo "实验失败!"
    echo "=========================================="
    exit 1
fi

