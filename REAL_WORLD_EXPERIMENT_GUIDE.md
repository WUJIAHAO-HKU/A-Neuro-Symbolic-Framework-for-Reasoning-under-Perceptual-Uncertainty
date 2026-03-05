# 真实机器人堆叠实验运行指南

本指南详细说明如何在真实机器人平台（Franka Emika Panda 或 UR5）上运行堆叠实验。

## 前置条件

### 1. 硬件要求
- **机器人**: Franka Emika Panda 或 Universal Robots UR5
- **相机**: Intel RealSense D435/D455 或 Azure Kinect DK
- **计算平台**: 支持 CUDA 的 GPU（推荐）或 CPU
- **网络**: 机器人控制器与计算平台在同一网络

### 2. 软件环境

#### ROS 环境
```bash
# 安装 ROS (以 Noetic 为例)
sudo sh -c 'echo "deb http://packages.ros.org/ros/ubuntu $(lsb_release -sc) main" > /etc/apt/sources.list.d/ros-latest.list'
sudo apt-key adv --keyserver 'hkp://keyserver.ubuntu.com:80' --recv-key C1CF6E31E6BADE8868B172B4F42ED6FBAB17C654
sudo apt update
sudo apt install ros-noetic-desktop-full

# 初始化 ROS
source /opt/ros/noetic/setup.bash
echo "source /opt/ros/noetic/setup.bash" >> ~/.bashrc

# 安装 MoveIt
sudo apt install ros-noetic-moveit
```

#### Python 依赖
```bash
# 安装 MoveIt Python 接口
pip install moveit-commander

# 安装相机驱动
pip install pyrealsense2  # RealSense
# 或
pip install pyk4a  # Azure Kinect (需要额外配置)
```

#### 机器人驱动
- **Panda**: 安装 `franka_ros` 和 `panda_moveit_config`
- **UR5**: 安装 `universal_robots` 和 `ur5_moveit_config`

## 步骤 1: 环境检查

运行环境检查脚本：

```bash
python3 scripts/check_real_world_setup.py
```

该脚本会检查：
- ✓ ROS 环境变量
- ✓ MoveIt 安装
- ✓ 相机驱动
- ✓ 模型文件
- ✓ 标定文件
- ✓ 配置文件

## 步骤 2: 相机标定

### RealSense 标定

1. **内参标定**（使用 RealSense SDK）:
```bash
# 使用 RealSense 自带的标定工具
rs-enumerate-devices -c
```

2. **手眼标定**（相机到机器人基座）:
   - 使用棋盘格或 AprilTag
   - 运行手眼标定程序（例如 `easy_handeye` 或自定义脚本）
   - 保存标定结果为 JSON 格式

标定文件格式 (`calibrations/realsense_panda.json`):
```json
{
  "intrinsics": [[fx, 0, cx], [0, fy, cy], [0, 0, 1]],
  "distortion": [k1, k2, p1, p2, k3],
  "extrinsics": [[r11, r12, r13, tx],
                 [r21, r22, r23, ty],
                 [r31, r32, r33, tz],
                 [0, 0, 0, 1]]
}
```

### Azure Kinect 标定

类似流程，使用 Azure Kinect SDK 进行标定。

## 步骤 3: 配置实验参数

编辑 `configs/real_world_eval.yaml`:

```yaml
model:
  checkpoint: "checkpoints/best_model.pth"  # 确保路径正确
  device: "cuda"  # 或 "cpu"

robot:
  type: "panda"  # 或 "ur5"
  move_group: "panda_arm"  # 根据机器人类型调整
  gripper_group: "hand"  # 根据机器人类型调整

camera:
  camera_type: "realsense"  # 或 "azure_kinect"
  serial: null  # 如果有多台相机，指定序列号
  calibration_path: "calibrations/realsense_panda.json"
  width: 640
  height: 480
  fps: 30

tasks:
  - name: "Simple Stack"
    source_object: "obj_0"
    target_object: "obj_1"
    trials: 20
  - name: "Complex Stack"
    source_object: "obj_2"
    target_object: "obj_3"
    trials: 20

logging:
  dir: "real_world/logs"
```

