# 可视化图表生成脚本

## 概述

`generate_visualizations.py` 脚本用于生成论文所需的所有可视化图表。该脚本基于论文中的数据自动生成高质量的科学图表。

## 功能

脚本可以生成以下9种可视化图表：

1. **success_rate_comparison.png** - 成功率对比图（所有场景）
2. **average_steps_comparison.png** - 平均步数对比图
3. **planning_time_comparison.png** - 规划时间对比图（对数尺度）
4. **ycb_success_rate_comparison.png** - YCB数据集成功率对比图
5. **ycb_confidence_threshold_ablation.png** - YCB置信度阈值消融研究
6. **threshold_sensitivity.png** - 阈值敏感性分析图（S型曲线和敏感性）
7. **uncertainty_reduction_analysis.png** - 不确定性减少分析（理论与实验对比）
8. **calibration_analysis.png** - 校准分析图（ECE, MCE, Brier Score）
9. **relation_performance_comparison.png** - 关系类型性能对比图

## 使用方法

### 生成所有图表

```bash
python3 scripts/generate_visualizations.py --all
```

### 生成特定图表

```bash
# 只生成成功率对比图
python3 scripts/generate_visualizations.py --success-rate

# 生成多个特定图表
python3 scripts/generate_visualizations.py --success-rate --steps --planning-time

# 生成所有YCB相关图表
python3 scripts/generate_visualizations.py --ycb-success --ycb-threshold
```

### 指定输出目录

```bash
python3 scripts/generate_visualizations.py --all --output-dir custom/figures
```

## 可用选项

- `--all`: 生成所有可视化图表
- `--success-rate`: 生成成功率对比图
- `--steps`: 生成平均步数对比图
- `--planning-time`: 生成规划时间对比图
- `--ycb-success`: 生成YCB成功率对比图
- `--ycb-threshold`: 生成YCB阈值消融图
- `--threshold-sensitivity`: 生成阈值敏感性分析图
- `--uncertainty`: 生成不确定性减少分析图
- `--calibration`: 生成校准分析图
- `--relation`: 生成关系性能对比图
- `--output-dir DIR`: 指定输出目录（默认：paper/figures）

## 图表说明

### 1. 成功率对比图
- 显示所有方法在三个场景（Simple Stack, Deep Stack, Clear+Stack）上的成功率
- 包含数值标签和图例
- 使用不同颜色区分不同方法

### 2. 平均步数对比图
- 比较不同方法完成任务所需的平均步数
- 显示效率差异

### 3. 规划时间对比图
- 使用对数尺度显示规划时间
- 突出显示我们方法的效率优势

### 4. YCB成功率对比图
- 水平条形图显示所有基线方法在YCB数据集上的表现
- 高亮显示我们的方法

### 5. YCB阈值消融图
- 显示不同置信度阈值对成功率的影响
- 标记最优阈值点

### 6. 阈值敏感性分析图
- 上图：成功率随阈值变化的S型曲线
- 下图：敏感性（导数）分析
- 标记稳健平台区域和最优阈值

### 7. 不确定性减少分析图
- 对比理论模型和实验数据
- 显示不确定性随信息收集步骤的减少
- 标记收敛点

### 8. 校准分析图
- 显示ECE、MCE和Brier Score
- 包含良好校准的参考线

### 9. 关系性能对比图
- 比较不同关系类型（On, LeftOf, CloseTo, Clear）的Precision、Recall和F1分数

## 数据来源

所有数据均来自论文中的表格和实验结果：
- Table 1 (tab:main_results): 主实验结果
- Table 2 (tab:ycb_results): YCB数据集结果
- Table 3 (tab:relation_performance): 关系类型性能
- 理论分析部分：阈值敏感性、不确定性减少模型

## 自定义数据

如果需要使用自己的数据，可以修改脚本中的相应数据字典：

```python
# 例如，修改成功率数据
methods = {
    'Ours': [94.0, 90.0, 88.0],  # 修改这里的值
    'DESPOT': [86.0, 78.0, 76.0],
    # ...
}
```

## 输出格式

- 所有图表以PNG格式保存
- 分辨率：300 DPI（适合论文发表）
- 尺寸：根据图表类型自动调整（通常10-12英寸宽）

## 依赖项

```bash
pip install matplotlib seaborn numpy
```

## 注意事项

1. 脚本使用非交互式后端（Agg），适合在服务器上运行
2. 所有图表使用论文中报告的实际数据
3. 颜色方案遵循科学出版标准
4. 所有图表包含适当的标签、图例和网格线

## 故障排除

如果遇到导入错误：
```bash
pip install --upgrade matplotlib seaborn numpy
```

如果图表显示不正确，检查：
1. 数据格式是否正确
2. 输出目录是否有写权限
3. matplotlib后端是否正确配置

