#!/bin/bash
# 真实机器人实验环境快速设置脚本

set -e

echo "=========================================="
echo "真实机器人实验环境设置"
echo "=========================================="
echo ""

# 检查 ROS 环境
if [ -z "$ROS_DISTRO" ]; then
    echo "⚠ ROS 环境未加载"
    echo "请先运行: source /opt/ros/<distro>/setup.bash"
    echo "然后重新运行此脚本"
    exit 1
else
    echo "✓ ROS_DISTRO: $ROS_DISTRO"
fi

# 安装 Python 依赖
echo ""
echo "安装 Python 依赖..."
pip install --user moveit-commander pyrealsense2 || {
    echo "⚠ 某些依赖安装失败，请手动安装:"
    echo "  pip install moveit-commander pyrealsense2"
}

# 检查模型文件
echo ""
echo "检查模型文件..."
if [ ! -f "checkpoints/best_model.pth" ]; then
    echo "⚠ checkpoints/best_model.pth 不存在"
    
    # 查找可用的模型文件
    if [ -f "checkpoints/checkpoint_epoch_100.pth" ]; then
        echo "找到 checkpoint_epoch_100.pth，创建符号链接..."
        ln -sf checkpoint_epoch_100.pth checkpoints/best_model.pth
        echo "✓ 已创建符号链接"
    elif [ -f "checkpoints/diversity_20251116_073120/best_model.pth" ]; then
        echo "找到 diversity_20251116_073120/best_model.pth，创建符号链接..."
        ln -sf diversity_20251116_073120/best_model.pth checkpoints/best_model.pth
        echo "✓ 已创建符号链接"
    else
        echo "✗ 未找到可用的模型文件"
        echo "请先训练模型或手动指定 checkpoint 路径"
    fi
else
    echo "✓ 模型文件存在"
fi

# 创建标定目录
echo ""
echo "检查标定文件..."
mkdir -p calibrations
if [ ! -f "calibrations/realsense_panda.json" ]; then
    echo "⚠ 标定文件不存在"
    echo "请根据模板 calibrations/realsense_panda_template.json 创建标定文件"
    echo "或运行相机标定程序"
else
    echo "✓ 标定文件存在"
fi

# 创建日志目录
mkdir -p real_world/logs
echo "✓ 日志目录已创建"

echo ""
echo "=========================================="
echo "设置完成！"
echo "=========================================="
echo ""
echo "下一步："
echo "1. 完成相机标定（如果尚未完成）"
echo "2. 启动 ROS 和 MoveIt:"
echo "   - 终端1: roscore"
echo "   - 终端2: roslaunch panda_moveit_config demo.launch"
echo "   - 终端3: roslaunch realsense2_camera rs_camera.launch"
echo "3. 运行环境检查: python3 scripts/check_real_world_setup.py"
echo "4. 运行实验: python3 scripts/run_real_world_eval.py --config configs/real_world_eval.yaml"
echo ""

