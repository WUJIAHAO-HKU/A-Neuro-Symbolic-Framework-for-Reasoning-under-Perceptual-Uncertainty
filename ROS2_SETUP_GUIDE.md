# ROS 2 环境设置指南

## 重要说明

你的系统安装的是 **ROS 2 Humble**，而不是 ROS 1。ROS 2 与 ROS 1 有重大差异：

### 关键差异

1. **不需要 roscore**：ROS 2 使用 DDS（数据分发服务），不需要中央节点
2. **不同的 Python API**：MoveIt 在 ROS 2 中使用不同的接口
3. **不同的启动方式**：使用 `ros2 launch` 而不是 `roslaunch`

## 当前问题

你遇到的错误是因为：
- `/usr/bin/roscore` 来自 ROS 1 的 `python3-roslaunch` 包
- 这个包与 ROS 2 不兼容，导致导入错误

## 解决方案

### 选项 1: 使用 ROS 2 的 MoveIt（推荐）

ROS 2 的 MoveIt 使用不同的 Python API。需要更新代码以使用 ROS 2 接口。

**优点**：
- 与你的 ROS 2 环境兼容
- 更现代的架构
- 更好的性能

**缺点**：
- 需要修改代码
- 文档和示例较少

### 选项 2: 安装 ROS 1 Noetic（如果必须使用现有代码）

如果你想继续使用现有的 `moveit_commander` 代码：

```bash
# 安装 ROS 1 Noetic
sudo sh -c 'echo "deb http://packages.ros.org/ros/ubuntu $(lsb_release -sc) main" > /etc/apt/sources.list.d/ros-latest.list'
sudo apt-key adv --keyserver 'hkp://keyserver.ubuntu.com:80' --recv-key C1CF6E31E6BADE8868B172B4F42ED6FBAB17C654
sudo apt update
sudo apt install ros-noetic-desktop-full
sudo apt install ros-noetic-moveit
```

然后在使用时：
```bash
source /opt/ros/noetic/setup.bash  # ROS 1
# 不要同时 source ROS 2
```

**缺点**：
- 需要维护两套 ROS 环境
- 可能产生冲突

### 选项 3: 使用 ROS 2 的 MoveIt Python API（需要代码更新）

ROS 2 MoveIt 的 Python 接口主要通过以下方式：

1. **使用 `moveit_py`**（如果可用）
2. **直接使用 ROS 2 的 C++ API 包装**
3. **使用 `moveit_msgs` 和 `moveit_commander` 的 ROS 2 版本**（如果存在）

## 快速修复：移除冲突的 ROS 1 包

如果你想继续使用 ROS 2，可以移除冲突的 ROS 1 Python 包：

```bash
# 注意：这可能会影响其他依赖这些包的工具
sudo apt remove python3-rosgraph python3-roslaunch python3-rosmaster python3-rosclean
```

## 对于真实机器人实验

### ROS 2 的正确启动方式

**不需要运行 roscore！**

1. **启动 MoveIt（ROS 2）**：
```bash
source /opt/ros/humble/setup.bash
ros2 launch moveit2_tutorials demo.launch.py
```

2. **启动相机（ROS 2）**：
```bash
ros2 launch realsense2_camera rs_launch.py
```

3. **运行实验脚本**：
```bash
source /opt/ros/humble/setup.bash
python3 scripts/run_real_world_eval.py --config configs/real_world_eval.yaml
```

## 检查你的环境

运行以下命令检查：

```bash
# 检查 ROS 版本
echo $ROS_DISTRO

# 检查 ROS 2 环境
source /opt/ros/humble/setup.bash
ros2 --help

# 检查 MoveIt（ROS 2）
ros2 pkg list | grep moveit
```

## 下一步

1. **决定使用 ROS 1 还是 ROS 2**
2. **如果使用 ROS 2**：需要更新 `real_world/robot_controller.py` 以使用 ROS 2 的 MoveIt API
3. **如果使用 ROS 1**：安装完整的 ROS 1 Noetic 环境

## 建议

考虑到：
- 你的系统已经安装了 ROS 2 Humble
- ROS 2 是未来的方向
- 但现有代码使用 ROS 1 的 API

**推荐方案**：
1. 暂时安装 ROS 1 Noetic 用于快速实验
2. 长期计划：将代码迁移到 ROS 2

或者，如果你有 ROS 1 的机器人配置，可以直接使用 ROS 1。

