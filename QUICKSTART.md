# 快速开始指南

## 5分钟快速体验

### 步骤1: 安装依赖

```bash
pip install -r requirements.txt
```

### 步骤2: 生成少量测试数据

```bash
# 生成100个样本用于快速测试（约1-2分钟）
python3 scripts/generate_data.py --num_samples 100 --num_objects 3
```

### 步骤3: 快速训练（可选）

如果你想快速测试训练流程（使用小数据集）：

```bash
# 修改 configs/train_config.yaml 中的 num_epochs 为较小的值（如5）
# 然后运行：
python3 scripts/train_translator.py --config configs/train_config.yaml
```

### 步骤4: 运行简单实验

即使没有训练好的模型，也可以测试环境：

```python
# 创建测试脚本 test_env.py
from environment.tabletop_env import TabletopEnvironment

env = TabletopEnvironment(gui=True)
env.randomize_scene(num_objects=3)

# 获取图像
rgb, depth = env.get_camera_image()
print(f"图像尺寸: {rgb.shape}")

# 获取真实符号状态
symbols = env.compute_true_symbols()
print("符号状态:")
for pred, val in symbols.items():
    if val > 0.5:
        print(f"  {pred}: {val}")

env.close()
```

运行：
```bash
python3 test_env.py
```

## 完整流程（用于实际研究）

### 1. 生成完整数据集（约30-60分钟）

```bash
python3 scripts/generate_data.py --num_samples 10000 --num_objects 5
```

### 2. 训练模型（约2-4小时，取决于GPU）

```bash
python3 scripts/train_translator.py --config configs/train_config.yaml
```

### 3. 运行完整实验

```bash
python3 experiments/run_experiments.py --num_trials 20
```

## 验证安装

运行以下命令验证所有模块是否正确安装：

```python
# test_installation.py
import sys

try:
    import pybullet as p
    print("✓ PyBullet 安装成功")
except ImportError:
    print("✗ PyBullet 未安装")

try:
    import torch
    print(f"✓ PyTorch 安装成功 (版本: {torch.__version__})")
    print(f"  CUDA 可用: {torch.cuda.is_available()}")
except ImportError:
    print("✗ PyTorch 未安装")

try:
    from environment.tabletop_env import TabletopEnvironment
    print("✓ 环境模块导入成功")
except ImportError as e:
    print(f"✗ 环境模块导入失败: {e}")

try:
    from models.neuro_symbolic_translator import NeuroSymbolicTranslator
    print("✓ 模型模块导入成功")
except ImportError as e:
    print(f"✗ 模型模块导入失败: {e}")

print("\n如果所有模块都显示 ✓，说明安装成功！")
```

保存为 `test_installation.py` 并运行：
```bash
python test_installation.py
```

