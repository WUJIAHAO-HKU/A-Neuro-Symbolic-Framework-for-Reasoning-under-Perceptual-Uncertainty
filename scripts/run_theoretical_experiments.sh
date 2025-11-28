#!/bin/bash

# 理论验证实验运行脚本

echo "=========================================="
echo "理论验证实验"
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

# 创建输出目录
OUTPUT_DIR="experiments/results/theoretical"
mkdir -p "$OUTPUT_DIR"
mkdir -p "theory"

# 运行理论验证实验
echo "开始运行理论验证实验..."
echo ""

python3 experiments/run_theoretical_experiments.py \
    --model_path "$MODEL_PATH" \
    --n_calibration_samples 500 \
    --n_propagation_episodes 20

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


