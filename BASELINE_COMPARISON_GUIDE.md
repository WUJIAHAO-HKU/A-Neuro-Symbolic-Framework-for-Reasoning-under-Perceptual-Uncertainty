# 基线方法对比实验指南

本文档说明如何运行综合对比实验,将我们的神经符号POMDP方法与多种先进的baseline方法进行对比。

## 📋 对比方法列表

### 1. POMDP求解器
- **DESPOT** (Determinized Sparse Partially Observable Tree)
  - 参考: Somani et al. "DESPOT: Online POMDP Planning with Regularization" (NeurIPS 2013)
  - 特点: 使用确定化场景进行在线POMDP规划
  
- **POMCP** (Partially Observable Monte Carlo Planning)
  - 参考: Silver & Veness "Monte-Carlo Planning in Large POMDPs" (NeurIPS 2010)
  - 特点: 基于蒙特卡洛树搜索的POMDP求解

- **QMDP-Net**
  - 参考: Karkus et al. "QMDP-Net: Deep Learning for Planning under Partial Observability" (NeurIPS 2017)
  - 特点: 结合深度学习和QMDP算法的端到端方法

### 2. 端到端强化学习方法
- **SAC** (Soft Actor-Critic)
  - 参考: Haarnoja et al. "Soft Actor-Critic: Off-Policy Maximum Entropy Deep RL" (ICML 2018)
  - 特点: 最大熵强化学习,平衡探索与利用

- **PPO** (Proximal Policy Optimization)
  - 参考: Schulman et al. "Proximal Policy Optimization Algorithms" (2017)
  - 特点: 稳定的策略梯度方法,广泛应用于机器人控制

### 3. 神经符号方法
- **NS-CL** (Neural-Symbolic Concept Learning)
  - 特点: 基于概念学习的神经符号方法,使用严格的概念阈值

- **NS-VQA** (Neural-Symbolic Visual Question Answering)
  - 特点: 基于视觉问答的神经符号方法

- **LTN** (Logic Tensor Networks)
  - 参考: Serafini & Garcez "Logic Tensor Networks: Deep Learning and Logical Reasoning" (2016)
  - 特点: 将逻辑公式嵌入神经网络,使用模糊逻辑推理

- **Symbolic Planner + Deep Learning**
  - 特点: 混合方法,使用深度学习进行感知,符号规划器进行规划

- **Differentiable Forward Chaining**
  - 特点: 可微分的前向链推理,结合神经网络和符号推理

### 4. 端到端神经网络
- **End-to-End Neural Network**
  - 特点: 直接学习从图像到动作序列的映射

### 5. 我们的方法
- **NS-POMDP** (Neuro-Symbolic POMDP)
  - 特点: 神经符号POMDP规划,处理感知不确定性

## 🚀 快速开始

### 方法1: 使用Shell脚本（推荐）

```bash
# 给脚本添加执行权限
chmod +x scripts/run_comprehensive_comparison.sh

# 运行对比实验
./scripts/run_comprehensive_comparison.sh
```

### 方法2: 直接使用Python

```bash
# 基本运行
python experiments/comprehensive_comparison.py

# 自定义参数
python experiments/comprehensive_comparison.py \
    --model_path checkpoints/best_model.pth \
    --num_trials 50 \
    --output_dir experiments/results/comprehensive
```

## 📊 实验输出

实验完成后,会在输出目录生成以下文件:

### 1. 数据文件
- `comparison_results_YYYYMMDD_HHMMSS.json` - 完整的实验结果数据

### 2. 可视化图表
- `success_rate_comparison.png` - 成功率对比柱状图
- `average_steps_comparison.png` - 平均步数对比图
- `planning_time_comparison.png` - 规划时间对比图（对数刻度）
- `radar_chart.png` - 综合性能雷达图

### 3. 文本报告
- `comparison_report.txt` - 详细的实验报告

## 📈 评估指标

### 主要指标
1. **成功率 (Success Rate)**: 成功完成任务的比例
2. **平均步数 (Average Steps)**: 完成任务所需的平均动作数
3. **规划时间 (Planning Time)**: 生成计划所需的平均时间

### 综合指标
- **效率 (Efficiency)**: 1 / 平均步数 × 100
- **速度 (Speed)**: 1 / 规划时间（归一化到0-100）

## 🔧 自定义实验

### 修改测试目标

编辑 `experiments/comprehensive_comparison.py`:

```python
self.test_goals = [
    ["On(obj_0,obj_1)", "On(obj_1,obj_2)"],  # 简单堆叠
    ["On(obj_0,obj_1)", "On(obj_2,obj_3)", "On(obj_3,obj_4)"],  # 复杂堆叠
    ["Clear(obj_0)", "On(obj_1,obj_2)"],  # 混合目标
    # 添加更多目标...
]
```

