#!/bin/bash
# 修复 ROS Humble 环境问题

set -e

echo "=========================================="
echo "修复 ROS Humble 环境"
echo "=========================================="
echo ""

# 检查是否以 root 权限运行
if [ "$EUID" -ne 0 ]; then 
    echo "⚠ 需要 sudo 权限来修复 ROS 包"
    echo "请运行: sudo bash scripts/fix_ros_environment.sh"
    exit 1
fi

echo "1. 检查并修复 rosgraph-msgs..."
apt update
apt install --reinstall -y ros-humble-rosgraph-msgs || {
    echo "⚠ 无法重新安装 ros-humble-rosgraph-msgs"
    echo "尝试安装完整 ROS 包..."
}

echo ""
echo "2. 检查 ROS 核心包..."
apt install --reinstall -y ros-humble-ros-core || {
    echo "⚠ 无法重新安装 ros-humble-ros-core"
}

echo ""
echo "3. 检查 Python 包路径..."
if [ -d "/opt/ros/humble/local/lib/python3.10/dist-packages" ]; then
    echo "⚠ 发现 local 路径，这可能导致冲突"
    echo "建议检查是否有冲突的 Python 包"
fi

echo ""
echo "=========================================="
echo "修复完成！"
echo "=========================================="
echo ""
echo "请尝试："
echo "1. source /opt/ros/humble/setup.bash"
echo "2. roscore"
echo ""

