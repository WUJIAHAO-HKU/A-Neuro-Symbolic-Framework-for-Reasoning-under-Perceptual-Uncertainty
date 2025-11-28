#!/usr/bin/env python3
"""
评估训练好的神经符号转换器模型
"""

import torch
import numpy as np
import os
import sys
import argparse
from tqdm import tqdm
import pickle
from collections import defaultdict
from typing import Dict, List, Tuple

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.neuro_symbolic_translator import NeuroSymbolicTranslator, RELATION_NAMES
from environment.tabletop_env import TabletopEnvironment


def load_dataset(dataset_path: str) -> List[Dict]:
    """加载数据集（支持checkpoint格式和直接列表格式）"""
    print(f"加载数据集: {dataset_path}")
    with open(dataset_path, 'rb') as f:
        data = pickle.load(f)
        if isinstance(data, dict) and 'dataset' in data:
            dataset = data['dataset']
            print(f"从checkpoint格式加载，包含 {len(dataset)} 个样本")
        else:
            dataset = data
    print(f"数据集大小: {len(dataset)} 个样本")
    return dataset


def find_available_datasets(data_dir: str = "data/raw") -> List[str]:
    """查找可用的数据集文件"""
    if not os.path.exists(data_dir):
        return []
    
    available = []
    for f in os.listdir(data_dir):
        if f.endswith('.pkl'):
            filepath = os.path.join(data_dir, f)
            try:
                # 尝试加载以验证文件格式
                with open(filepath, 'rb') as file:
                    data = pickle.load(file)
                if isinstance(data, (list, dict)):
                    size = os.path.getsize(filepath) / (1024 * 1024)  # MB
                    available.append((filepath, size))
            except Exception:
                pass
    
    return available


def symbols_to_tensor(symbols: Dict[str, float], object_names: List[str], 
                      max_objects: int, num_relations: int) -> torch.Tensor:
    """将符号字典转换为tensor"""
    num_symbols = (num_relations - 1) * max_objects * (max_objects - 1) + max_objects
    symbol_tensor = torch.zeros(num_symbols)
    
    symbol_idx = 0
    # 二元关系
    for rel_name in RELATION_NAMES:
        if rel_name == "Clear":
            continue
        for i in range(max_objects):
            for j in range(max_objects):
                if i != j:
                    obj1 = f"obj_{i}" if i < len(object_names) else None
                    obj2 = f"obj_{j}" if j < len(object_names) else None
                    if obj1 and obj2:
                        pred = f"{rel_name}({obj1},{obj2})"
                        symbol_tensor[symbol_idx] = symbols.get(pred, 0.0)
                    symbol_idx += 1
    # Clear关系
    for i in range(max_objects):
        if i < len(object_names):
            obj = f"obj_{i}"
            pred = f"Clear({obj})"
            symbol_tensor[symbol_idx] = symbols.get(pred, 0.0)
        symbol_idx += 1
    
    return symbol_tensor


def tensor_to_symbols(symbol_tensor: torch.Tensor, object_names: List[str],
                      max_objects: int, num_relations: int, threshold: float = 0.5) -> Dict[str, float]:
    """将tensor转换为符号字典"""
    symbols = {}
    symbol_idx = 0
    
    # 二元关系
    for rel_name in RELATION_NAMES:
        if rel_name == "Clear":
            continue
        for i in range(max_objects):
            for j in range(max_objects):
                if i != j:
                    obj1 = f"obj_{i}" if i < len(object_names) else None
                    obj2 = f"obj_{j}" if j < len(object_names) else None
                    if obj1 and obj2:
                        pred = f"{rel_name}({obj1},{obj2})"
                        symbols[pred] = float(symbol_tensor[symbol_idx].item())
                    symbol_idx += 1
    # Clear关系
    for i in range(max_objects):
        if i < len(object_names):
            obj = f"obj_{i}"
            pred = f"Clear({obj})"
            symbols[pred] = float(symbol_tensor[symbol_idx].item())
        symbol_idx += 1
    
    return symbols


