#!/usr/bin/env python3
"""
快速测试所有baseline方法是否能正常初始化和运行
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def test_imports():
    """测试所有模块是否能正常导入"""
    print("=" * 80)
    print("测试模块导入")
    print("=" * 80)
    
    try:
        from baselines.pomdp_solvers import DESPOTSolver, POMCPSolver, QMDPNetSolver
        print("✓ POMDP求解器模块导入成功")
    except Exception as e:
        print(f"✗ POMDP求解器模块导入失败: {e}")
        return False
    
    try:
        from baselines.rl_methods import SACAgent, PPOAgent
        print("✓ RL方法模块导入成功")
    except Exception as e:
        print(f"✗ RL方法模块导入失败: {e}")
        return False
    
    try:
        from baselines.advanced_neuro_symbolic import LTNSolver, SymbolicPlannerDL, DifferentiableForwardChaining
        print("✓ 先进神经符号方法模块导入成功")
    except Exception as e:
        print(f"✗ 先进神经符号方法模块导入失败: {e}")
        return False
    
    try:
        from baselines.other_neuro_symbolic import NS_CLBaseline, NeuralSymbolicVQABaseline
        print("✓ 其他神经符号方法模块导入成功")
    except Exception as e:
        print(f"✗ 其他神经符号方法模块导入失败: {e}")
        return False
    
    try:
        from baselines.neural_end_to_end import NeuralEndToEndBaseline
        print("✓ 端到端神经网络模块导入成功")
    except Exception as e:
        print(f"✗ 端到端神经网络模块导入失败: {e}")
        return False
    
    try:
        from experiments.comprehensive_comparison import ComprehensiveComparison
        print("✓ 综合对比实验模块导入成功")
    except Exception as e:
        print(f"✗ 综合对比实验模块导入失败: {e}")
        return False
    
    try:
        from utils.symbol_utils import symbols_to_pddl, filter_contradictions
        print("✓ 符号工具模块导入成功")
    except Exception as e:
        print(f"✗ 符号工具模块导入失败: {e}")
        return False
    
    return True


def test_initialization():
    """测试所有方法是否能正常初始化"""
    print("\n" + "=" * 80)
    print("测试方法初始化")
    print("=" * 80)
    
    from baselines.pomdp_solvers import DESPOTSolver, POMCPSolver, QMDPNetSolver
    from baselines.rl_methods import SACAgent, PPOAgent
    from baselines.advanced_neuro_symbolic import LTNSolver, SymbolicPlannerDL, DifferentiableForwardChaining
    from baselines.other_neuro_symbolic import NS_CLBaseline, NeuralSymbolicVQABaseline
    from baselines.neural_end_to_end import NeuralEndToEndBaseline
    
    methods = [
        ("DESPOT", lambda: DESPOTSolver(num_scenarios=10)),
        ("POMCP", lambda: POMCPSolver(num_simulations=100)),
        ("QMDP-Net", lambda: QMDPNetSolver()),
        ("SAC", lambda: SACAgent(use_visual=True)),
        ("PPO", lambda: PPOAgent(use_visual=True)),
        ("LTN", lambda: LTNSolver()),
        ("Symbolic+DL", lambda: SymbolicPlannerDL()),
        ("DFC", lambda: DifferentiableForwardChaining()),
        ("NS-CL", lambda: NS_CLBaseline()),
        ("NS-VQA", lambda: NeuralSymbolicVQABaseline()),
        ("End-to-End", lambda: NeuralEndToEndBaseline()),
    ]
    
    success_count = 0
    for name, init_func in methods:
        try:
            method = init_func()
            print(f"✓ {name} 初始化成功")
            success_count += 1
        except Exception as e:
            print(f"✗ {name} 初始化失败: {e}")
    
    print(f"\n成功初始化: {success_count}/{len(methods)}")
    return success_count == len(methods)


def test_basic_functionality():
    """测试基本功能"""
    print("\n" + "=" * 80)
    print("测试基本功能")
    print("=" * 80)
    
    import numpy as np
    from baselines.pomdp_solvers import DESPOTSolver
    from utils.symbol_utils import symbols_to_pddl, filter_contradictions
    
    # 测试符号工具
    try:
        symbols = {
            'On(obj_0,obj_1)': 0.9,
            'Clear(obj_2)': 0.8,
            'LeftOf(obj_0,obj_2)': 0.6,
        }
        certain, uncertain = symbols_to_pddl(symbols, confidence_threshold=0.7)
        filtered = filter_contradictions(symbols)
        print("✓ 符号工具函数正常工作")
    except Exception as e:
        print(f"✗ 符号工具函数失败: {e}")
        return False
    
    # 测试DESPOT基本功能
    try:
        solver = DESPOTSolver(num_scenarios=5)
        dummy_image = np.random.rand(224, 224, 3).astype(np.float32)
        belief = solver.get_belief_from_observation(dummy_image)
        print("✓ DESPOT基本功能正常")
    except Exception as e:
        print(f"✗ DESPOT基本功能失败: {e}")
        return False
    
    return True


def main():
    """主测试函数"""
    print("\n" + "=" * 80)
    print("Baseline方法快速测试")
    print("=" * 80 + "\n")
    
    # 测试导入
    if not test_imports():
        print("\n❌ 模块导入测试失败")
        return False
    
    # 测试初始化
    if not test_initialization():
        print("\n❌ 方法初始化测试失败")
        return False
    
    # 测试基本功能
    if not test_basic_functionality():
        print("\n❌ 基本功能测试失败")
        return False
    
    print("\n" + "=" * 80)
    print("✅ 所有测试通过!")
    print("=" * 80)
    print("\n可以运行完整的对比实验:")
    print("  ./scripts/run_comprehensive_comparison.sh")
    print("或:")
    print("  python experiments/comprehensive_comparison.py")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

