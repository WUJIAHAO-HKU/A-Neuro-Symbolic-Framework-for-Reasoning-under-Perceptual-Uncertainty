#!/usr/bin/env python3
"""
测试安装是否成功
"""

import sys

def test_import(module_name, display_name=None):
    """测试模块导入"""
    if display_name is None:
        display_name = module_name
    try:
        __import__(module_name)
        print(f"✓ {display_name} 导入成功")
        return True
    except ImportError as e:
        print(f"✗ {display_name} 导入失败: {e}")
        return False

def main():
    print("=" * 50)
    print("测试项目依赖安装")
    print("=" * 50)
    print()
    
    results = []
    
    # 核心库
    print("核心库测试:")
    results.append(test_import("torch", "PyTorch"))
    results.append(test_import("torchvision", "TorchVision"))
    results.append(test_import("numpy", "NumPy"))
    results.append(test_import("cv2", "OpenCV"))
    print()
    
    # 物理模拟
    print("物理模拟库测试:")
    results.append(test_import("pybullet", "PyBullet"))
    print()
    
    # 规划器
    print("规划器库测试:")
    results.append(test_import("pddlpy", "PDDLpy"))
    print()
    
    # 数据处理
    print("数据处理库测试:")
    results.append(test_import("scipy", "SciPy"))
    results.append(test_import("matplotlib", "Matplotlib"))
    results.append(test_import("seaborn", "Seaborn"))
    print()
    
    # 工具库
    print("工具库测试:")
    results.append(test_import("tqdm", "tqdm"))
    results.append(test_import("yaml", "PyYAML"))
    results.append(test_import("tensorboard", "TensorBoard"))
    print()
    
    # 项目模块
    print("项目模块测试:")
    try:
        from environment.tabletop_env import TabletopEnvironment
        print("✓ 环境模块导入成功")
        results.append(True)
    except Exception as e:
        print(f"✗ 环境模块导入失败: {e}")
        results.append(False)
    
    try:
        from models.neuro_symbolic_translator import NeuroSymbolicTranslator
        print("✓ 模型模块导入成功")
        results.append(True)
    except Exception as e:
        print(f"✗ 模型模块导入失败: {e}")
        results.append(False)
    
    try:
        from planning.pddl_planner import PDDLPlanner
        print("✓ 规划模块导入成功")
        results.append(True)
    except Exception as e:
        print(f"✗ 规划模块导入失败: {e}")
        results.append(False)
    
    print()
    print("=" * 50)
    
    # 统计结果
    success_count = sum(results)
    total_count = len(results)
    success_rate = success_count / total_count * 100
    
    print(f"测试结果: {success_count}/{total_count} ({success_rate:.1f}%)")
    print()
    
    if success_count == total_count:
        print("🎉 所有测试通过！环境配置成功！")
        print()
        print("下一步:")
        print("  1. 生成测试数据: python scripts/generate_data.py --num_samples 100")
        print("  2. 查看快速开始: cat QUICKSTART.md")
        return 0
    else:
        print("⚠️  部分测试失败，请检查失败的模块")
        return 1

if __name__ == "__main__":
    sys.exit(main())