def calculate_metrics(pred_symbols: Dict[str, float], true_symbols: Dict[str, float],
                      threshold: float = 0.5, relation_thresholds: Dict[str, float] = None) -> Dict[str, float]:
    """计算评估指标"""
    # 获取所有谓词
    all_predicates = set(pred_symbols.keys()) | set(true_symbols.keys())
    
    tp = 0  # True Positive
    fp = 0  # False Positive
    fn = 0  # False Negative
    tn = 0  # True Negative
    
    pred_values = []
    true_values = []
    
    for pred in all_predicates:
        pred_val = pred_symbols.get(pred, 0.0)
        true_val = true_symbols.get(pred, 0.0)
        
        # 使用自适应阈值
        if relation_thresholds:
            # 从谓词中提取关系类型
            rel_name = None
            for rn in RELATION_NAMES:
                if pred.startswith(rn + "("):
                    rel_name = rn
                    break
            if rel_name and rel_name in relation_thresholds:
                pred_threshold = relation_thresholds[rel_name]
            else:
                pred_threshold = threshold
        else:
            pred_threshold = threshold
        
        pred_binary = 1 if pred_val >= pred_threshold else 0
        true_binary = 1 if true_val >= 0.5 else 0
        
        pred_values.append(pred_val)
        true_values.append(true_val)
        
        if pred_binary == 1 and true_binary == 1:
            tp += 1
        elif pred_binary == 1 and true_binary == 0:
            fp += 1
        elif pred_binary == 0 and true_binary == 1:
            fn += 1
        else:
            tn += 1
    
    # 计算指标
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / (tp + fp + fn + tn) if (tp + fp + fn + tn) > 0 else 0.0
    
    # 计算MSE（均方误差）
    mse = np.mean([(p - t) ** 2 for p, t in zip(pred_values, true_values)])
    
    # 计算MAE（平均绝对误差）
    mae = np.mean([abs(p - t) for p, t in zip(pred_values, true_values)])
    
    return {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'mse': mse,
        'mae': mae,
        'tp': tp,
        'fp': fp,
        'fn': fn,
        'tn': tn
    }


def validate_on_relation_spatial(pred_symbols: Dict[str, float], object_positions: Dict[str, np.ndarray],
                                  threshold: float = 0.5) -> Dict[str, float]:
    """
    对On关系进行空间验证
    检查物体是否真的在另一个物体上方（z坐标更高且xy距离足够近）
    """
    validated_symbols = pred_symbols.copy()
    
    # 验证所有On关系
    for pred, conf in pred_symbols.items():
        if pred.startswith("On(") and conf >= threshold:
            # 解析谓词：On(obj_i, obj_j)
            try:
                parts = pred.replace("On(", "").replace(")", "").split(",")
                if len(parts) == 2:
                    obj1_name = parts[0].strip()
                    obj2_name = parts[1].strip()
                    
                    if obj1_name in object_positions and obj2_name in object_positions:
                        pos1 = object_positions[obj1_name]
                        pos2 = object_positions[obj2_name]
                        
                        # 检查z坐标：obj1应该在obj2上方
                        z_diff = pos1[2] - pos2[2]
                        # 检查xy距离：应该足够近（在0.1米内）
                        xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                        
                        # 如果z坐标差小于0.02米或xy距离大于0.15米，降低置信度
                        if z_diff < 0.02 or xy_dist > 0.15:
                            # 大幅降低置信度
                            validated_symbols[pred] = conf * 0.1
                        elif z_diff < 0.05 or xy_dist > 0.12:
                            # 适度降低置信度
                            validated_symbols[pred] = conf * 0.5
            except Exception:
                pass  # 如果解析失败，保持原值
    
    return validated_symbols


