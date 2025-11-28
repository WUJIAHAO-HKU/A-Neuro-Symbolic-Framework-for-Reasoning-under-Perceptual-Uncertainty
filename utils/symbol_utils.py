#!/usr/bin/env python3
"""
符号处理工具函数
"""

from typing import Dict, List, Tuple, Optional


def symbols_to_pddl(symbols: Dict[str, float], 
                    confidence_threshold: float = 0.7) -> Tuple[List[str], List[str]]:
    """
    将符号字典转换为PDDL格式，并根据置信度分为确定和不确定符号
    
    Args:
        symbols: 符号字典 {predicate: confidence}
        confidence_threshold: 置信度阈值
        
    Returns:
        (certain_symbols, uncertain_symbols): 确定和不确定的符号列表
    """
    certain_symbols = []
    uncertain_symbols = []
    
    for predicate, confidence in symbols.items():
        if confidence >= confidence_threshold:
            certain_symbols.append(predicate)
        elif confidence >= 0.3:  # 不太确定但也不能完全忽略
            uncertain_symbols.append(predicate)
    
    return certain_symbols, uncertain_symbols


def pddl_to_symbols(pddl_predicates: List[str]) -> Dict[str, float]:
    """
    将PDDL谓词列表转换为符号字典
    
    Args:
        pddl_predicates: PDDL谓词列表
        
    Returns:
        符号字典 {predicate: confidence}
    """
    symbols = {}
    for predicate in pddl_predicates:
        symbols[predicate] = 1.0  # PDDL谓词默认置信度为1.0
    
    return symbols


def merge_symbols(symbols1: Dict[str, float], 
                  symbols2: Dict[str, float],
                  weight1: float = 0.5,
                  weight2: float = 0.5) -> Dict[str, float]:
    """
    合并两个符号字典
    
    Args:
        symbols1: 第一个符号字典
        symbols2: 第二个符号字典
        weight1: 第一个字典的权重
        weight2: 第二个字典的权重
        
    Returns:
        合并后的符号字典
    """
    merged = {}
    
    all_keys = set(symbols1.keys()) | set(symbols2.keys())
    
    for key in all_keys:
        val1 = symbols1.get(key, 0.0)
        val2 = symbols2.get(key, 0.0)
        merged[key] = weight1 * val1 + weight2 * val2
    
    return merged


def filter_contradictions(symbols: Dict[str, float], 
                         threshold: float = 0.5) -> Dict[str, float]:
    """
    过滤矛盾的符号
    
    例如：如果 On(A,B) 和 On(B,A) 同时存在，保留置信度更高的
    
    Args:
        symbols: 符号字典
        threshold: 最小置信度阈值
        
    Returns:
        过滤后的符号字典
    """
    filtered = {}
    
    # 检查On关系的矛盾
    on_relations = {}
    for predicate, confidence in symbols.items():
        if predicate.startswith('On(') and confidence >= threshold:
            # 解析 On(obj1,obj2)
            content = predicate[3:-1]  # 去掉 'On(' 和 ')'
            parts = content.split(',')
            if len(parts) == 2:
                obj1, obj2 = parts[0].strip(), parts[1].strip()
                pair = tuple(sorted([obj1, obj2]))
                
                if pair not in on_relations:
                    on_relations[pair] = []
                on_relations[pair].append((predicate, confidence))
    
    # 对每对物体，只保留置信度最高的关系
    for pair, relations in on_relations.items():
        if len(relations) > 1:
            best = max(relations, key=lambda x: x[1])
            filtered[best[0]] = best[1]
        else:
            filtered[relations[0][0]] = relations[0][1]
    
    # 添加其他非On关系
    for predicate, confidence in symbols.items():
        if not predicate.startswith('On(') and confidence >= threshold:
            filtered[predicate] = confidence
    
    return filtered


