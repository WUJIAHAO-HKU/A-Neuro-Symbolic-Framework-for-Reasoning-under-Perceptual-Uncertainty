#!/usr/bin/env python3
"""
数据集可视化脚本 - 顶会标准
生成高质量的数据集样本可视化图
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pickle
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Rectangle
from pathlib import Path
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
    'text.usetex': False,  # 如果系统有LaTeX可以设为True
    'figure.dpi': 300,  # 高分辨率
    'savefig.dpi': 300,
    'savefig.bbox': 'tight',
    'savefig.pad_inches': 0.1,
})

def visualize_dataset_samples(dataset_path: str = 'data/raw/dataset_10000.pkl',
                             num_samples: int = 8,
                             output_path: str = 'visualizations/dataset_samples.png',
                             show_statistics: bool = True):
    """
    生成顶会标准的数据集样本可视化图
    
    Args:
        dataset_path: 数据集文件路径
        num_samples: 要展示的样本数量
        output_path: 输出文件路径
        show_statistics: 是否显示统计信息
    """
    print("="*70)
    print("Generating Conference-Quality Dataset Visualization")
    print("="*70)
    
    # 加载数据集
    if not os.path.exists(dataset_path):
        print(f"Error: Dataset file not found: {dataset_path}")
        return
    
    print(f"Loading dataset from: {dataset_path}")
    with open(dataset_path, 'rb') as f:
        dataset = pickle.load(f)
    
    print(f"✓ Dataset loaded: {len(dataset)} samples")
    
    # 分析数据集统计信息
    if show_statistics:
        true_counts = []
        for i in range(min(1000, len(dataset))):
            if isinstance(dataset[i], tuple):
                # 支持二元组 (img, symbols) 或三元组 (img, symbols, positions)
                if len(dataset[i]) == 2:
                    img, symbols = dataset[i]
                elif len(dataset[i]) == 3:
                    img, symbols, positions = dataset[i]
                else:
                    continue
                if isinstance(symbols, dict):
                    true_count = sum(1 for v in symbols.values() if v > 0.5)
                    true_counts.append(true_count)
        
        if true_counts:
            avg_true = np.mean(true_counts)
            # 获取第一个样本的符号数量
            sample0 = dataset[0] if isinstance(dataset[0], tuple) else None
            if sample0 and len(sample0) >= 2:
                total_preds = len(sample0[1].keys()) if isinstance(sample0[1], dict) else 65
            else:
                total_preds = 65
            print(f"  Average true predicates: {avg_true:.1f}/{total_preds} ({avg_true/total_preds*100:.1f}%)")
    
    # 优先选择包含复杂堆叠关系的样本
    print("  Filtering for complex stacking scenarios...")
    stacking_scores = []
    for i in range(len(dataset)):
        if isinstance(dataset[i], tuple):
            # 支持二元组 (img, symbols) 或三元组 (img, symbols, positions)
            if len(dataset[i]) == 2:
                img, symbols = dataset[i]
            elif len(dataset[i]) == 3:
                img, symbols, positions = dataset[i]
            else:
                continue
            if isinstance(symbols, dict):
                # 计算On关系的数量（堆叠复杂度）
                on_count = sum(1 for k, v in symbols.items() 
                              if k.startswith('On(') and v > 0.5)
                # 计算总物体数量（从符号中推断）
                obj_names = set()
                for k in symbols.keys():
                    if '(' in k and ')' in k:
                        parts = k.split('(')[1].split(')')[0].split(',')
                        obj_names.update([p.strip() for p in parts])
                num_objects = len(obj_names)
                # 堆叠分数：On关系数量 + 物体数量（鼓励复杂场景）
                stacking_score = on_count * 2 + num_objects
                stacking_scores.append((i, stacking_score, on_count, num_objects))
    
    # 按堆叠分数排序，选择最复杂的样本
    stacking_scores.sort(key=lambda x: x[1], reverse=True)
    print(f"  Found {len([s for s in stacking_scores if s[2] >= 2])} samples with 2+ On relations")
    print(f"  Found {len([s for s in stacking_scores if s[2] >= 3])} samples with 3+ On relations")
    
    # 选择：前4个最复杂的 + 4个中等复杂度的（确保多样性）
    top_complex = [s[0] for s in stacking_scores[:4]]
    mid_complex = [s[0] for s in stacking_scores[len(stacking_scores)//4:len(stacking_scores)//4+4]]
    selected_indices = top_complex + mid_complex
    selected_indices = selected_indices[:num_samples]
    
    # 创建图形 - 顶会标准布局
    fig = plt.figure(figsize=(16, 8))
    
    # 使用GridSpec实现精确布局
    from matplotlib.gridspec import GridSpec
    gs = GridSpec(2, 4, figure=fig, 
                  hspace=0.3, wspace=0.2,
                  left=0.05, right=0.95, top=0.88, bottom=0.08)
    
    # 主标题 - 强调复杂堆叠场景
    fig.suptitle('Training Dataset: Complex Stacking Scenarios (10,047 synthetic scenes)',
                 fontsize=14, fontweight='bold', y=0.98)
    
    # 绘制每个样本
    for idx, sample_idx in enumerate(selected_indices):
        row = idx // 4
        col = idx % 4
        ax = fig.add_subplot(gs[row, col])
        
        if isinstance(dataset[sample_idx], tuple):
            # 支持二元组 (img, symbols) 或三元组 (img, symbols, positions)
            if len(dataset[sample_idx]) == 2:
                img, symbols = dataset[sample_idx]
            elif len(dataset[sample_idx]) == 3:
                img, symbols, positions = dataset[sample_idx]
            else:
                continue
            
            if isinstance(img, np.ndarray):
                # 确保图像格式正确
                if img.max() <= 1.0:
                    img = (img * 255).astype(np.uint8)
                elif img.dtype != np.uint8:
                    img = img.astype(np.uint8)
                
                # 显示图像
                if len(img.shape) == 3 and img.shape[2] == 3:
                    ax.imshow(img, aspect='auto')
                    
                    # 计算统计信息
                    total_preds = len(symbols) if isinstance(symbols, dict) else 65
                    true_preds = sum(1 for v in symbols.values() if v > 0.5) if isinstance(symbols, dict) else 0
                    percentage = (true_preds / total_preds * 100) if total_preds > 0 else 0
                    
                    # 计算On关系数量（堆叠复杂度）
                    on_count = sum(1 for k, v in symbols.items() 
                                  if k.startswith('On(') and v > 0.5) if isinstance(symbols, dict) else 0
                    # 计算物体数量
                    obj_names = set()
                    if isinstance(symbols, dict):
                        for k in symbols.keys():
                            if '(' in k and ')' in k:
                                parts = k.split('(')[1].split(')')[0].split(',')
                                obj_names.update([p.strip() for p in parts])
                    num_objects = len(obj_names)
                    
                    # 顶会标准的标题格式 - 突出堆叠信息
                    title = f'{num_objects} objects, {on_count} On relations\n{true_preds}/{total_preds} true ({percentage:.1f}\%)'
                    ax.set_title(title, fontsize=10, fontweight='bold', pad=12)
                    
                    # 添加边框
                    for spine in ax.spines.values():
                        spine.set_visible(True)
                        spine.set_color('#333333')
                        spine.set_linewidth(1.5)
                else:
                    ax.text(0.5, 0.5, f'Sample {idx+1}\nInvalid format',
                           ha='center', va='center', transform=ax.transAxes,
                           fontsize=10, color='red')
            else:
                ax.text(0.5, 0.5, f'Sample {idx+1}',
                       ha='center', va='center', transform=ax.transAxes, fontsize=10)
        else:
            ax.text(0.5, 0.5, f'Sample {idx+1}',
                   ha='center', va='center', transform=ax.transAxes, fontsize=10)
        
        ax.set_xticks([])
        ax.set_yticks([])
    
    # 保存
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white', edgecolor='none')
    plt.close()
    
    file_size = os.path.getsize(output_path) / (1024 * 1024)
    print(f"\n✓ Visualization saved to: {output_path}")
    print(f"  File size: {file_size:.2f} MB")
    print(f"  Resolution: 300 DPI (conference quality)")
    print("="*70)


def visualize_dataset_statistics(dataset_path: str = 'data/raw/dataset_10000.pkl',
                                output_path: str = 'visualizations/dataset_statistics.png'):
    """
    生成数据集统计信息可视化（可选，用于补充材料）
    """
    print("Generating dataset statistics visualization...")
    
    with open(dataset_path, 'rb') as f:
        dataset = pickle.load(f)
    
    # 分析统计信息
    true_counts = []
    relation_counts = {'On': [], 'LeftOf': [], 'CloseTo': [], 'Touching': [], 'Clear': []}
    
    for i in range(min(1000, len(dataset))):
        if isinstance(dataset[i], tuple):
            img, symbols = dataset[i]
            if isinstance(symbols, dict):
                true_count = sum(1 for v in symbols.values() if v > 0.5)
                true_counts.append(true_count)
                
                # 按关系类型统计
                for rel_type in relation_counts.keys():
                    count = sum(1 for k, v in symbols.items() 
                               if k.startswith(rel_type) and v > 0.5)
                    relation_counts[rel_type].append(count)
    
    # 创建统计图
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    
    # 左图：真实谓词数量分布
    ax1 = axes[0]
    ax1.hist(true_counts, bins=20, color='#2ecc71', edgecolor='black', alpha=0.7)
    ax1.set_xlabel('Number of True Predicates', fontweight='bold')
    ax1.set_ylabel('Frequency', fontweight='bold')
    ax1.set_title('Distribution of True Predicates per Scene', fontweight='bold')
    ax1.grid(True, alpha=0.3, linestyle='--')
    
    # 右图：各关系类型的平均数量
    ax2 = axes[1]
    rel_means = [np.mean(relation_counts[rel]) for rel in relation_counts.keys()]
    colors = ['#3498db', '#e74c3c', '#f39c12', '#9b59b6', '#1abc9c']
    bars = ax2.bar(relation_counts.keys(), rel_means, color=colors, edgecolor='black', alpha=0.7)
    ax2.set_xlabel('Relation Type', fontweight='bold')
    ax2.set_ylabel('Average Count per Scene', fontweight='bold')
    ax2.set_title('Average True Predicates by Relation Type', fontweight='bold')
    ax2.grid(True, alpha=0.3, linestyle='--', axis='y')
    
    # 添加数值标签
    for bar in bars:
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}',
                ha='center', va='bottom', fontweight='bold')
    
    plt.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close()
    
    print(f"✓ Statistics visualization saved to: {output_path}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Generate conference-quality dataset visualizations")
    parser.add_argument("--dataset", type=str, default="data/raw/dataset_10000.pkl",
                       help="Path to dataset file")
    parser.add_argument("--num_samples", type=int, default=8,
                       help="Number of samples to visualize")
    parser.add_argument("--output", type=str, default="visualizations/dataset_samples.png",
                       help="Output file path")
    parser.add_argument("--stats", action="store_true",
                       help="Also generate statistics visualization")
    
    args = parser.parse_args()
    
    # 生成主可视化图
    visualize_dataset_samples(
        dataset_path=args.dataset,
        num_samples=args.num_samples,
        output_path=args.output,
        show_statistics=True
    )
    
    # 可选：生成统计图
    if args.stats:
        visualize_dataset_statistics(
            dataset_path=args.dataset,
            output_path=args.output.replace('.png', '_statistics.png')
        )