def evaluate_model(model: NeuroSymbolicTranslator, dataset: List[Dict], 
                  device: torch.device, threshold: float = 0.5,
                  relation_thresholds: Dict[str, float] = None,
                  use_spatial_validation: bool = False,
                  object_positions_list: List[Dict[str, np.ndarray]] = None) -> Dict:
    """评估模型"""
    model.eval()
    
    all_metrics = []
    metrics_by_num_objects = defaultdict(list)
    metrics_by_relation = defaultdict(lambda: {'tp': 0, 'fp': 0, 'fn': 0, 'tn': 0})
    
    print("开始评估...")
    with torch.no_grad():
        for idx, item in enumerate(tqdm(dataset, desc="评估进度")):
            image = item['image']
            true_symbols = item['symbols']
            object_names = item['object_names']
            num_objects = item.get('num_objects', len(object_names))
            
            # 预测
            pred_symbols = model.predict_symbols(image, object_names, RELATION_NAMES)
            
            # 空间验证（如果启用）
            if use_spatial_validation and object_positions_list and idx < len(object_positions_list):
                pred_symbols = validate_on_relation_spatial(
                    pred_symbols, 
                    object_positions_list[idx],
                    threshold=relation_thresholds.get('On', threshold) if relation_thresholds else threshold
                )
            
            # 计算指标
            metrics = calculate_metrics(pred_symbols, true_symbols, threshold, relation_thresholds)
            all_metrics.append(metrics)
            metrics_by_num_objects[num_objects].append(metrics)
            
            # 按关系类型统计
            for rel_name in RELATION_NAMES:
                if rel_name == "Clear":
                    # Clear是一元关系
                    for i in range(len(object_names)):
                        pred = f"Clear(obj_{i})"
                        if pred in pred_symbols and pred in true_symbols:
                            # 使用自适应阈值
                            rel_threshold = relation_thresholds.get(rel_name, threshold) if relation_thresholds else threshold
                            pred_val = 1 if pred_symbols[pred] >= rel_threshold else 0
                            true_val = 1 if true_symbols[pred] >= 0.5 else 0
                            
                            if pred_val == 1 and true_val == 1:
                                metrics_by_relation[rel_name]['tp'] += 1
                            elif pred_val == 1 and true_val == 0:
                                metrics_by_relation[rel_name]['fp'] += 1
                            elif pred_val == 0 and true_val == 1:
                                metrics_by_relation[rel_name]['fn'] += 1
                            else:
                                metrics_by_relation[rel_name]['tn'] += 1
                else:
                    # 二元关系
                    for i in range(len(object_names)):
                        for j in range(len(object_names)):
                            if i != j:
                                pred = f"{rel_name}(obj_{i},obj_{j})"
                                if pred in pred_symbols and pred in true_symbols:
                                    # 使用自适应阈值
                                    rel_threshold = relation_thresholds.get(rel_name, threshold) if relation_thresholds else threshold
                                    pred_val = 1 if pred_symbols[pred] >= rel_threshold else 0
                                    true_val = 1 if true_symbols[pred] >= 0.5 else 0
                                    
                                    if pred_val == 1 and true_val == 1:
                                        metrics_by_relation[rel_name]['tp'] += 1
                                    elif pred_val == 1 and true_val == 0:
                                        metrics_by_relation[rel_name]['fp'] += 1
                                    elif pred_val == 0 and true_val == 1:
                                        metrics_by_relation[rel_name]['fn'] += 1
                                    else:
                                        metrics_by_relation[rel_name]['tn'] += 1
    
    # 计算总体指标
    avg_metrics = {}
    for key in ['accuracy', 'precision', 'recall', 'f1', 'mse', 'mae']:
        avg_metrics[key] = np.mean([m[key] for m in all_metrics])
    
    # 按物体数量计算平均指标
    metrics_by_num_objects_avg = {}
    for num_objs, metrics_list in metrics_by_num_objects.items():
        metrics_by_num_objects_avg[num_objs] = {
            'accuracy': np.mean([m['accuracy'] for m in metrics_list]),
            'precision': np.mean([m['precision'] for m in metrics_list]),
            'recall': np.mean([m['recall'] for m in metrics_list]),
            'f1': np.mean([m['f1'] for m in metrics_list]),
            'mse': np.mean([m['mse'] for m in metrics_list]),
            'mae': np.mean([m['mae'] for m in metrics_list]),
            'count': len(metrics_list)
        }
    
    # 按关系类型计算指标
    metrics_by_relation_avg = {}
    for rel_name, counts in metrics_by_relation.items():
        tp = counts['tp']
        fp = counts['fp']
        fn = counts['fn']
        tn = counts['tn']
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        accuracy = (tp + tn) / (tp + fp + fn + tn) if (tp + fp + fn + tn) > 0 else 0.0
        
        metrics_by_relation_avg[rel_name] = {
            'accuracy': accuracy,
            'precision': precision,
            'recall': recall,
            'f1': f1,
            'tp': tp,
            'fp': fp,
            'fn': fn,
            'tn': tn
        }
    
    return {
        'overall': avg_metrics,
        'by_num_objects': metrics_by_num_objects_avg,
        'by_relation': metrics_by_relation_avg,
        'total_samples': len(dataset)
    }


