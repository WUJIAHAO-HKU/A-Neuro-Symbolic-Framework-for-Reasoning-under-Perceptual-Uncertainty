# YCB数据集集成指南

## 📋 概述

YCB (Yale-CMU-Berkeley) Object and Model Set 是机器人操作研究的标准基准数据集。本指南将帮助您下载、集成并使用YCB数据集进行实验。

---

## 🔗 官方资源

- **官方网站**: http://ycbbenchmarks.org/
- **数据下载**: http://ycbbenchmarks.org/object-models/
- **论文引用**: 
  - Calli et al., "Benchmarking in Manipulation Research: Using the Yale-CMU-Berkeley Object and Model Set", IEEE RAM 2015
  - DOI: 10.1109/MRA.2015.2448951

---

## 📦 数据集内容

### 可用的77个YCB对象

数据集包含77个日常物体，分为以下类别：

#### 食品类 (Food Items)
- 001_chips_can (薯片罐)
- 002_master_chef_can (厨师罐头)
- 003_cracker_box (饼干盒)
- 004_sugar_box (糖盒)
- 005_tomato_soup_can (番茄汤罐)
- 006_mustard_bottle (芥末瓶)
- 007_tuna_fish_can (金枪鱼罐)
- 008_pudding_box (布丁盒)
- 009_gelatin_box (果冻盒)
- 010_potted_meat_can (肉罐头)
- 011_banana (香蕉)
- 012_strawberry (草莓)
- 013_apple (苹果)
- 014_lemon (柠檬)
- 015_peach (桃子)
- 016_pear (梨)
- 017_orange (橙子)
- 018_plum (李子)

#### 厨房用品 (Kitchen Items)
- 021_bleach_cleanser (漂白清洁剂)
- 022_windex_bottle (玻璃清洁剂)
- 024_bowl (碗)
- 025_mug (杯子)
- 026_sponge (海绵)
- 029_plate (盘子)
- 030_fork (叉子)
- 031_spoon (勺子)
- 032_knife (刀)
- 033_spatula (铲子)

#### 工具类 (Tools)
- 035_power_drill (电钻)
- 036_wood_block (木块)
- 037_scissors (剪刀)
- 038_padlock (挂锁)
- 039_key (钥匙)
- 027_skillet (平底锅)
- 028_skillet_lid (平底锅盖)

### 数据格式

每个对象提供：
- **Processed Data** (.tgz): 处理后的网格模型
- **Raw RGB** (.tgz): 原始RGB图像 (600张高分辨率)
- **Raw RGBD** (.tgz): 原始RGBD图像 (600张)
- **16k/64k/512k Laser Scan**: 不同分辨率的激光扫描数据

---

## 🚀 快速开始

### 步骤1: 下载YCB数据集

我们提供了自动下载脚本：

```bash
cd /home/wujiahao/Neuro-Symbolic\ Task\ Planning\ for\ Tabletop\ Manipulation\ under\ Perceptual\ Uncertainty

# 创建YCB数据目录
mkdir -p ycb_objects

# 下载常用对象（推荐先下载这些）
python3 scripts/download_ycb_objects.py --objects \
    002_master_chef_can \
    003_cracker_box \
    004_sugar_box \
    005_tomato_soup_can \
    006_mustard_bottle \
    009_gelatin_box \
    024_bowl \
    025_mug \
    --output_dir ycb_objects
```

### 步骤2: 验证下载

```bash
# 检查下载的对象
ls -lh ycb_objects/

# 应该看到类似输出：
# ycb_objects/
#   002_master_chef_can/
#     textured.obj
#     textured.mtl
#     texture_map.png
#   003_cracker_box/
#     ...
```

### 步骤3: 运行YCB实验

```bash
# 使用YCB对象运行实验
python3 experiments/run_ycb_experiments.py \
    --scenario simple_stack \
    --num_trials 30 \
    --use_ycb_objects
```

---

## 📝 推荐的实验对象组合

### 组合1: 基础堆叠实验 (6个对象)
适合测试基本的堆叠和操作能力

```python
BASIC_STACK_OBJECTS = [
    "002_master_chef_can",      # 圆柱形罐头
    "003_cracker_box",          # 长方体盒子
    "004_sugar_box",            # 长方体盒子
    "005_tomato_soup_can",      # 圆柱形罐头
    "009_gelatin_box",          # 小盒子
    "024_bowl"                  # 碗（作为容器）
]
```

### 组合2: 复杂操作实验 (8个对象)
包含不同形状和大小的物体

