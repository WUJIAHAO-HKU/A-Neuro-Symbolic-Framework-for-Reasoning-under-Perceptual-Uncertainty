# 机器人实验截图脚本使用指南

## 概述

`capture_robot_experiment_screenshots.py` 脚本用于在真实机器人实验过程中自动捕获关键帧，并生成适合论文使用的图片。

## 功能特点

1. **自动捕获关键帧**：
   - 初始场景
   - 物体检测和符号预测结果
   - 抓取动作
   - 放置动作
   - 最终状态

2. **自动标注**：
   - 物体检测框
   - 物体标签
   - 符号预测结果
   - 阶段标签
   - 成功指示器

3. **高质量输出**：
   - PNG格式，300 DPI
   - 适合论文打印质量
   - 可自动组合成复合图片

## 使用方法

### 基本用法

```bash
# 捕获Panda机器人的Simple Stack实验
python scripts/capture_robot_experiment_screenshots.py \
    --robot panda \
    --task simple_stack \
    --output paper/figures/robot_screenshots

# 捕获UR5机器人的Complex Stack实验
python scripts/capture_robot_experiment_screenshots.py \
    --robot ur5 \
    --task complex_stack \
    --output paper/figures/robot_screenshots
```

### 完整参数

```bash
python scripts/capture_robot_experiment_screenshots.py \
    --checkpoint checkpoints/best_model_20250718.pth \
    --robot panda \
    --task simple_stack \
    --output paper/figures/robot_screenshots \
    --composite \
    --source-obj 0 \
    --target-obj 1
```

### 参数说明

- `--checkpoint`: 模型检查点路径（默认：`checkpoints/best_model_20250718.pth`）
- `--robot`: 机器人类型，`panda` 或 `ur5`（默认：`panda`）
- `--task`: 任务类型，`simple_stack` 或 `complex_stack`（默认：`simple_stack`）
- `--output`: 输出目录（默认：`paper/figures/robot_screenshots`）
- `--composite`: 是否创建复合图片（可选）
- `--source-obj`: 源物体索引（默认：0）
- `--target-obj`: 目标物体索引（默认：1）

## 输出文件

### 单独帧

脚本会在输出目录中保存以下文件：

- `initial_scene.png` - 初始场景
- `detection_results.png` - 检测结果
- `pick_action.png` - 抓取动作
- `place_action.png` - 放置动作
- `final_state.png` - 最终状态

### 复合图片

如果使用 `--composite` 选项，会生成：

- `real_world_panda_simple_stack.png` - Panda机器人复合图
- `real_world_ur5_complex_stack.png` - UR5机器人复合图

## 工作流程

1. **初始化**：
   - 加载模型检查点
   - 连接机器人控制器
   - 初始化相机接口

2. **捕获序列**：
   - 捕获初始场景
   - 运行感知并捕获检测结果
   - 执行抓取动作并捕获
   - 执行放置动作并捕获
   - 捕获最终状态

3. **后处理**：
   - 标注图片（检测框、标签、符号）
   - 保存为高质量PNG
   - 可选：创建复合图片

## 图片标注说明

### 检测框
- **绿色框**：检测到的物体
- **红色框**：当前操作的目标物体
- **标签**：物体ID（如 `obj_0`, `obj_1`）

### 符号预测
- 显示检测到的关系数量
- 格式：`RelationName: N detected`

### 阶段标签
- 左上角显示当前阶段（如 "Initial", "Pick Action"）

### 成功指示器
- 最终状态时显示 "SUCCESS" 标签

## 集成到实验流程

### 方法1：独立运行

在实验开始前或结束后运行脚本：

```bash
# 在实验前准备场景
python scripts/capture_robot_experiment_screenshots.py --robot panda --task simple_stack

# 手动执行实验步骤，脚本会自动捕获
```

### 方法2：集成到实验代码

修改 `real_world/experiment_runner.py`，在关键步骤调用捕获函数：

```python
from scripts.capture_robot_experiment_screenshots import ExperimentScreenshotCapture

# 在实验开始时
capture = ExperimentScreenshotCapture(...)
capture.capture_initial_scene()

# 在执行动作时
capture.capture_pick_action(obj_idx)
capture.capture_place_action(target_idx)

# 在实验结束时
capture.capture_final_state()
capture.create_composite_figure("panda", "simple_stack")
```

## 图片质量要求

### 分辨率
- 最小：640x480
- 推荐：1280x960 或更高
- DPI：300（打印质量）

### 格式
- PNG（无损压缩）
- RGB颜色空间

### 内容要求
- 清晰的机器人可见
- 物体清晰可见
- 桌面背景整洁
- 光照均匀

## 故障排除

### 常见问题

1. **相机连接失败**
   - 检查相机是否正确连接
   - 确认相机驱动已安装
   - 检查权限（可能需要sudo）

2. **机器人连接失败**
   - 确认ROS环境已设置
   - 检查MoveIt是否正确启动
   - 确认机器人已上电

3. **模型加载失败**
   - 检查检查点路径是否正确
   - 确认模型架构匹配

4. **图片质量不佳**
   - 调整相机曝光设置
   - 改善光照条件
   - 检查相机校准

## 后续处理

### 手动编辑

可以使用图像编辑软件（如GIMP、Photoshop）进行：
- 调整亮度和对比度
- 添加箭头或标注
- 统一图片风格
- 裁剪和调整大小

### 创建论文图片

将捕获的图片组合成论文需要的格式：

```bash
# 使用ImageMagick组合图片
montage paper/figures/robot_screenshots/*.png \
    -tile 3x2 -geometry 640x480+5+5 \
    paper/figures/real_world_robots.png
```

或使用Python脚本：

```python
from PIL import Image

# 加载图片
images = [Image.open(f"paper/figures/robot_screenshots/{name}.png") 
          for name in ["initial", "detection", "pick", "place", "final"]]

# 创建复合图
composite = Image.new("RGB", (1920, 960))
# ... 组合逻辑 ...
composite.save("paper/figures/real_world_robots.png", "PNG", dpi=(300, 300))
```

## 注意事项

1. **实验环境**：
   - 确保实验环境整洁
   - 背景简洁，避免干扰
   - 光照均匀

2. **时间同步**：
   - 脚本会在每个阶段等待1秒
   - 确保机器人动作完成后再捕获

3. **存储空间**：
   - 每张图片约1-5MB
   - 确保有足够的存储空间

4. **权限**：
   - 可能需要相机和机器人访问权限
   - 某些系统需要sudo权限

## 示例输出

成功运行后，您应该看到：

```
=== Capturing experiment sequence: simple_stack ===
1. Capturing initial scene...
Saved: paper/figures/robot_screenshots/initial_scene.png
2. Capturing detection results...
Saved: paper/figures/robot_screenshots/detection_results.png
3. Capturing pick action (obj_0)...
Saved: paper/figures/robot_screenshots/pick_action.png
4. Capturing place action (target: obj_1)...
Saved: paper/figures/robot_screenshots/place_action.png
5. Capturing final state...
Saved: paper/figures/robot_screenshots/final_state.png

=== Capture sequence complete ===
Captured 5 frames
Created composite figure: paper/figures/real_world_panda_simple_stack.png
```

## 联系和支持

如有问题，请检查：
1. 依赖是否完整安装
2. 相机和机器人是否正确连接
3. 配置文件是否正确

