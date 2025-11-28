"""
实验评估脚本
运行各种场景的实验并生成结果
"""

import os
import sys
import json
import numpy as np
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from environment.tabletop_env import TabletopEnvironment
from core.neuro_symbolic_planner import NeuroSymbolicPlanner


# 实验场景定义
EXPERIMENT_SCENARIOS = {
    'simple_stack': {
        'name': 'Simple Stack',
        'difficulty': 'easy',
        'num_objects': 3,
        'goal': ['On(obj_0,obj_1)']
    },
    'complex_stack': {
        'name': 'Complex Stack',
        'difficulty': 'hard',
        'num_objects': 5,
        'goal': ['On(obj_0,obj_1)', 'On(obj_2,obj_3)']
    },
    'tower_stack': {
        'name': 'Tower Stack',
        'difficulty': 'hard',
        'num_objects': 4,
        'goal': ['On(obj_0,obj_1)', 'On(obj_1,obj_2)', 'On(obj_2,obj_3)']
    },
    'arrangement': {
        'name': 'Linear Arrangement',
        'difficulty': 'medium',
        'num_objects': 4,
        'goal': ['LeftOf(obj_0,obj_1)', 'LeftOf(obj_1,obj_2)', 'LeftOf(obj_2,obj_3)']
    },
    'multi_object_manipulation': {
        'name': 'Multi-Object Manipulation',
        'difficulty': 'hard',
        'num_objects': 5,
        'goal': ['On(obj_0,obj_1)', 'On(obj_2,obj_3)', 'LeftOf(obj_0,obj_2)']
    },
    'spatial_organization': {
        'name': 'Spatial Organization',
        'difficulty': 'medium',
        'num_objects': 5,
        'goal': ['CloseTo(obj_0,obj_1)', 'CloseTo(obj_2,obj_3)', 'LeftOf(obj_0,obj_2)']
    }
}


def run_baseline_perfect_perception(env, goal_description, num_trials=10):
    """
    基线方法：完美感知（直接从模拟器获取真实状态）
    """
    from planning.pddl_planner import PDDLPlanner
    from utils.symbol_utils import symbols_to_pddl
    
    planner = PDDLPlanner()
    object_names = [f"obj_{i}" for i in range(5)]
    
    results = {
        'success_rate': 0.0,
        'avg_steps': 0.0,
        'trials': []
    }
    
    successes = 0
    total_steps = 0
    
    for trial in range(num_trials):
        env.randomize_scene(num_objects=len(object_names), object_names=object_names)
        
        # 获取真实状态
        true_symbols = env.compute_true_symbols()
        
        # 转换为确定符号（完美感知，所有符号都是确定的）
        certain_symbols = [(pred, bool(val)) for pred, val in true_symbols.items() if val > 0.5]
        
        # 规划
        plan = planner.plan(certain_symbols, goal_description, object_names)
        
        if plan:
            successes += 1
            total_steps += len(plan)
            results['trials'].append({'success': True, 'num_steps': len(plan)})
        else:
            results['trials'].append({'success': False, 'num_steps': 0})
    
    results['success_rate'] = successes / num_trials
    results['avg_steps'] = total_steps / num_trials
    
    return results


def run_experiment(scenario_name: str, model_path: str = "checkpoints/best_model.pth",
                  num_trials: int = 10, gui: bool = False):
    """
    运行单个实验场景
    
    Args:
        scenario_name: 场景名称
        model_path: 模型路径
        num_trials: 试验次数
        gui: 是否显示GUI
    """
    if scenario_name not in EXPERIMENT_SCENARIOS:
        print(f"未知场景: {scenario_name}")
        print(f"可用场景: {list(EXPERIMENT_SCENARIOS.keys())}")
        return
    
    scenario = EXPERIMENT_SCENARIOS[scenario_name]
    print(f"\n运行实验: {scenario['name']}")
    print(f"  难度: {scenario['difficulty']}")
    print(f"  物体数: {scenario['num_objects']}")
    print(f"  目标: {scenario['goal']}")
    
    # 初始化环境
    env = TabletopEnvironment(gui=gui)
    
    # 初始化规划器
    planner = NeuroSymbolicPlanner(
        model_path=model_path,
        confidence_threshold=0.7,
        enable_info_gathering=True,
        max_retries=3
    )
    planner.object_names = [f"obj_{i}" for i in range(scenario['num_objects'])]
    
    # 运行我们的方法
    print("\n运行神经符号方法...")
    our_results = planner.evaluate_scenario(env, scenario['goal'], num_trials=num_trials)
    
    # 运行基线方法（完美感知）
    print("\n运行基线方法（完美感知）...")
    baseline_results = run_baseline_perfect_perception(env, scenario['goal'], num_trials=num_trials)
    
    # 打印结果
    print("\n" + "="*50)
    print("实验结果")
    print("="*50)
    print(f"\n神经符号方法:")
    print(f"  成功率: {our_results['success_rate']:.2%}")
    print(f"  平均步骤: {our_results['avg_steps']:.2f}")
    print(f"  平均信息收集动作: {our_results['avg_info_actions']:.2f}")
    
    print(f"\n基线方法（完美感知）:")
    print(f"  成功率: {baseline_results['success_rate']:.2%}")
    print(f"  平均步骤: {baseline_results['avg_steps']:.2f}")
    
    # 保存结果
    results = {
        'scenario': scenario,
        'our_method': our_results,
        'baseline': baseline_results,
        'timestamp': datetime.now().isoformat()
    }
    
    results_dir = "experiments/results"
    os.makedirs(results_dir, exist_ok=True)
    results_path = os.path.join(results_dir, f"{scenario_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    
    with open(results_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n结果已保存到: {results_path}")
    
    env.close()
    
    return results


def run_all_experiments(model_path: str = "checkpoints/best_model.pth",
                        num_trials: int = 10, gui: bool = False):
    """运行所有实验场景"""
    all_results = {}
    
    for scenario_name in EXPERIMENT_SCENARIOS.keys():
        results = run_experiment(scenario_name, model_path, num_trials, gui)
        all_results[scenario_name] = results
    
    # 生成汇总报告
    print("\n" + "="*50)
    print("实验汇总")
    print("="*50)
    
    for scenario_name, results in all_results.items():
        scenario = EXPERIMENT_SCENARIOS[scenario_name]
        print(f"\n{scenario['name']}:")
        print(f"  我们的方法 - 成功率: {results['our_method']['success_rate']:.2%}, "
              f"平均步骤: {results['our_method']['avg_steps']:.2f}")
        print(f"  基线方法 - 成功率: {results['baseline']['success_rate']:.2%}, "
              f"平均步骤: {results['baseline']['avg_steps']:.2f}")
    
    return all_results


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="运行实验")
    parser.add_argument("--scenario", type=str, default=None,
                       help="场景名称（如果为None则运行所有场景）")
    parser.add_argument("--model_path", type=str, default="checkpoints/best_model.pth",
                       help="模型路径")
    parser.add_argument("--num_trials", type=int, default=10,
                       help="每个场景的试验次数")
    parser.add_argument("--gui", action="store_true",
                       help="显示GUI")
    
    args = parser.parse_args()
    
    if args.scenario:
        run_experiment(args.scenario, args.model_path, args.num_trials, args.gui)
    else:
        run_all_experiments(args.model_path, args.num_trials, args.gui)