```python
COMPLEX_MANIPULATION_OBJECTS = [
    "002_master_chef_can",      # 大罐头
    "003_cracker_box",          # 大盒子
    "006_mustard_bottle",       # 瓶子（有把手）
    "009_gelatin_box",          # 小盒子
    "011_banana",               # 不规则形状（香蕉）
    "024_bowl",                 # 碗
    "025_mug",                  # 杯子（有把手）
    "037_scissors"              # 工具（复杂形状）
]
```

### 组合3: 多样性测试 (10个对象)
测试系统对不同类型物体的泛化能力

```python
DIVERSITY_TEST_OBJECTS = [
    "002_master_chef_can",      # 金属罐头
    "003_cracker_box",          # 纸盒
    "006_mustard_bottle",       # 塑料瓶
    "011_banana",               # 水果（不规则）
    "013_apple",                # 水果（球形）
    "024_bowl",                 # 陶瓷碗
    "025_mug",                  # 陶瓷杯
    "026_sponge",               # 软质材料
    "035_power_drill",          # 工具（复杂）
    "037_scissors"              # 工具（对称）
]
```

---

## 🔧 代码集成

### 修改数据生成器

我们已经在 `data/enhanced_data_generator.py` 中实现了YCB对象加载接口。现在需要完善它：

```python
def load_ycb_object(self, object_name: str) -> Optional[int]:
    """
    加载YCB对象
    
    Args:
        object_name: YCB对象名称（如 "002_master_chef_can"）
    
    Returns:
        对象ID或None
    """
    ycb_base_path = "ycb_objects"
    
    # 尝试加载textured.obj（首选）
    obj_path = os.path.join(ycb_base_path, object_name, "textured.obj")
    
    if os.path.exists(obj_path):
        # 使用PyBullet加载OBJ文件
        # 注意：需要先转换为URDF或直接使用createMultiBody
        visual_shape_id = p.createVisualShape(
            shapeType=p.GEOM_MESH,
            fileName=obj_path,
            meshScale=[1, 1, 1]
        )
        
        collision_shape_id = p.createCollisionShape(
            shapeType=p.GEOM_MESH,
            fileName=obj_path,
            meshScale=[1, 1, 1]
        )
        
        obj_id = p.createMultiBody(
            baseMass=0.1,
            baseVisualShapeIndex=visual_shape_id,
            baseCollisionShapeIndex=collision_shape_id,
            basePosition=[0, 0, 0.5]
        )
        
        return obj_id
    
    return None
```

### 创建YCB实验脚本

创建 `experiments/run_ycb_experiments.py`：

```python
#!/usr/bin/env python3
"""
使用YCB对象运行实验
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from experiments.enhanced_experiments import EnhancedExperimentRunner
from data.enhanced_data_generator import EnhancedDataGenerator

# 定义YCB对象组合
YCB_OBJECT_SETS = {
    'basic_stack': [
        "002_master_chef_can",
        "003_cracker_box",
        "004_sugar_box",
        "005_tomato_soup_can",
        "009_gelatin_box",
        "024_bowl"
    ],
    'complex_manipulation': [
        "002_master_chef_can",
        "003_cracker_box",
        "006_mustard_bottle",
        "009_gelatin_box",
        "011_banana",
        "024_bowl",
        "025_mug",
        "037_scissors"
    ],
    'diversity_test': [
        "002_master_chef_can",
        "003_cracker_box",
        "006_mustard_bottle",
        "011_banana",
        "013_apple",
        "024_bowl",
        "025_mug",
        "026_sponge",
        "035_power_drill",
        "037_scissors"
    ]
}

def run_ycb_experiments(object_set: str = 'basic_stack',
                       num_trials: int = 30):
    """
    运行YCB对象实验
    
    Args:
        object_set: 对象集合名称
        num_trials: 试验次数
    """
    print(f"\n{'='*60}")
    print(f"Running YCB Experiments: {object_set}")
    print(f"{'='*60}\n")
    
    # 获取对象列表
    objects = YCB_OBJECT_SETS.get(object_set, YCB_OBJECT_SETS['basic_stack'])
    
    print(f"Using {len(objects)} YCB objects:")
    for obj in objects:
        print(f"  - {obj}")
    
    # 创建实验运行器
    runner = EnhancedExperimentRunner(use_ycb_objects=True)
    
    # 运行实验
    results = runner.run_scenario_with_ycb(
        scenario_name='simple_stack',
        ycb_objects=objects,
        num_trials=num_trials
    )
    
    # 保存结果
    output_file = f"results/ycb_experiments_{object_set}.json"
    runner.save_results(results, output_file)
    
    print(f"\n✓ Results saved to: {output_file}")
    
    return results

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Run YCB experiments')
    parser.add_argument('--object_set', type=str, default='basic_stack',
                       choices=['basic_stack', 'complex_manipulation', 'diversity_test'],
                       help='YCB object set to use')
    parser.add_argument('--num_trials', type=int, default=30,
                       help='Number of trials per scenario')
    
    args = parser.parse_args()
    
    run_ycb_experiments(
        object_set=args.object_set,
        num_trials=args.num_trials
    )
```

