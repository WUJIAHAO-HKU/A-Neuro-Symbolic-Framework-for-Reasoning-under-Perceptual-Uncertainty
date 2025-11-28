#!/usr/bin/env python3
"""
汇总所有实验结果并生成综合对比图
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import glob
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

# 设置顶会标准的样式
plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'],
    'font.size': 10,
    'axes.labelsize': 10,
    'axes.titlesize': 11,
    'xtick.labelsize': 9,
    'ytick.labelsize': 9,
    'legend.fontsize': 9,
    'figure.titlesize': 12,
    'text.usetex': False,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.1,
})

# 设置seaborn样式
sns.set_style("whitegrid")
sns.set_palette("husl")


def collect_all_results(results_dir: str = "experiments/results"):
    """收集所有实验结果"""
    result_files = list(Path(results_dir).glob("*.json"))
    
    all_results = {}
    for result_file in result_files:
        with open(result_file, 'r') as f:
            data = json.load(f)
            scenario_name = data.get('scenario', {}).get('name', 'Unknown')
            all_results[scenario_name] = data
    
    return all_results


def create_comprehensive_comparison(all_results: dict, output_dir: str = "visualizations"):
    """创建综合实验结果对比图"""
    os.makedirs(output_dir, exist_ok=True)
    
    scenarios = []
    neuro_success = []
    baseline_success = []
    neuro_steps = []
    baseline_steps = []
    neuro_info_actions = []
    
    for scenario_name, data in sorted(all_results.items()):
        scenarios.append(scenario_name)
        neuro_success.append(data.get('neuro_symbolic', {}).get('success_rate', 0) * 100)
        baseline_success.append(data.get('baseline', {}).get('success_rate', 0) * 100)
        neuro_steps.append(data.get('neuro_symbolic', {}).get('avg_steps', 0))
        baseline_steps.append(data.get('baseline', {}).get('avg_steps', 0))
        neuro_info_actions.append(data.get('neuro_symbolic', {}).get('avg_info_actions', 0))
    
    # 创建综合对比图
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. 成功率对比（所有场景）
    ax1 = axes[0, 0]
    x = np.arange(len(scenarios))
    width = 0.35
    bars1 = ax1.bar(x - width/2, neuro_success, width, label='Neuro-Symbolic', 
                    color='#2ecc71', alpha=0.7, edgecolor='black')
    bars2 = ax1.bar(x + width/2, baseline_success, width, label='Baseline', 
                    color='#3498db', alpha=0.7, edgecolor='black')
    ax1.set_xlabel('Scenario', fontsize=12)
    ax1.set_ylabel('Success Rate (%)', fontsize=12)
    ax1.set_title('Success Rate Comparison Across Scenarios', fontsize=14, fontweight='bold')
    ax1.set_xticks(x)
    ax1.set_xticklabels(scenarios, rotation=45, ha='right')
    ax1.set_ylim([0, 105])
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis='y')
    
    # 添加数值标签
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}%',
                    ha='center', va='bottom', fontsize=9)
    
    # 2. 平均步骤数对比（所有场景）
    ax2 = axes[0, 1]
    bars3 = ax2.bar(x - width/2, neuro_steps, width, label='Neuro-Symbolic', 
                    color='#2ecc71', alpha=0.7, edgecolor='black')
    bars4 = ax2.bar(x + width/2, baseline_steps, width, label='Baseline', 
                    color='#3498db', alpha=0.7, edgecolor='black')
    ax2.set_xlabel('Scenario', fontsize=12)
    ax2.set_ylabel('Average Steps', fontsize=12)
    ax2.set_title('Average Steps Comparison Across Scenarios', fontsize=14, fontweight='bold')
    ax2.set_xticks(x)
    ax2.set_xticklabels(scenarios, rotation=45, ha='right')
    ax2.legend()
    ax2.grid(True, alpha=0.3, axis='y')
    
    # 添加数值标签
    for bars in [bars3, bars4]:
        for bar in bars:
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height,
                    f'{height:.1f}',
                    ha='center', va='bottom', fontsize=9)
    
    # 3. 信息收集动作统计
    ax3 = axes[1, 0]
    bars5 = ax3.bar(x, neuro_info_actions, width=0.6, color='#e74c3c', alpha=0.7, edgecolor='black')
    ax3.set_xlabel('Scenario', fontsize=12)
    ax3.set_ylabel('Average Info Actions', fontsize=12)
    ax3.set_title('Information Gathering Actions by Scenario', fontsize=14, fontweight='bold')
    ax3.set_xticks(x)
    ax3.set_xticklabels(scenarios, rotation=45, ha='right')
    ax3.grid(True, alpha=0.3, axis='y')
    
    # 添加数值标签
    for bar in bars5:
        height = bar.get_height()
        ax3.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}',
                ha='center', va='bottom', fontsize=9)
    
    # 4. 性能总结（成功率 vs 步骤数）
    ax4 = axes[1, 1]
    ax4.scatter(neuro_steps, neuro_success, s=150, alpha=0.6, 
               color='#2ecc71', label='Neuro-Symbolic', edgecolors='black', linewidth=2)
    ax4.scatter(baseline_steps, baseline_success, s=150, alpha=0.6, 
               color='#3498db', label='Baseline', edgecolors='black', linewidth=2, marker='s')
    
    # 添加场景标签
    for i, scenario in enumerate(scenarios):
        ax4.annotate(scenario, (neuro_steps[i], neuro_success[i]), 
                    fontsize=8, alpha=0.7)
    
    ax4.set_xlabel('Average Steps', fontsize=12)
    ax4.set_ylabel('Success Rate (%)', fontsize=12)
    ax4.set_title('Performance Summary (Steps vs Success Rate)', fontsize=14, fontweight='bold')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    output_path = os.path.join(output_dir, "comprehensive_experiment_results.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    print(f"✓ Comprehensive comparison saved to: {output_path} (300 DPI, conference quality)")
    plt.close()
    
    # 打印汇总统计
    print("\n" + "=" * 60)
    print("Experiment Results Summary")
    print("=" * 60)
    print(f"{'Scenario':<30} {'Neuro-Symbolic':<20} {'Baseline':<20}")
    print(f"{'':<30} {'Success%':<10} {'Steps':<10} {'Success%':<10} {'Steps':<10}")
    print("-" * 60)
    for i, scenario in enumerate(scenarios):
        print(f"{scenario:<30} {neuro_success[i]:>9.1f}% {neuro_steps[i]:>9.1f} "
              f"{baseline_success[i]:>9.1f}% {baseline_steps[i]:>9.1f}")
    print("=" * 60)
    print(f"\nAverage Neuro-Symbolic Success Rate: {np.mean(neuro_success):.2f}%")
    print(f"Average Baseline Success Rate: {np.mean(baseline_success):.2f}%")
    print(f"Average Neuro-Symbolic Steps: {np.mean(neuro_steps):.2f}")
    print(f"Average Baseline Steps: {np.mean(baseline_steps):.2f}")
    print(f"Average Info Actions: {np.mean(neuro_info_actions):.2f}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Summarize all experiment results")
    parser.add_argument("--results_dir", type=str, default="experiments/results",
                       help="Results directory")
    parser.add_argument("--output_dir", type=str, default="visualizations",
                       help="Output directory")
    
    args = parser.parse_args()
    
    print("Collecting experiment results...")
    all_results = collect_all_results(args.results_dir)
    
    if not all_results:
        print(f"No results found in {args.results_dir}")
        return
    
    print(f"Found {len(all_results)} experiment results")
    create_comprehensive_comparison(all_results, args.output_dir)


if __name__ == "__main__":
    main()

