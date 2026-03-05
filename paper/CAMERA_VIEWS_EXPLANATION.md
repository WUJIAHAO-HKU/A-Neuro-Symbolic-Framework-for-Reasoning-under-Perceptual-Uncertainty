# PyBullet相机视图说明

## 📷 三个窗口的含义

在PyBullet GUI界面左侧显示的三个窗口分别代表：

### 1. Synthetic Camera RGB data（RGB图像）
- **含义**: 从合成相机视角看到的RGB彩色图像
- **内容**: 显示场景的视觉外观，包括物体颜色、桌面、背景等
- **用途**: 这是神经符号转换器的输入，用于物体检测和关系识别
- **特点**: 标准的RGB三通道图像，与真实相机拍摄的图像类似

### 2. Synthetic Camera Depth data（深度图像）
- **含义**: 从相机到场景中每个点的距离信息
- **内容**: 使用颜色强度表示距离（通常较近的物体颜色较深，较远的较浅）
- **用途**: 提供3D空间信息，帮助理解物体的空间位置关系
- **特点**: 单通道深度图，可以用于计算物体间的距离和位置关系

### 3. Synthetic Camera Segmentation Mask（分割掩码）
- **含义**: 每个物体和表面被分配了不同的颜色标签
- **内容**: 每个独立的物体/表面用不同颜色表示，便于区分
- **用途**: 展示物体识别结果，每个颜色代表一个检测到的物体或表面
- **特点**: 用于物体分割和识别，是符号表示的基础

## 🎯 在论文中的用途

这三个视图可以用于：

1. **方法章节**: 展示输入数据的多样性（RGB、深度、分割）
2. **实验章节**: 说明神经符号转换器处理的数据类型
3. **可视化**: 帮助读者理解系统如何从视觉输入中提取信息

## 📝 使用方法

### 保存图像

运行以下命令保存这些视图：

```bash
# 使用基础几何物体
python3 scripts/save_camera_views.py --output paper/figures

# 使用YCB对象
python3 scripts/save_camera_views.py --use_ycb --output paper/figures

# 显示GUI（可选）
python3 scripts/save_camera_views.py --gui --output paper/figures
```

### 在论文中引用

保存的图像可以这样引用：

```latex
\begin{figure}[h]
\centering
\includegraphics[width=0.32\textwidth]{figures/camera_rgb_view.png}
\includegraphics[width=0.32\textwidth]{figures/camera_depth_view.png}
\includegraphics[width=0.32\textwidth]{figures/camera_segmentation_view.png}
\caption{Three views from the synthetic camera: (a) RGB image showing visual appearance, 
(b) Depth image showing distance information, and (c) Segmentation mask showing object identities.}
\label{fig:camera_views}
\end{figure}
```

或者使用组合图：

```latex
\begin{figure}[h]
\centering
\includegraphics[width=0.95\textwidth]{figures/camera_views_combined.png}
\caption{Three views from the synthetic camera: RGB image (left), depth image (middle), 
and segmentation mask (right). These views demonstrate the multi-modal perception capabilities 
of our system.}
\label{fig:camera_views_combined}
\end{figure}
```

## 🔍 技术细节

- **RGB图像**: 224×224像素，3通道（R, G, B）
- **深度图像**: 224×224像素，单通道，单位：米
- **分割掩码**: 224×224像素，每个像素值对应物体ID

这些图像是神经符号转换器的输入，用于：
1. 物体检测（从RGB和分割掩码）
2. 空间关系推理（从深度和位置信息）
3. 符号状态生成（结合所有信息）

