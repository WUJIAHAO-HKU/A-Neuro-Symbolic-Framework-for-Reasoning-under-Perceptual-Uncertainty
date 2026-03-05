# 真实机器人实验图片添加指南

## 图片要求

### 1. 图片位置
请将机器人实验图片放置在：
```
paper/figures/real_world_robots.png
```

### 2. 图片内容建议

论文中已经添加了图片引用，建议包含以下内容：

#### Franka Panda 部分（左侧或上半部分）：
- **初始场景**：显示桌面上的物体，机器人准备开始
- **感知阶段**：展示相机视角和检测到的物体
- **抓取动作**：机器人执行pick操作
- **放置动作**：机器人执行place操作，完成堆叠
- **最终状态**：成功堆叠的物体

#### UR5 部分（右侧或下半部分）：
- **初始场景**：多个物体的复杂场景
- **信息收集**：展示信息收集动作（如相机移动）
- **堆叠序列**：展示多步堆叠过程
- **成功完成**：最终的多层堆叠结果

### 3. 图片格式要求

- **格式**：PNG（推荐）或PDF
- **分辨率**：至少300 DPI，确保打印质量
- **尺寸**：建议宽度为论文双栏宽度（约17cm），高度根据内容调整
- **布局**：可以使用2x2或2x3的网格布局，展示不同阶段

### 4. 图片命名

如果使用多张图片组合，可以：
- 创建一张组合图片：`real_world_robots.png`
- 或者使用subfig包分别引用多张图片

### 5. 替代方案：使用subfig

如果您有多张独立的图片，可以使用subfig包：

```latex
\begin{figure*}[t]
\centering
\subfloat[Franka Panda - Initial Scene]{\includegraphics[width=0.3\textwidth]{figures/panda_initial.png}}
\subfloat[Franka Panda - Stacking]{\includegraphics[width=0.3\textwidth]{figures/panda_stacking.png}}
\subfloat[Franka Panda - Success]{\includegraphics[width=0.3\textwidth]{figures/panda_success.png}}\\
\subfloat[UR5 - Initial Scene]{\includegraphics[width=0.3\textwidth]{figures/ur5_initial.png}}
\subfloat[UR5 - Stacking]{\includegraphics[width=0.3\textwidth]{figures/ur5_stacking.png}}
\subfloat[UR5 - Success]{\includegraphics[width=0.3\textwidth]{figures/ur5_success.png}}
\caption{Real-world robot experimental setups and execution sequences...}
\label{fig:real_world_robots}
\end{figure*}
```

## 当前状态

✅ 已在论文中添加图片引用（Figure~\ref{fig:real_world_robots}）
✅ 图片caption已准备好，描述了两个平台的实验过程
✅ 图片位置设置为：`figures/real_world_robots.png`

## 下一步操作

1. **准备图片**：
   - 从真实机器人实验中截取关键帧
   - 确保图片清晰，展示机器人、物体和场景
   - 可以包含标注（如物体标签、动作说明）

2. **图片处理**：
   - 调整图片大小和分辨率
   - 确保对比度足够，文字清晰可读
   - 统一图片风格（如背景、光照）

3. **保存图片**：
   - 保存为 `paper/figures/real_world_robots.png`
   - 或者使用subfig方案，保存多张独立图片

4. **编译检查**：
   - 编译LaTeX文件
   - 检查图片是否正确显示
   - 确认caption格式正确

## 图片内容建议

### 关键展示点：
1. **硬件配置**：清晰展示机器人、相机位置
2. **感知能力**：展示检测到的物体和预测的符号状态
3. **执行过程**：展示关键动作（pick, place）
4. **成功结果**：展示最终堆叠成功的状态
5. **信息收集**：如果有，展示信息收集动作

### 视觉元素建议：
- 使用箭头或标注指示关键动作
- 可以叠加显示检测框或符号预测结果
- 保持图片风格一致（如相同的背景、光照条件）
- 确保机器人、物体和桌面都清晰可见

## 注意事项

- 确保图片中的文字（如果有）足够大，打印后仍可读
- 避免图片过于复杂，重点突出关键信息
- 如果使用截图，确保分辨率足够高
- 考虑使用专业的图片编辑软件（如Photoshop、GIMP）进行后期处理