def print_results(results: Dict):
    """打印评估结果"""
    print("\n" + "=" * 80)
    print("模型评估结果")
    print("=" * 80)
    
    print(f"\n总样本数: {results['total_samples']}")
    
    print("\n总体指标:")
    print("-" * 80)
    overall = results['overall']
    print(f"准确率 (Accuracy):  {overall['accuracy']:.4f}")
    print(f"精确率 (Precision): {overall['precision']:.4f}")
    print(f"召回率 (Recall):    {overall['recall']:.4f}")
    print(f"F1分数:             {overall['f1']:.4f}")
    print(f"均方误差 (MSE):     {overall['mse']:.4f}")
    print(f"平均绝对误差 (MAE): {overall['mae']:.4f}")
    
    print("\n按物体数量分类的指标:")
    print("-" * 80)
    for num_objs in sorted(results['by_num_objects'].keys()):
        metrics = results['by_num_objects'][num_objs]
        print(f"\n{num_objs} 个物体 (样本数: {metrics['count']}):")
        print(f"  准确率: {metrics['accuracy']:.4f}")
        print(f"  精确率: {metrics['precision']:.4f}")
        print(f"  召回率: {metrics['recall']:.4f}")
        print(f"  F1分数: {metrics['f1']:.4f}")
        print(f"  MSE:    {metrics['mse']:.4f}")
        print(f"  MAE:    {metrics['mae']:.4f}")
    
    print("\n按关系类型分类的指标:")
    print("-" * 80)
    for rel_name in RELATION_NAMES:
        if rel_name in results['by_relation']:
            metrics = results['by_relation'][rel_name]
            print(f"\n{rel_name}:")
            print(f"  准确率: {metrics['accuracy']:.4f}")
            print(f"  精确率: {metrics['precision']:.4f}")
            print(f"  召回率: {metrics['recall']:.4f}")
            print(f"  F1分数: {metrics['f1']:.4f}")
            print(f"  TP: {metrics['tp']}, FP: {metrics['fp']}, FN: {metrics['fn']}, TN: {metrics['tn']}")
    
    print("\n" + "=" * 80)


