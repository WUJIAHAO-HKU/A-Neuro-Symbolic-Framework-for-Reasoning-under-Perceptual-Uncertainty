# 使用指南

## 项目概述

本项目实现了一个神经符号任务规划系统，用于处理桌面物体操作中的感知不确定性。

## 快速开始

### 1. 环境安装

```bash
# 安装依赖
pip install -r requirements.txt
```

### 2. 生成训练数据

```bash
# 生成10000个训练样本（无GUI，速度更快）
python scripts/generate_data.py --num_samples 10000 --num_objects 5

# 如果想查看生成过程，可以添加 --gui 参数
python scripts/generate_data.py --num_samples 1000 --gui
```

生成的数据将保存在 `data/raw/dataset_10000.pkl`

### 3. 训练神经符号转换器

```bash
# 使用默认配置训练
python scripts/train_translator.py --config configs/train_config.yaml

# 训练过程会：
# - 自动加载数据集
# - 训练模型并保存检查点
# - 使用TensorBoard记录训练过程（如果启用）
```

训练好的模型将保存在 `checkpoints/best_model.pth`

### 4. 运行实验

```bash
# 运行单个场景实验
python experiments/run_experiments.py --scenario simple_stack --num_trials 10

# 运行所有场景实验
python experiments/run_experiments.py --num_trials 10

# 查看实验过程（添加 --gui）
python experiments/run_experiments.py --scenario simple_stack --gui
```

实验结果将保存在 `experiments/results/` 目录下

## 项目结构说明

```
.
├── environment/          # PyBullet模拟环境
│   └── tabletop_env.py  # 桌面环境实现
├── models/              # 神经网络模型
│   └── neuro_symbolic_translator.py  # 神经符号转换器
├── planning/            # 符号规划器
│   └── pddl_planner.py  # PDDL规划器接口
├── utils/               # 工具函数
│   ├── data_generator.py  # 数据生成器
│   ├── dataset.py        # 数据集类
│   └── symbol_utils.py   # 符号处理工具
├── core/                # 核心系统
│   └── neuro_symbolic_planner.py  # 神经符号规划器主类
├── scripts/             # 脚本文件
│   ├── generate_data.py      # 数据生成脚本
│   └── train_translator.py   # 训练脚本
├── experiments/         # 实验相关
│   └── run_experiments.py    # 实验运行脚本
├── configs/             # 配置文件
│   └── train_config.yaml     # 训练配置
├── paper/               # 论文相关
│   ├── main.tex        # 主LaTeX文件
│   ├── sections/       # 各章节
│   └── references.bib  # 参考文献
└── data/                # 数据目录
    └── raw/            # 原始数据
```

## 核心模块说明

### 1. 环境模块 (environment/)

`TabletopEnvironment` 类提供：
- 场景创建和物体添加
- 相机渲染（RGB和深度图）
- 真实符号状态计算
- 物理模拟

### 2. 模型模块 (models/)

`NeuroSymbolicTranslator` 类：
- 输入：RGB图像
- 输出：物体检测结果和关系预测（带置信度）
- 基于ResNet-18的架构

### 3. 规划模块 (planning/)

`PDDLPlanner` 类：
- PDDL领域文件定义
- 符号规划接口
- 不确定性处理

### 4. 核心系统 (core/)

`NeuroSymbolicPlanner` 类：
- 整合所有模块
- 闭环任务执行
- 不确定性处理和信息收集

## 配置说明

### 训练配置 (configs/train_config.yaml)

主要参数：
- `model`: 模型架构配置
- `training`: 训练超参数
- `data`: 数据相关配置
- `uncertainty`: 不确定性处理参数

### 修改配置

可以根据需要调整：
- 置信度阈值 (`uncertainty.confidence_threshold`)
- 最大重试次数 (`uncertainty.max_retries`)
- 批次大小和学习率 (`training.batch_size`, `training.learning_rate`)

## 实验场景

当前支持的实验场景：
1. **simple_stack**: 简单堆叠（3个物体）
2. **complex_stack**: 复杂堆叠（5个物体，多个堆）
3. **arrangement**: 排列任务（4个物体，左右排列）

可以在 `experiments/run_experiments.py` 中添加新场景。

## 论文编译

```bash
cd paper
make          # 编译PDF
make view     # 编译并查看
make clean    # 清理临时文件
```

需要安装LaTeX环境（如TeX Live）。

## 常见问题

### 1. PyBullet安装问题

如果遇到PyBullet安装问题，可以尝试：
```bash
pip install pybullet --upgrade
```

### 2. CUDA/GPU支持

确保安装了支持CUDA的PyTorch：
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
```

### 3. 数据生成速度慢

- 使用 `--gui False`（默认）可以加速
- 减少 `num_samples` 进行测试
- 使用多进程（需要修改代码）

### 4. 规划器问题

当前PDDL规划器使用占位实现。要使用真实规划器：
- 安装 Fast-Downward 或 Pyperplan
- 修改 `planning/pddl_planner.py` 中的 `_call_planner` 方法

## 下一步工作

1. **完善规划器**：集成真实的PDDL规划器（如Fast-Downward）
2. **改进模型**：尝试更先进的架构（如Transformer）
3. **真实数据**：收集真实世界的图像数据进行微调
4. **更多场景**：扩展支持更复杂的操作任务
5. **物理执行**：集成真实机器人进行实际测试

## 引用

如果使用本项目，请引用：

```bibtex
@article{your_paper_2024,
  title={Neuro-Symbolic Task Planning for Tabletop Manipulation under Perceptual Uncertainty},
  author={Your Name},
  journal={Conference Name},
  year={2024}
}
```

