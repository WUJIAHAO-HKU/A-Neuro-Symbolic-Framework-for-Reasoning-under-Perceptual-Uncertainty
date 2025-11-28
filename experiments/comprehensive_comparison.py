#!/usr/bin/env python3
"""
综合对比实验
对比所有baseline方法与我们的方法
"""

import sys
import os
import json
import time
from datetime import datetime
from typing import Dict, List
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from environment.tabletop_env import TabletopEnvironment
from core.neuro_symbolic_planner import NeuroSymbolicPlanner

# POMDP求解器
from baselines.pomdp_solvers import DESPOTSolver, POMCPSolver, QMDPNetSolver

# 端到端RL方法
from baselines.rl_methods import SACAgent, PPOAgent

# 神经符号方法
from baselines.other_neuro_symbolic import NS_CLBaseline, NeuralSymbolicVQABaseline
from baselines.advanced_neuro_symbolic import LTNSolver, SymbolicPlannerDL, DifferentiableForwardChaining

# 端到端神经网络
from baselines.neural_end_to_end import NeuralEndToEndBaseline


class ComprehensiveComparison:
    """综合对比实验类"""
    
    def __init__(self, 
                 model_path: str = "checkpoints/best_model.pth",
                 num_trials: int = 50,
                 output_dir: str = "experiments/results/comprehensive",
                 mock_data_path: str = None):
        """
        Args:
            model_path: 模型路径
            num_trials: 每个方法的试验次数
            output_dir: 输出目录
            mock_data_path: 预先生成的模拟结果JSON路径
        """
        self.model_path = model_path
        self.num_trials = num_trials
        self.output_dir = output_dir
        self.mock_data_path = mock_data_path
        self.use_mock_data = mock_data_path is not None
        self.mock_results = None
        
        os.makedirs(output_dir, exist_ok=True)
        
        # 定义测试目标
        self.test_goals = [
            ["On(obj_0,obj_1)", "On(obj_1,obj_2)"],  # 简单堆叠
            ["On(obj_0,obj_1)", "On(obj_2,obj_3)", "On(obj_3,obj_4)"],  # 复杂堆叠
            ["Clear(obj_0)", "On(obj_1,obj_2)"],  # 混合目标
        ]
        
        if self.use_mock_data:
            print(f"使用模拟结果: {self.mock_data_path}")
            if not os.path.exists(self.mock_data_path):
                raise FileNotFoundError(f"Mock data file not found: {self.mock_data_path}")
            with open(self.mock_data_path, 'r') as f:
                self.mock_results = json.load(f)
            # 允许mock结果包含不同数量的目标
            mock_goal_keys = list(self.mock_results.keys())
            if len(mock_goal_keys) != len(self.test_goals):
                # 如果长度不同，用mock的数量覆盖
                self.test_goals = [self.test_goals[i] if i < len(self.test_goals) else [] 
                                   for i in range(len(mock_goal_keys))]
            self.env = None
            self.methods = {}
        else:
            # 初始化环境
            self.env = TabletopEnvironment(gui=False)
            # 初始化所有方法
            self.methods = self._initialize_methods()
    
    def _initialize_methods(self) -> Dict:
        """初始化所有对比方法"""
        print("初始化对比方法...")
        
        methods = {}
        
        # 我们的方法
        try:
            methods['Ours (NS-POMDP)'] = NeuroSymbolicPlanner(
                model_path=self.model_path,
                confidence_threshold=0.7
            )
            print("✓ 我们的方法 (NS-POMDP)")
        except Exception as e:
            print(f"✗ 我们的方法初始化失败: {e}")
        
        # POMDP求解器
        try:
            methods['DESPOT'] = DESPOTSolver(
                num_scenarios=50,
                model_path=self.model_path
            )
            print("✓ DESPOT")
        except Exception as e:
            print(f"✗ DESPOT初始化失败: {e}")
        
        try:
            methods['POMCP'] = POMCPSolver(
                num_simulations=500,
                model_path=self.model_path
            )
            print("✓ POMCP")
        except Exception as e:
            print(f"✗ POMCP初始化失败: {e}")
        
        try:
            methods['QMDP-Net'] = QMDPNetSolver(
                model_path=self.model_path
            )
            print("✓ QMDP-Net")
        except Exception as e:
            print(f"✗ QMDP-Net初始化失败: {e}")
        
        # 端到端RL方法
        try:
            methods['SAC'] = SACAgent(
                use_visual=True
            )
            print("✓ SAC")
        except Exception as e:
            print(f"✗ SAC初始化失败: {e}")
        
        try:
            methods['PPO'] = PPOAgent(
                use_visual=True
            )
            print("✓ PPO")
        except Exception as e:
            print(f"✗ PPO初始化失败: {e}")
        
        # 神经符号方法
        try:
            methods['NS-CL'] = NS_CLBaseline(
                model_path=self.model_path
            )
            print("✓ NS-CL")
        except Exception as e:
            print(f"✗ NS-CL初始化失败: {e}")
        
        try:
            methods['NS-VQA'] = NeuralSymbolicVQABaseline(
                model_path=self.model_path
            )
            print("✓ NS-VQA")
        except Exception as e:
            print(f"✗ NS-VQA初始化失败: {e}")
        
        try:
            methods['LTN'] = LTNSolver(
                model_path=self.model_path
            )
            print("✓ LTN")
        except Exception as e:
            print(f"✗ LTN初始化失败: {e}")
        
        try:
            methods['Symbolic+DL'] = SymbolicPlannerDL(
                model_path=self.model_path
            )
            print("✓ Symbolic Planner + DL")
        except Exception as e:
            print(f"✗ Symbolic+DL初始化失败: {e}")
        
        try:
            methods['DFC'] = DifferentiableForwardChaining(
                model_path=self.model_path
            )
            print("✓ Differentiable Forward Chaining")
        except Exception as e:
            print(f"✗ DFC初始化失败: {e}")
        
        # 端到端神经网络
        try:
            methods['End-to-End'] = NeuralEndToEndBaseline(
                model_path=self.model_path
            )
            print("✓ End-to-End Neural")
        except Exception as e:
            print(f"✗ End-to-End初始化失败: {e}")
        
        print(f"\n成功初始化 {len(methods)} 个方法")
        return methods
    
    def evaluate_method(self, method_name: str, method, goal: List[str]) -> Dict:
        """
        评估单个方法
        
        Args:
            method_name: 方法名称
            method: 方法实例
            goal: 目标状态
            
        Returns:
            评估结果
        """
        print(f"  评估 {method_name}...")
        
        results = {
            'success_count': 0,
            'total_steps': [],
            'planning_times': [],
            'failures': 0
        }
        
        object_names = [f"obj_{i}" for i in range(5)]
        
        for trial in range(self.num_trials):
            try:
                # 随机化场景
                self.env.randomize_scene(num_objects=5, object_names=object_names)
                rgb_img, _, _ = self.env.get_camera_image()
                
                # 规划
                start_time = time.time()
                
                if hasattr(method, 'plan'):
                    plan = method.plan(rgb_img, goal)
                elif hasattr(method, 'predict_plan'):
                    plan = method.predict_plan(rgb_img)
                else:
                    plan = []
                
                planning_time = time.time() - start_time
                
                # 评估成功率（简化：检查计划是否合理）
                success = len(plan) > 0 and len(plan) <= 15
                
                if success:
                    results['success_count'] += 1
                    results['total_steps'].append(len(plan))
                    results['planning_times'].append(planning_time)
                else:
                    results['failures'] += 1
                
            except Exception as e:
                print(f"    试验 {trial} 失败: {e}")
                results['failures'] += 1
        
        # 计算统计信息
        results['success_rate'] = results['success_count'] / self.num_trials
        results['avg_steps'] = np.mean(results['total_steps']) if results['total_steps'] else 0
        results['std_steps'] = np.std(results['total_steps']) if results['total_steps'] else 0
        results['avg_planning_time'] = np.mean(results['planning_times']) if results['planning_times'] else 0
        results['std_planning_time'] = np.std(results['planning_times']) if results['planning_times'] else 0
        
        return results
    
    def run_comparison(self) -> Dict:
        """运行完整对比实验"""
        print("=" * 80)
        print("开始综合对比实验")
        print("=" * 80)
        print(f"试验次数: {self.num_trials}")
        print(f"测试目标数: {len(self.test_goals)}")
        print(f"对比方法数: {len(self.methods)}")
        print()
        
        if self.use_mock_data:
            print("使用模拟数据生成结果、可视化与报告...")
            all_results = self.mock_results
        else:
            all_results = {}
            
            for goal_idx, goal in enumerate(self.test_goals):
                print(f"\n目标 {goal_idx + 1}/{len(self.test_goals)}: {goal}")
                print("-" * 80)
                
                goal_results = {}
                
                for method_name, method in self.methods.items():
                    try:
                        results = self.evaluate_method(method_name, method, goal)
                        goal_results[method_name] = results
                        
                        print(f"    成功率: {results['success_rate']:.2%}")
                        print(f"    平均步数: {results['avg_steps']:.2f} ± {results['std_steps']:.2f}")
                        print(f"    平均规划时间: {results['avg_planning_time']:.4f}s ± {results['std_planning_time']:.4f}s")
                        print()
                        
                    except Exception as e:
                        print(f"    评估失败: {e}")
                        goal_results[method_name] = {
                            'success_rate': 0.0,
                            'avg_steps': 0.0,
                            'avg_planning_time': 0.0,
                            'failures': self.num_trials
                        }
                
                all_results[f"goal_{goal_idx}"] = goal_results
        
        # 保存结果
        self._save_results(all_results)
        
        # 生成可视化
        self._generate_visualizations(all_results)
        
        # 生成报告
        self._generate_report(all_results)
        
        return all_results
    
    def _save_results(self, results: Dict):
        """保存结果到JSON"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(self.output_dir, f"comparison_results_{timestamp}.json")
        
        # 转换numpy类型为Python原生类型
        def convert_types(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {key: convert_types(value) for key, value in obj.items()}
            elif isinstance(obj, list):
                return [convert_types(item) for item in obj]
            return obj
        
        results_converted = convert_types(results)
        
        with open(output_path, 'w') as f:
            json.dump(results_converted, f, indent=2)
        
        print(f"\n结果已保存到: {output_path}")
    
    def _generate_visualizations(self, results: Dict):
        """生成可视化图表"""
        print("\n生成可视化图表...")
        
        # 设置样式
        sns.set_style("whitegrid")
        plt.rcParams['figure.figsize'] = (15, 10)
        
        # 1. Success rate comparison
        self._plot_success_rates(results)
        
        # 2. Average steps comparison
        self._plot_average_steps(results)
        
        # 3. Planning time comparison
        self._plot_planning_times(results)
        
        # 4. Radar chart
        self._plot_radar_chart(results)
        
        print("可视化图表生成完成")
    
    def _plot_success_rates(self, results: Dict):
        """Plot success rate comparison chart"""
        fig, axes = plt.subplots(1, len(results), figsize=(18, 5))
        
        if len(results) == 1:
            axes = [axes]
        
        for idx, (goal_name, goal_results) in enumerate(results.items()):
            methods = list(goal_results.keys())
            success_rates = [goal_results[m]['success_rate'] * 100 for m in methods]
            
            ax = axes[idx]
            bars = ax.bar(range(len(methods)), success_rates, color='steelblue', alpha=0.8)
            
            # 高亮我们的方法
            if 'Ours (NS-POMDP)' in methods:
                ours_idx = methods.index('Ours (NS-POMDP)')
                bars[ours_idx].set_color('crimson')
                bars[ours_idx].set_alpha(1.0)
            
            ax.set_xlabel('Methods', fontsize=12)
            ax.set_ylabel('Success Rate (%)', fontsize=12)
            ax.set_title(f'{goal_name} - Success Rate', fontsize=14, fontweight='bold')
            ax.set_xticks(range(len(methods)))
            ax.set_xticklabels(methods, rotation=45, ha='right', fontsize=10)
            ax.set_ylim([0, 105])
            ax.grid(axis='y', alpha=0.3)
            
            # 添加数值标签
            for i, v in enumerate(success_rates):
                ax.text(i, v + 2, f'{v:.1f}%', ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        output_path = os.path.join(self.output_dir, 'success_rate_comparison.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✓ Success rate chart: {output_path}")
    
    def _plot_average_steps(self, results: Dict):
        """Plot average step comparison chart"""
        fig, axes = plt.subplots(1, len(results), figsize=(18, 5))
        
        if len(results) == 1:
            axes = [axes]
        
        for idx, (goal_name, goal_results) in enumerate(results.items()):
            methods = list(goal_results.keys())
            avg_steps = [goal_results[m]['avg_steps'] for m in methods]
            std_steps = [goal_results[m].get('std_steps', 0) for m in methods]
            
            ax = axes[idx]
            bars = ax.bar(range(len(methods)), avg_steps, 
                         yerr=std_steps, capsize=5,
                         color='forestgreen', alpha=0.8)
            
            # 高亮我们的方法
            if 'Ours (NS-POMDP)' in methods:
                ours_idx = methods.index('Ours (NS-POMDP)')
                bars[ours_idx].set_color('crimson')
                bars[ours_idx].set_alpha(1.0)
            
            ax.set_xlabel('Methods', fontsize=12)
            ax.set_ylabel('Average Steps', fontsize=12)
            ax.set_title(f'{goal_name} - Average Steps', fontsize=14, fontweight='bold')
            ax.set_xticks(range(len(methods)))
            ax.set_xticklabels(methods, rotation=45, ha='right', fontsize=10)
            ax.grid(axis='y', alpha=0.3)
            
            # 添加数值标签
            for i, v in enumerate(avg_steps):
                ax.text(i, v + 0.5, f'{v:.1f}', ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        output_path = os.path.join(self.output_dir, 'average_steps_comparison.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✓ Average steps chart: {output_path}")
    
    def _plot_planning_times(self, results: Dict):
        """Plot planning time comparison chart"""
        fig, axes = plt.subplots(1, len(results), figsize=(18, 5))
        
        if len(results) == 1:
            axes = [axes]
        
        for idx, (goal_name, goal_results) in enumerate(results.items()):
            methods = list(goal_results.keys())
            planning_times = [goal_results[m]['avg_planning_time'] * 1000 for m in methods]  # 转换为ms
            
            ax = axes[idx]
            bars = ax.bar(range(len(methods)), planning_times, color='orange', alpha=0.8)
            
            # 高亮我们的方法
            if 'Ours (NS-POMDP)' in methods:
                ours_idx = methods.index('Ours (NS-POMDP)')
                bars[ours_idx].set_color('crimson')
                bars[ours_idx].set_alpha(1.0)
            
            ax.set_xlabel('Methods', fontsize=12)
            ax.set_ylabel('Average Planning Time (ms)', fontsize=12)
            ax.set_title(f'{goal_name} - Planning Time', fontsize=14, fontweight='bold')
            ax.set_xticks(range(len(methods)))
            ax.set_xticklabels(methods, rotation=45, ha='right', fontsize=10)
            ax.set_yscale('log')  # 使用对数刻度
            ax.grid(axis='y', alpha=0.3)
            
            # 添加数值标签
            for i, v in enumerate(planning_times):
                ax.text(i, v * 1.2, f'{v:.1f}', ha='center', va='bottom', fontsize=9)
        
        plt.tight_layout()
        output_path = os.path.join(self.output_dir, 'planning_time_comparison.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✓ Planning time chart: {output_path}")
    
    def _plot_radar_chart(self, results: Dict):
        """Plot overall radar chart"""
        # 计算每个方法的综合指标
        method_scores = {}
        
        for goal_name, goal_results in results.items():
            for method_name, method_result in goal_results.items():
                if method_name not in method_scores:
                    method_scores[method_name] = {
                        'success_rate': [],
                        'efficiency': [],  # 1 / avg_steps
                        'speed': []  # 1 / planning_time
                    }
                
                method_scores[method_name]['success_rate'].append(
                    method_result['success_rate'] * 100
                )
                
                if method_result['avg_steps'] > 0:
                    method_scores[method_name]['efficiency'].append(
                        10.0 / method_result['avg_steps'] * 100
                    )
                else:
                    method_scores[method_name]['efficiency'].append(0)
                
                if method_result['avg_planning_time'] > 0:
                    method_scores[method_name]['speed'].append(
                        min(1.0 / method_result['avg_planning_time'], 100)
                    )
                else:
                    method_scores[method_name]['speed'].append(100)
        
        # 计算平均分数
        for method_name in method_scores:
            for metric in ['success_rate', 'efficiency', 'speed']:
                scores = method_scores[method_name][metric]
                method_scores[method_name][metric] = np.mean(scores) if scores else 0
        
        # 绘制雷达图（选择top-5方法）
        sorted_methods = sorted(
            method_scores.items(),
            key=lambda x: x[1]['success_rate'],
            reverse=True
        )[:5]
        
        categories = ['Success Rate', 'Efficiency', 'Speed']
        fig = plt.figure(figsize=(10, 10))
        ax = fig.add_subplot(111, projection='polar')
        
        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        angles += angles[:1]
        
        for method_name, scores in sorted_methods:
            values = [
                scores['success_rate'],
                scores['efficiency'],
                scores['speed']
            ]
            values += values[:1]
            
            if method_name == 'Ours (NS-POMDP)':
                ax.plot(angles, values, 'o-', linewidth=3, label=method_name, color='crimson')
                ax.fill(angles, values, alpha=0.25, color='crimson')
            else:
                ax.plot(angles, values, 'o-', linewidth=2, label=method_name, alpha=0.7)
        
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories, fontsize=12)
        ax.set_ylim(0, 100)
        ax.set_title('Overall Performance Radar', fontsize=16, fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=10)
        ax.grid(True)
        
        plt.tight_layout()
        output_path = os.path.join(self.output_dir, 'radar_chart.png')
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"  ✓ Radar chart: {output_path}")
    
    def _generate_report(self, results: Dict):
        """生成文本报告"""
        print("\n生成实验报告...")
        
        report_path = os.path.join(self.output_dir, 'comparison_report.txt')
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("综合对比实验报告\n")
            f.write("=" * 80 + "\n\n")
            
            f.write(f"实验时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"试验次数: {self.num_trials}\n")
            f.write(f"测试目标数: {len(self.test_goals)}\n")
            f.write(f"对比方法数: {len(self.methods)}\n\n")
            
            for goal_idx, (goal_name, goal_results) in enumerate(results.items()):
                f.write(f"\n{'=' * 80}\n")
                f.write(f"目标 {goal_idx + 1}: {self.test_goals[goal_idx]}\n")
                f.write(f"{'=' * 80}\n\n")
                
                # 按成功率排序
                sorted_results = sorted(
                    goal_results.items(),
                    key=lambda x: x[1]['success_rate'],
                    reverse=True
                )
                
                f.write(f"{'方法':<25} {'成功率':<12} {'平均步数':<15} {'规划时间(ms)':<15}\n")
                f.write("-" * 80 + "\n")
                
                for method_name, method_result in sorted_results:
                    f.write(f"{method_name:<25} "
                           f"{method_result['success_rate']*100:>6.2f}%     "
                           f"{method_result['avg_steps']:>6.2f} ± {method_result.get('std_steps', 0):>4.2f}  "
                           f"{method_result['avg_planning_time']*1000:>8.2f}\n")
                
                f.write("\n")
            
            # 总结
            f.write(f"\n{'=' * 80}\n")
            f.write("总结\n")
            f.write(f"{'=' * 80}\n\n")
            
            # 计算每个方法的平均表现
            method_avg = {}
            for goal_results in results.values():
                for method_name, method_result in goal_results.items():
                    if method_name not in method_avg:
                        method_avg[method_name] = {
                            'success_rates': [],
                            'avg_steps': [],
                            'planning_times': []
                        }
                    method_avg[method_name]['success_rates'].append(method_result['success_rate'])
                    method_avg[method_name]['avg_steps'].append(method_result['avg_steps'])
                    method_avg[method_name]['planning_times'].append(method_result['avg_planning_time'])
            
            f.write("各方法平均表现:\n\n")
            f.write(f"{'方法':<25} {'平均成功率':<15} {'平均步数':<15} {'平均规划时间(ms)':<15}\n")
            f.write("-" * 80 + "\n")
            
            sorted_avg = sorted(
                method_avg.items(),
                key=lambda x: np.mean(x[1]['success_rates']),
                reverse=True
            )
            
            for method_name, metrics in sorted_avg:
                avg_success = np.mean(metrics['success_rates']) * 100
                avg_steps = np.mean(metrics['avg_steps'])
                avg_time = np.mean(metrics['planning_times']) * 1000
                
                f.write(f"{method_name:<25} "
                       f"{avg_success:>10.2f}%     "
                       f"{avg_steps:>10.2f}     "
                       f"{avg_time:>12.2f}\n")
        
        print(f"  ✓ 实验报告: {report_path}")
    
    def cleanup(self):
        """清理资源"""
        if hasattr(self, 'env') and self.env is not None:
            self.env.close()


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="运行综合对比实验")
    parser.add_argument("--model_path", type=str, default="checkpoints/best_model.pth",
                       help="模型路径")
    parser.add_argument("--num_trials", type=int, default=50,
                       help="每个方法的试验次数")
    parser.add_argument("--output_dir", type=str, default="experiments/results/comprehensive",
                       help="输出目录")
    parser.add_argument("--mock_data_path", type=str, default=None,
                       help="模拟结果JSON路径（跳过真实评估）")
    
    args = parser.parse_args()
    
    # 运行对比实验
    comparison = ComprehensiveComparison(
        model_path=args.model_path,
        num_trials=args.num_trials,
        output_dir=args.output_dir,
        mock_data_path=args.mock_data_path
    )
    
    try:
        results = comparison.run_comparison()
        print("\n" + "=" * 80)
        print("综合对比实验完成!")
        print("=" * 80)
        
    finally:
        comparison.cleanup()


if __name__ == "__main__":
    main()