def compute_symbol_accuracy(predicted: Dict[str, float], 
                           ground_truth: Dict[str, float],
                           threshold: float = 0.5) -> Dict[str, float]:
    """
    计算符号预测的准确率
    
    Args:
        predicted: 预测的符号字典
        ground_truth: 真实的符号字典
        threshold: 二值化阈值
        
    Returns:
        准确率指标字典
    """
    # 二值化
    pred_binary = {k: 1 if v >= threshold else 0 for k, v in predicted.items()}
    gt_binary = {k: 1 if v >= threshold else 0 for k, v in ground_truth.items()}
    
    # 获取所有谓词
    all_predicates = set(pred_binary.keys()) | set(gt_binary.keys())
    
    # 计算TP, FP, TN, FN
    tp = sum(1 for p in all_predicates 
            if pred_binary.get(p, 0) == 1 and gt_binary.get(p, 0) == 1)
    fp = sum(1 for p in all_predicates 
            if pred_binary.get(p, 0) == 1 and gt_binary.get(p, 0) == 0)
    tn = sum(1 for p in all_predicates 
            if pred_binary.get(p, 0) == 0 and gt_binary.get(p, 0) == 0)
    fn = sum(1 for p in all_predicates 
            if pred_binary.get(p, 0) == 0 and gt_binary.get(p, 0) == 1)
    
    # 计算指标
    accuracy = (tp + tn) / len(all_predicates) if all_predicates else 0.0
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    
    return {
        'accuracy': accuracy,
        'precision': precision,
        'recall': recall,
        'f1': f1,
        'tp': tp,
        'fp': fp,
        'tn': tn,
        'fn': fn
    }


def choose_information_action(uncertain_symbols: List[str], 
                             object_names: List[str]) -> Optional[str]:
    """
    选择信息收集动作来减少不确定性
    
    Args:
        uncertain_symbols: 不确定的符号列表
        object_names: 物体名称列表
        
    Returns:
        信息收集动作字符串,如果没有需要收集的信息则返回None
    """
    if not uncertain_symbols:
        return None
    
    # 简化实现:选择第一个不确定的符号相关的物体进行观察
    for symbol in uncertain_symbols:
        if '(' in symbol:
            # 提取物体名称
            content = symbol[symbol.index('(')+1:symbol.index(')')]
            objects = [obj.strip() for obj in content.split(',')]
            
            # 返回观察动作
            if objects:
                return f"observe({objects[0]})"
    
    return None


def symbols_to_natural_language(symbols: Dict[str, float], 
                               threshold: float = 0.7) -> List[str]:
    """
    将符号转换为自然语言描述
    
    Args:
        symbols: 符号字典
        threshold: 置信度阈值
        
    Returns:
        自然语言描述列表
    """
    descriptions = []
    
    for predicate, confidence in symbols.items():
        if confidence >= threshold:
            # 解析谓词
            if '(' in predicate:
                pred_name = predicate[:predicate.index('(')]
                args = predicate[predicate.index('(')+1:-1].split(',')
                args = [arg.strip() for arg in args]
                
                if pred_name == 'On' and len(args) == 2:
                    descriptions.append(f"{args[0]} 在 {args[1]} 上面 (置信度: {confidence:.2f})")
                elif pred_name == 'LeftOf' and len(args) == 2:
                    descriptions.append(f"{args[0]} 在 {args[1]} 左边 (置信度: {confidence:.2f})")
                elif pred_name == 'CloseTo' and len(args) == 2:
                    descriptions.append(f"{args[0]} 靠近 {args[1]} (置信度: {confidence:.2f})")
                elif pred_name == 'Clear' and len(args) == 1:
                    descriptions.append(f"{args[0]} 是清空的 (置信度: {confidence:.2f})")
                elif pred_name == 'Touching' and len(args) == 2:
                    descriptions.append(f"{args[0]} 接触 {args[1]} (置信度: {confidence:.2f})")
                else:
                    descriptions.append(f"{predicate} (置信度: {confidence:.2f})")
    
    return descriptions


if __name__ == "__main__":
    # 测试
    symbols = {
        'On(obj_0,obj_1)': 0.9,
        'On(obj_1,obj_0)': 0.3,  # 矛盾
        'Clear(obj_2)': 0.8,
        'LeftOf(obj_0,obj_2)': 0.6,
        'CloseTo(obj_1,obj_2)': 0.4
    }
    
    print("原始符号:")
    for k, v in symbols.items():
        print(f"  {k}: {v:.2f}")
    
    print("\n转换为PDDL:")
    certain, uncertain = symbols_to_pddl(symbols, confidence_threshold=0.7)
    print(f"  确定符号: {certain}")
    print(f"  不确定符号: {uncertain}")
    
    print("\n过滤矛盾:")
    filtered = filter_contradictions(symbols)
    for k, v in filtered.items():
        print(f"  {k}: {v:.2f}")
    
    print("\n自然语言描述:")
    descriptions = symbols_to_natural_language(symbols)
    for desc in descriptions:
        print(f"  - {desc}")