## 步骤 4: 启动 ROS 和 MoveIt

### 终端 1: 启动 ROS Core
```bash
roscore
```

### 终端 2: 启动机器人驱动和 MoveIt
```bash
# Panda
roslaunch panda_moveit_config demo.launch

# 或 UR5
roslaunch ur5_moveit_config demo.launch
```

### 终端 3: 启动相机节点（如果使用 ROS 节点）
```bash
# RealSense
roslaunch realsense2_camera rs_camera.launch

# 或 Azure Kinect
roslaunch azure_kinect_ros_driver driver.launch
```

## 步骤 5: 运行实验

在**新的终端**中运行：

```bash
# 确保 ROS 环境已加载
source /opt/ros/<distro>/setup.bash

# 运行实验
python3 scripts/run_real_world_eval.py --config configs/real_world_eval.yaml
```

## 实验流程

脚本会自动执行以下步骤：

1. **初始化**:
   - 加载训练好的模型
   - 连接相机
   - 连接机器人控制器

2. **对每个任务**:
   - 对每个 trial:
     - 采集 RGB-D 图像
     - 运行神经符号翻译器生成符号置信度
     - 根据符号预测估计抓取/放置位姿
     - 执行 pick-place 动作
     - 验证任务是否成功
     - 记录结果

3. **结果保存**:
   - CSV 日志: `real_world/logs/real_world_results_<timestamp>.csv`
   - 包含: 任务名称、trial 编号、成功率、执行时间、步骤数等

## 结果分析

实验完成后，查看日志文件：

```bash
# 查看最新日志
ls -lt real_world/logs/ | head -5

# 查看结果
cat real_world/logs/real_world_results_<timestamp>.csv
```

日志格式：
```csv
task_name,trial,success,steps,time_seconds,info_actions
Simple Stack,1,True,2,12.5,0
Simple Stack,2,True,2,11.8,0
...
```

## 故障排除

### 问题 1: ROS 连接失败
```
ImportError: moveit_commander is required
```
**解决**: 
- 确保已安装 `moveit-commander`
- 确保 ROS 环境已加载: `source /opt/ros/<distro>/setup.bash`

### 问题 2: 相机无法连接
```
RuntimeError: Incomplete RealSense frame
```
**解决**:
- 检查相机 USB 连接
- 检查相机权限: `sudo usermod -a -G dialout $USER` (需要重新登录)
- 尝试指定相机序列号

### 问题 3: 机器人无法连接
```
Failed to connect to robot
```
**解决**:
- 检查机器人 IP 地址和网络连接
- 确保机器人处于远程控制模式
- 检查 MoveIt 配置是否正确

### 问题 4: 标定文件错误
```
KeyError: 'intrinsics'
```
**解决**:
- 检查标定文件路径
- 验证 JSON 格式是否正确
- 重新运行相机标定

### 问题 5: 模型加载失败
```
FileNotFoundError: checkpoints/best_model.pth
```
**解决**:
- 确保模型文件存在
- 检查配置文件中的路径
- 如果路径不同，更新配置文件

## 安全注意事项

⚠️ **重要**: 运行真实机器人实验时，请遵守以下安全规范：

1. **紧急停止**: 确保紧急停止按钮随时可用
2. **工作空间**: 确保机器人工作空间内无人员
3. **速度限制**: 代码中已设置较低的速度和加速度限制（40% 速度，30% 加速度）
4. **力控**: 使用阻抗控制，避免过度施力
5. **监控**: 实验过程中持续监控机器人状态

## 下一步

实验完成后：
1. 分析日志文件，计算成功率
2. 更新论文中的真实实验表格
3. 如有失败案例，分析失败原因（标定误差、抓取失败、放置偏差等）
4. 根据结果调整参数（抓取高度、放置精度等）

## 联系与支持

如遇到问题，请检查：
- 日志文件中的错误信息
- ROS 日志: `~/.ros/log/`
- 机器人控制器日志