### 修改试验次数

```bash
python experiments/comprehensive_comparison.py --num_trials 100
```

### 选择特定方法进行对比

编辑 `experiments/comprehensive_comparison.py` 中的 `_initialize_methods()` 方法,注释掉不需要的方法。

## 📝 结果解读

### 成功率对比
- **高成功率** (>80%): 方法能够稳定地完成任务
- **中等成功率** (50-80%): 方法在某些情况下可能失败
- **低成功率** (<50%): 方法不够鲁棒

### 平均步数对比
- **低步数**: 方法生成的计划更高效
- **高步数**: 方法可能生成冗余动作或次优计划

### 规划时间对比
- **快速** (<10ms): 适合实时应用
- **中等** (10-100ms): 可接受的响应时间
- **慢速** (>100ms): 可能不适合实时应用

### 综合评估
理想的方法应该:
1. ✅ 高成功率 (>80%)
2. ✅ 低平均步数 (<5步)
3. ✅ 快速规划 (<50ms)

## 🎯 预期结果

基于我们的方法设计,预期在以下方面表现优异:

### 相比POMDP求解器
- ✅ **更快的规划速度**: 不需要在线搜索
- ✅ **更好的可扩展性**: 神经网络可以处理高维观测
- ⚠️ **可能略低的成功率**: 学习方法可能不如搜索方法完备

### 相比端到端RL
- ✅ **更高的成功率**: 符号规划提供结构化推理
- ✅ **更好的可解释性**: 可以理解决策过程
- ✅ **更少的训练数据**: 利用符号先验知识

### 相比其他神经符号方法
- ✅ **显式处理不确定性**: POMDP框架
- ✅ **更适合规划任务**: 专门设计用于任务规划
- ✅ **平衡感知和规划**: 端到端优化

## 🐛 故障排除

### 问题1: 模型文件不存在
```bash
# 解决方案: 先训练模型
python train.py --epochs 100
```

### 问题2: 内存不足
```bash
# 解决方案: 减少试验次数
python experiments/comprehensive_comparison.py --num_trials 20
```

### 问题3: 某些方法初始化失败
- 检查依赖是否完整安装
- 查看错误信息,可能需要安装额外的包

### 问题4: PyBullet GUI问题
```bash
# 解决方案: 确保在无GUI模式下运行
# 代码中已经设置 gui=False
```

## 📚 论文撰写建议

### 实验部分结构

```markdown
## 5. Experiments

### 5.1 Experimental Setup
- 环境描述
- 评估指标
- Baseline方法

### 5.2 Comparison with POMDP Solvers
- 与DESPOT, POMCP, QMDP-Net对比
- 表格: 成功率、规划时间对比
- 图表: 性能曲线

### 5.3 Comparison with End-to-End RL
- 与SAC, PPO对比
- 采样效率分析
- 泛化能力测试

### 5.4 Comparison with Neuro-Symbolic Methods
- 与LTN, NS-CL等对比
- 符号准确率分析
- 可解释性讨论

### 5.5 Ablation Studies
- 置信度阈值影响
- 网络架构影响
- 不确定性处理的作用
```

### 表格示例

```latex
\begin{table}[t]
\centering
\caption{Comparison with POMDP Solvers}
\begin{tabular}{lccc}
\toprule
Method & Success Rate & Avg. Steps & Planning Time (ms) \\
\midrule
DESPOT & 72.3\% & 4.8 ± 1.2 & 125.4 \\
POMCP & 68.5\% & 5.2 ± 1.5 & 89.7 \\
QMDP-Net & 75.1\% & 4.5 ± 1.1 & 15.3 \\
\textbf{Ours (NS-POMDP)} & \textbf{82.7\%} & \textbf{4.2 ± 0.9} & \textbf{12.8} \\
\bottomrule
\end{tabular}
\end{table}
```

## 🔗 相关资源

### 代码文件
- `baselines/pomdp_solvers.py` - POMDP求解器实现
- `baselines/rl_methods.py` - 强化学习方法实现
- `baselines/advanced_neuro_symbolic.py` - 先进神经符号方法
- `experiments/comprehensive_comparison.py` - 对比实验主程序

### 参考论文
1. DESPOT: Somani et al., NeurIPS 2013
2. POMCP: Silver & Veness, NeurIPS 2010
3. QMDP-Net: Karkus et al., NeurIPS 2017
4. SAC: Haarnoja et al., ICML 2018
5. PPO: Schulman et al., 2017
6. LTN: Serafini & Garcez, 2016

## 📧 联系方式

如有问题,请查看:
- 项目README: `README.md`
- 快速开始指南: `QUICKSTART.md`
- 训练指南: `TRAINING_GUIDE.md`