def main():
    parser = argparse.ArgumentParser(description="评估训练好的神经符号转换器模型")
    parser.add_argument("--checkpoint", type=str, required=True,
                       help="模型checkpoint路径（例如：checkpoints/diversity_xxx/best_model.pth）")
    parser.add_argument("--dataset", type=str, default="data/raw/diversity_dataset.pkl",
                       help="测试数据集路径（默认：data/raw/diversity_dataset.pkl）")
    parser.add_argument("--threshold", type=float, default=0.5,
                       help="二值化阈值（默认：0.5）")
    parser.add_argument("--relation-thresholds", type=str, default=None,
                       help="不同关系的阈值，格式：'On:0.5,LeftOf:0.3,CloseTo:0.3,Clear:0.3'")
    parser.add_argument("--use-spatial-validation", action="store_true",
                       help="启用On关系的空间验证（需要数据集包含物体位置信息）")
    parser.add_argument("--num_samples", type=int, default=None,
                       help="评估的样本数量（默认：使用全部数据）")
    parser.add_argument("--output", type=str, default=None,
                       help="保存评估结果的路径（可选）")
    
    args = parser.parse_args()
    
    # 检查文件是否存在
    if not os.path.exists(args.checkpoint):
        print(f"错误：checkpoint文件不存在: {args.checkpoint}")
        return
    
    # 加载数据集
    if not os.path.exists(args.dataset):
        print(f"错误：数据集文件不存在: {args.dataset}")
        print("\n可用的数据集文件：")
        available = find_available_datasets()
        if available:
            for filepath, size in sorted(available, key=lambda x: x[1], reverse=True):
                print(f"  - {filepath} ({size:.1f} MB)")
            print(f"\n提示：可以使用 --dataset 参数指定其中一个文件，例如：")
            print(f"  --dataset {available[0][0]}")
        else:
            print("提示：请先运行训练脚本生成数据集")
        return
    
    dataset = load_dataset(args.dataset)
    
    # 限制样本数量（如果指定）
    if args.num_samples and args.num_samples < len(dataset):
        dataset = dataset[:args.num_samples]
        print(f"使用前 {args.num_samples} 个样本进行评估")
    
    # 加载模型
    print(f"\n加载模型: {args.checkpoint}")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用设备: {device}")
    
    checkpoint = torch.load(args.checkpoint, map_location=device)
    max_objects = checkpoint.get('max_objects', 10)
    use_attention = checkpoint.get('use_attention', True)
    
    model = NeuroSymbolicTranslator(
        max_objects=max_objects,
        num_relations=len(RELATION_NAMES),
        hidden_dim=256,
        backbone="resnet18",
        use_attention=use_attention
    ).to(device)
    
    model.load_state_dict(checkpoint['model_state_dict'])
    print(f"模型加载成功 (max_objects={max_objects}, use_attention={use_attention})")
    
    # 解析关系阈值
    relation_thresholds = None
    if args.relation_thresholds:
        relation_thresholds = {}
        for pair in args.relation_thresholds.split(','):
            if ':' in pair:
                rel_name, thresh = pair.split(':')
                relation_thresholds[rel_name.strip()] = float(thresh.strip())
        print(f"使用自适应阈值: {relation_thresholds}")
    else:
        # 使用默认的自适应阈值策略
        relation_thresholds = {
            'On': 0.5,      # On关系需要高阈值（减少假阳性）
            'LeftOf': 0.3,  # LeftOf关系使用中等阈值
            'CloseTo': 0.3, # CloseTo关系使用中等阈值
            'Clear': 0.3    # Clear关系使用中等阈值
        }
        print(f"使用默认自适应阈值策略: {relation_thresholds}")
    
    # 提取物体位置信息（如果可用）
    object_positions_list = None
    if args.use_spatial_validation:
        object_positions_list = []
        for item in dataset:
            if 'object_positions' in item:
                object_positions_list.append(item['object_positions'])
            else:
                # 如果没有位置信息，尝试从环境获取（需要重新生成）
                print("警告：数据集不包含物体位置信息，空间验证将被禁用")
                args.use_spatial_validation = False
                break
    
    # 评估
    results = evaluate_model(
        model, dataset, device, 
        threshold=args.threshold,
        relation_thresholds=relation_thresholds,
        use_spatial_validation=args.use_spatial_validation,
        object_positions_list=object_positions_list
    )
    
    # 打印结果
    print_results(results)
    
    # 保存结果（如果指定）
    if args.output:
        import json
        # 转换numpy类型为Python原生类型
        def convert_to_serializable(obj):
            if isinstance(obj, np.integer):
                return int(obj)
            elif isinstance(obj, np.floating):
                return float(obj)
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_to_serializable(item) for item in obj]
            return obj
        
        serializable_results = convert_to_serializable(results)
        with open(args.output, 'w') as f:
            json.dump(serializable_results, f, indent=2)
        print(f"\n评估结果已保存到: {args.output}")


if __name__ == "__main__":
    main()

