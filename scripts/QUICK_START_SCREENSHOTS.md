# 快速开始：机器人实验截图

## 推荐方法：使用简化版本

由于完整版本需要所有项目依赖，**推荐使用简化版本**：

### 方法1：从视频提取（最简单）

如果您有实验视频录制：

```bash
# 从视频提取关键帧
python3 scripts/capture_robot_screenshots_simple.py \
    --mode video \
    --video your_experiment_video.mp4 \
    --timestamps 0 10 20 30 40 \
    --output paper/figures/robot_screenshots
```

这会：
1. 从视频的指定时间点提取帧
2. 自动创建复合图片 `real_world_robots.png`

### 方法2：从相机实时捕获

```bash
# 实时捕获（按SPACE键捕获每一帧）
python3 scripts/capture_robot_screenshots_simple.py \
    --mode camera \
    --output paper/figures/robot_screenshots \
    --num-frames 5
```

操作说明：
- **SPACE**: 捕获当前帧
- **ESC**: 跳过当前帧
- **Q**: 退出

### 方法3：从现有图片创建复合图

如果您已经有截图：

```bash
# 将图片放在 paper/figures/robot_screenshots/ 目录
# 然后创建复合图
python3 scripts/capture_robot_screenshots_simple.py \
    --mode composite \
    --input paper/figures/robot_screenshots \
    --output paper/figures/real_world_robots.png \
    --layout grid
```

## 完整版本（需要所有依赖）

如果您想使用完整版本（自动标注等），需要先修复模型文件：

```bash
# 1. 修复模型文件缩进错误（已修复）
# 2. 确保所有依赖已安装
pip install torch torchvision opencv-python pillow numpy

# 3. 运行完整版本
python3 scripts/capture_robot_experiment_screenshots.py \
    --robot panda \
    --task simple_stack \
    --composite \
    --output paper/figures/robot_screenshots
```

## 输出文件

脚本会生成：
- `paper/figures/robot_screenshots/initial_scene.png`
- `paper/figures/robot_screenshots/detection_results.png`
- `paper/figures/robot_screenshots/pick_action.png`
- `paper/figures/robot_screenshots/place_action.png`
- `paper/figures/robot_screenshots/final_state.png`
- `paper/figures/real_world_robots.png` (复合图，可直接用于论文)

## 图片命名建议

如果手动准备图片，请使用以下命名：
- `initial_scene.png` - 初始场景
- `detection_results.png` - 检测结果
- `pick_action.png` - 抓取动作
- `place_action.png` - 放置动作
- `final_state.png` - 最终状态

脚本会自动识别这些文件名并创建复合图。

## 故障排除

### 问题：找不到模块
**解决**：使用简化版本 `capture_robot_screenshots_simple.py`，它只需要基本依赖（opencv, pillow）

### 问题：相机无法打开
**解决**：
- 检查相机是否连接
- 尝试不同的相机索引：修改脚本中的 `cv2.VideoCapture(0)` 为 `cv2.VideoCapture(1)`
- 检查权限：`sudo usermod -a -G video $USER` (需要重新登录)

### 问题：视频无法打开
**解决**：
- 检查视频路径是否正确
- 确认视频格式支持（MP4, AVI等）
- 安装ffmpeg：`sudo apt install ffmpeg`

## 下一步

1. 运行脚本捕获图片
2. 检查生成的 `real_world_robots.png`
3. 如果满意，图片会自动被论文引用
4. 如果不满意，可以手动编辑图片后重新创建复合图

