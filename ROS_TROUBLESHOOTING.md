# ROS 环境故障排除指南

## 问题：ImportError: cannot import name 'Log' from 'rosgraph_msgs.msg'

这是 ROS Humble 的常见问题，通常由以下原因引起：

### 原因分析

1. **ROS 包安装不完整**：`rosgraph-msgs` 包可能损坏或未正确安装
2. **Python 环境冲突**：系统 Python 包与 ROS Python 包冲突
3. **路径问题**：ROS 的 `local` 路径与标准路径冲突

### 解决方案

#### 方案 1: 重新安装 rosgraph-msgs（推荐）

```bash
sudo apt update
sudo apt install --reinstall ros-humble-rosgraph-msgs
```

#### 方案 2: 重新安装 ROS 核心包

```bash
sudo apt install --reinstall ros-humble-ros-core
```

#### 方案 3: 检查并清理冲突的 Python 包

```bash
# 检查是否有冲突的包
pip list | grep rosgraph

# 如果有，卸载它们（ROS 包应该通过 apt 安装，不是 pip）
pip uninstall rosgraph-msgs  # 如果存在
```

#### 方案 4: 使用 ROS 2 的 Python 环境

确保使用 ROS 2 提供的 Python 环境：

```bash
# 检查 ROS 环境
echo $ROS_DISTRO
echo $PYTHONPATH

# 重新加载 ROS 环境
source /opt/ros/humble/setup.bash

# 检查 Python 路径
python3 -c "import sys; print('\n'.join(sys.path))"
```

#### 方案 5: 完全重新安装 ROS Humble（最后手段）

如果以上方法都不行：

```bash
# 卸载 ROS Humble
sudo apt remove --purge ros-humble-*

# 清理
sudo apt autoremove
sudo apt autoclean

# 重新安装
sudo apt update
sudo apt install ros-humble-desktop-full
```

### 验证修复

修复后，验证 ROS 环境：

```bash
# 1. 加载 ROS 环境
source /opt/ros/humble/setup.bash

# 2. 测试导入
python3 -c "from rosgraph_msgs.msg import Log; print('✓ rosgraph_msgs 导入成功')"

# 3. 测试 roscore
timeout 5 roscore || echo "✓ roscore 可以启动（5秒后自动停止）"
```

### 预防措施

1. **不要用 pip 安装 ROS 包**：ROS 包应该通过 `apt` 安装
2. **使用虚拟环境时小心**：确保虚拟环境不会干扰 ROS 的 Python 路径
3. **定期更新**：`sudo apt update && sudo apt upgrade`

### 其他常见 ROS 问题

#### 问题：找不到 ROS 命令

```bash
# 解决方案：加载 ROS 环境
source /opt/ros/humble/setup.bash
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
```

#### 问题：MoveIt 无法导入

```bash
# 安装 MoveIt
sudo apt install ros-humble-moveit
```

#### 问题：相机驱动无法连接

```bash
# 检查 USB 权限
sudo usermod -a -G dialout $USER
# 需要重新登录才能生效
```

### 获取帮助

如果问题仍然存在：

1. 检查 ROS 官方文档：https://docs.ros.org/en/humble/
2. ROS 问答论坛：https://answers.ros.org/
3. 检查系统日志：`dmesg | tail -20`