---

## 📊 实验计划

### 阶段1: 基础验证（1-2天）

1. **下载基础对象集** (6个对象)
   ```bash
   python3 scripts/download_ycb_objects.py --objects \
       002_master_chef_can 003_cracker_box 004_sugar_box \
       005_tomato_soup_can 009_gelatin_box 024_bowl
   ```

2. **运行简单堆叠实验** (30次试验)
   ```bash
   python3 experiments/run_ycb_experiments.py \
       --object_set basic_stack \
       --num_trials 30
   ```

3. **验证结果**
   - 检查成功率
   - 对比合成数据结果
   - 分析失败案例

### 阶段2: 扩展实验（2-3天）

1. **下载完整对象集** (10个对象)
   ```bash
   python3 scripts/download_ycb_objects.py --objects \
       002_master_chef_can 003_cracker_box 006_mustard_bottle \
       011_banana 013_apple 024_bowl 025_mug 026_sponge \
       035_power_drill 037_scissors
   ```

2. **运行多样性测试** (50次试验)
   ```bash
   python3 experiments/run_ycb_experiments.py \
       --object_set diversity_test \
       --num_trials 50
   ```

3. **对比分析**
   - YCB vs 合成数据
   - 不同对象类型的性能
   - 泛化能力评估

### 阶段3: 论文集成（1天）

1. **生成实验图表**
2. **撰写YCB实验章节**
3. **添加到论文中**

---

## 📈 预期结果

### 实验指标

1. **成功率**: 使用YCB对象的任务完成率
2. **对比分析**: YCB vs 合成数据的性能差异
3. **泛化能力**: 不同YCB对象类型的性能
4. **失败案例**: YCB对象特有的挑战

### 论文贡献

- ✅ 使用标准基准数据集（YCB）
- ✅ 增强实验可复现性
- ✅ 提升论文质量和可信度
- ✅ 便于与其他工作对比

---

## 🔍 常见问题

### Q1: 下载速度慢怎么办？
**A**: 每个对象的Processed Data约50-200MB，建议：
- 先下载基础对象集（6个对象）
- 使用多线程下载
- 考虑使用镜像站点

### Q2: 如何选择合适的对象？
**A**: 建议选择：
- **多样性**: 不同形状（圆柱、长方体、不规则）
- **可操作性**: 适合机器人抓取的尺寸
- **代表性**: 常见的日常物体

### Q3: YCB对象在PyBullet中如何加载？
**A**: 
- 优先使用 `textured.obj` 文件
- 需要创建视觉和碰撞形状
- 设置合适的质量和摩擦系数

### Q4: 实验结果如何对比？
**A**: 
- 使用相同的场景和评估指标
- 对比YCB vs 合成数据的性能
- 分析不同对象类型的影响

---

## 📚 参考文献

```bibtex
@article{calli2015benchmarking,
  title={Benchmarking in manipulation research: Using the yale-cmu-berkeley object and model set},
  author={Calli, Berk and Walsman, Aaron and Singh, Arjun and Srinivasa, Siddhartha and Abbeel, Pieter and Dollar, Aaron M},
  journal={IEEE Robotics \& Automation Magazine},
  volume={22},
  number={3},
  pages={36--52},
  year={2015},
  publisher={IEEE}
}
```

---

## ✅ 检查清单

- [ ] 下载YCB对象（至少6个）
- [ ] 验证对象文件完整性
- [ ] 修改数据生成器以支持YCB
- [ ] 创建YCB实验脚本
- [ ] 运行基础实验（30次）
- [ ] 分析实验结果
- [ ] 对比合成数据结果
- [ ] 生成实验图表
- [ ] 撰写论文章节
- [ ] 添加到论文中

---

## 🎯 下一步行动

1. **立即开始**: 运行下载脚本获取基础对象集
2. **验证集成**: 测试YCB对象加载功能
3. **运行实验**: 执行30次基础堆叠实验
4. **分析结果**: 对比YCB vs 合成数据
5. **撰写论文**: 添加YCB实验章节

**预计完成时间**: 3-5天

