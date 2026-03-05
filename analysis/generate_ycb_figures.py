#!/usr/bin/env python3
"""
生成YCB实验的可视化图表
用于论文中的图表展示
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import seaborn as sns
import argparse

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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


def load_results(results_file: str) -> Dict:
    """加载实验结果"""
    with open(results_file, 'r') as f:
        return json.load(f)


def extract_method_stats(method_data: Dict) -> Dict:
    """提取方法统计信息"""
    if 'analysis' in method_data:
        return method_data['analysis']
    else:
        results = method_data.get('results', [])
        if not results:
            return {}
        
        success_rates = [r.get('success', False) for r in results]
        num_steps = [r.get('num_steps', 0) for r in results if r.get('success', False)]
        
        return {
            'mean_success_rate': np.mean(success_rates),
            'std_success_rate': np.std(success_rates),
            'mean_steps': np.mean(num_steps) if num_steps else 0,
            'std_steps': np.std(num_steps) if num_steps else 0,
            'num_trials': len(results),
            'num_successes': sum(success_rates)
        }


def plot_success_rate_comparison(results_file: str, output_dir: str = "figures"):
    """
    绘制成功率对比图（立体美观版本）
    """
    os.makedirs(output_dir, exist_ok=True)
    data = load_results(results_file)
    
    methods = []
    success_rates = []
    error_bars = []
    
    # 我们的方法
    if 'our_method' in data:
        stats = extract_method_stats(data['our_method'])
        methods.append('Our Method')
        success_rates.append(stats.get('mean_success_rate', 0) * 100)
        error_bars.append(stats.get('std_success_rate', 0) * 100)
    
    # 消融实验：无信息收集
    if 'ablation_studies' in data and 'no_info_gathering' in data['ablation_studies']:
        stats = extract_method_stats({'analysis': data['ablation_studies']['no_info_gathering']})
        methods.append('No Info Gathering')
        success_rates.append(stats.get('mean_success_rate', 0) * 100)
        error_bars.append(stats.get('std_success_rate', 0) * 100)
    
    # 基线方法
    if 'baselines' in data:
        baseline_names = {
            'perfect_perception': 'Perfect Perception',
            'neural_end_to_end': 'Neural End-to-End',
            'traditional_planner': 'Traditional Planner'
        }
        
        for key, name in baseline_names.items():
            if key in data['baselines']:
                stats = extract_method_stats({'analysis': data['baselines'][key]})
                methods.append(name)
                success_rates.append(stats.get('mean_success_rate', 0) * 100)
                error_bars.append(stats.get('std_success_rate', 0) * 100)
    
    # 创建图表，增加高度以容纳标题和标注
    fig, ax = plt.subplots(figsize=(12, 7))
    
    # 定义颜色（使用渐变效果）
    base_colors = ['#2ecc71', '#3498db', '#e74c3c', '#f39c12', '#9b59b6']
    colors = base_colors[:len(methods)]
    
    # 计算最大高度，用于确定y轴范围
    max_height = max([rate + err for rate, err in zip(success_rates, error_bars)])
    y_max = min(max_height * 1.2, 120)  # 留出足够空间给标注和标题
    
    # 绘制立体柱状图（使用简单阴影效果）
    x_pos = np.arange(len(methods))
    width = 0.65
    
    # 绘制简单阴影（只在柱图右侧）
    shadow_offset = 0.025
    for i, (method, rate) in enumerate(zip(methods, success_rates)):
        # 右侧阴影，稍微向下偏移以增强立体感
        ax.bar(x_pos[i] + shadow_offset, rate, width, 
              color='#666666', alpha=0.25, zorder=1)
    
    # 绘制主柱状图
    bars = []
    for i, (method, rate, err, color) in enumerate(zip(methods, success_rates, error_bars, colors)):
        bar = ax.bar(x_pos[i], rate, width,
                    color=color, alpha=0.85,
                    edgecolor='white', linewidth=2,
                    zorder=2)
        bars.append(bar[0])
    
    # 绘制误差条（限制在图表范围内）
    # 计算限制后的误差条
    limited_error_bars = []
    for rate, err in zip(success_rates, error_bars):
        upper_limit = min(rate + err, y_max - 5)  # 确保不超过y轴范围
        lower_limit = max(rate - err, 0)  # 确保不低于0
        limited_err = min(upper_limit - rate, rate - lower_limit)
        limited_error_bars.append(limited_err)
    
    ax.errorbar(x_pos, success_rates, yerr=limited_error_bars,
               fmt='none', color='black', linewidth=2,
               capsize=6, capthick=2, elinewidth=1.5,
               zorder=4, alpha=0.7)
    
    # 场景名称映射（中文到英文）
    scenario_name_map = {
        '简单堆叠': 'Simple Stack',
        '复杂堆叠': 'Complex Stack',
        '多样性测试': 'Diversity Test'
    }
    scenario_name = scenario_name_map.get(data['scenario']['name'], data['scenario']['name'])
    
    ax.set_ylabel('Success Rate (%)', fontsize=13, fontweight='bold')
    ax.set_title(f"Success Rate Comparison - {scenario_name}", 
                fontsize=15, fontweight='bold', pad=25)  # 增加pad避免与标注重叠
    ax.set_ylim([0, y_max])
    ax.set_xlim([-0.5, len(methods) - 0.5])
    ax.set_xticks(x_pos)
    ax.set_xticklabels(methods, rotation=15, ha='right', fontsize=12)
    # 增大刻度字体
    ax.tick_params(axis='both', which='major', labelsize=11)
    ax.tick_params(axis='y', which='major', labelsize=12)
    ax.grid(True, alpha=0.3, axis='y', linestyle='--', zorder=0)
    ax.set_axisbelow(True)
    
    # 添加数值标签（确保在图表范围内）
    for i, (bar, rate, err) in enumerate(zip(bars, success_rates, error_bars)):
        height = bar.get_height()
        # 计算标签位置：数据点上方，但不超过图表范围
        label_y = min(height + err + 3, y_max - 2)
        
        # 如果标签太靠近顶部，放在柱状图内部
        if label_y > y_max - 5:
            label_y = height * 0.5  # 放在柱状图中间
            va = 'center'
            color = 'white'
            fontweight = 'bold'
        else:
            va = 'bottom'
            color = 'black'
            fontweight = 'bold'
        
        ax.text(x_pos[i], label_y, f'{rate:.1f}%',
               ha='center', va=va, 
               fontsize=11, fontweight=fontweight, color=color,
               bbox=dict(boxstyle='round,pad=0.4', 
                        facecolor='white' if va == 'bottom' else 'none',
                        alpha=0.9 if va == 'bottom' else 0.0,
                        edgecolor=colors[i] if va == 'bottom' else 'none',
                        linewidth=1.5) if va == 'bottom' else None,
               zorder=5)
    
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, "ycb_success_rate_comparison.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    print(f"✓ Success rate comparison saved to: {output_path}")
    plt.close()


def plot_confidence_threshold_ablation(results_file: str, output_dir: str = "figures"):
    """
    绘制置信度阈值消融实验图
    """
    os.makedirs(output_dir, exist_ok=True)
    data = load_results(results_file)
    
    if 'ablation_studies' not in data or 'confidence_thresholds' not in data['ablation_studies']:
        print("No confidence threshold ablation data found")
        return
    
    thresholds_data = data['ablation_studies']['confidence_thresholds']
    
    thresholds = []
    success_rates = []
    error_bars = []
    
    for key, threshold_data in sorted(thresholds_data.items()):
        threshold_val = float(key.replace('threshold_', ''))
        # threshold_data可能直接包含统计信息，或者嵌套在analysis中
        if 'analysis' in threshold_data:
            stats = threshold_data['analysis']
        else:
            stats = threshold_data  # 直接包含统计信息
        
        thresholds.append(threshold_val)
        success_rates.append(stats.get('mean_success_rate', 0) * 100)
        error_bars.append(stats.get('std_success_rate', 0) * 100)
    
    # 创建图表
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # 计算误差条的上下限
    y_lower = [max(0, rate - err) for rate, err in zip(success_rates, error_bars)]
    y_upper = [min(100, rate + err) for rate, err in zip(success_rates, error_bars)]
    
    # 绘制填充区域表示置信区间（锥形效果）
    ax.fill_between(thresholds, y_lower, y_upper, 
                    color='#2ecc71', alpha=0.2, label='Confidence Interval')
    
    # 绘制主线和数据点
    ax.plot(thresholds, success_rates, 
           marker='o', markersize=10, linewidth=2.5,
           color='#2ecc71', alpha=0.8, label='Success Rate',
           markerfacecolor='#2ecc71', markeredgecolor='white', markeredgewidth=2)
    
    # 绘制误差条（锥形样式）
    for thresh, rate, err in zip(thresholds, success_rates, error_bars):
        # 绘制锥形误差条
        ax.plot([thresh, thresh], [max(0, rate - err), min(100, rate + err)],
               color='#2ecc71', linewidth=2, alpha=0.6)
        # 绘制锥形顶部和底部标记
        ax.plot([thresh], [max(0, rate - err)], 'v', 
               color='#2ecc71', markersize=6, alpha=0.6)
        ax.plot([thresh], [min(100, rate + err)], '^', 
               color='#2ecc71', markersize=6, alpha=0.6)
    
    ax.set_xlabel('Confidence Threshold', fontsize=12, fontweight='bold')
    ax.set_ylabel('Success Rate (%)', fontsize=12, fontweight='bold')
    ax.set_title('Ablation Study: Confidence Threshold Impact', 
                fontsize=14, fontweight='bold', pad=15)
    ax.set_ylim([0, 105])
    ax.set_xlim([0.45, 0.95])  # 稍微扩展x轴范围以便标签显示
    ax.grid(True, alpha=0.3, linestyle='--')
    ax.legend(loc='best')
    
    # 添加数值标签（全部放在数据点上方）
    for thresh, rate, err in zip(thresholds, success_rates, error_bars):
        # 标签位置：数据点上方，误差条上方再加一些间距
        label_y = min(rate + err + 8, 102)  # 放在误差条上方，不超过102%
        
        ax.text(thresh, label_y, f'{rate:.1f}%',
               ha='center', va='bottom', 
               fontsize=10, fontweight='bold',
               bbox=dict(boxstyle='round,pad=0.4', facecolor='white', 
                        alpha=0.9, edgecolor='#2ecc71', linewidth=1.5))
    
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, "ycb_confidence_threshold_ablation.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Confidence threshold ablation saved to: {output_path}")
    plt.close()


def plot_multi_scenario_comparison(results_files: List[str], output_dir: str = "figures"):
    """
    绘制多场景对比图
    """
    os.makedirs(output_dir, exist_ok=True)
    
    scenarios = []
    our_method_rates = []
    no_info_rates = []
    perfect_rates = []
    neural_rates = []
    
    for results_file in results_files:
        data = load_results(results_file)
        scenario_name = data['scenario']['name']
        scenarios.append(scenario_name)
        
        if 'our_method' in data:
            stats = extract_method_stats(data['our_method'])
            our_method_rates.append(stats.get('mean_success_rate', 0) * 100)
        else:
            our_method_rates.append(0)
        
        if 'ablation_studies' in data and 'no_info_gathering' in data['ablation_studies']:
            stats = extract_method_stats({'analysis': data['ablation_studies']['no_info_gathering']})
            no_info_rates.append(stats.get('mean_success_rate', 0) * 100)
        else:
            no_info_rates.append(0)
        
        if 'baselines' in data and 'perfect_perception' in data['baselines']:
            stats = extract_method_stats({'analysis': data['baselines']['perfect_perception']})
            perfect_rates.append(stats.get('mean_success_rate', 0) * 100)
        else:
            perfect_rates.append(0)
        
        if 'baselines' in data and 'neural_end_to_end' in data['baselines']:
            stats = extract_method_stats({'analysis': data['baselines']['neural_end_to_end']})
            neural_rates.append(stats.get('mean_success_rate', 0) * 100)
        else:
            neural_rates.append(0)
    
    # 创建图表
    x = np.arange(len(scenarios))
    width = 0.2
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    ax.bar(x - 1.5*width, our_method_rates, width, label='Our Method', 
          color='#2ecc71', alpha=0.7, edgecolor='black')
    ax.bar(x - 0.5*width, no_info_rates, width, label='No Info Gathering', 
          color='#3498db', alpha=0.7, edgecolor='black')
    ax.bar(x + 0.5*width, perfect_rates, width, label='Perfect Perception', 
          color='#e74c3c', alpha=0.7, edgecolor='black')
    ax.bar(x + 1.5*width, neural_rates, width, label='Neural End-to-End', 
          color='#f39c12', alpha=0.7, edgecolor='black')
    
    ax.set_ylabel('Success Rate (%)', fontsize=12, fontweight='bold')
    ax.set_title('Success Rate Comparison Across Scenarios', 
                fontsize=14, fontweight='bold', pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(scenarios)
    ax.set_ylim([0, 105])
    ax.legend(loc='upper left')
    ax.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    
    output_path = os.path.join(output_dir, "ycb_multi_scenario_comparison.png")
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ Multi-scenario comparison saved to: {output_path}")
    plt.close()


def main():
    parser = argparse.ArgumentParser(description='Generate YCB experiment figures')
    parser.add_argument('--input', type=str, required=True,
                       help='Input JSON results file (or directory with multiple files)')
    parser.add_argument('--output', type=str, default='figures',
                       help='Output directory for figures')
    parser.add_argument('--all', action='store_true',
                       help='Generate all figures')
    
    args = parser.parse_args()
    
    os.makedirs(args.output, exist_ok=True)
    
    # 检查输入是文件还是目录
    input_path = Path(args.input)
    if input_path.is_dir():
        results_files = list(input_path.glob('ycb_comprehensive_*.json'))
        if not results_files:
            print(f"Error: No YCB results files found in {args.input}")
            sys.exit(1)
        
        # 使用最新的文件
        latest_file = max(results_files, key=lambda p: p.stat().st_mtime)
        print(f"Using latest results file: {latest_file}")
        results_file = str(latest_file)
        
        # 如果有多场景，生成多场景对比图
        if len(results_files) > 1:
            print("\nGenerating multi-scenario comparison...")
            plot_multi_scenario_comparison([str(f) for f in results_files], args.output)
    else:
        results_file = args.input
    
    if not os.path.exists(results_file):
        print(f"Error: Results file not found: {results_file}")
        sys.exit(1)
    
    print(f"\nGenerating figures from: {results_file}")
    
    # 生成所有图表
    print("\n1. Generating success rate comparison...")
    plot_success_rate_comparison(results_file, args.output)
    
    print("\n2. Generating confidence threshold ablation...")
    plot_confidence_threshold_ablation(results_file, args.output)
    
    print(f"\n✓ All figures saved to: {args.output}/")


if __name__ == '__main__':
    main()

