#!/usr/bin/env python3
"""
概率图模型 - 建模谓词之间的依赖关系
使用马尔可夫随机场(MRF)来表示谓词之间的条件依赖性
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Tuple, Optional
import networkx as nx
import matplotlib.pyplot as plt
from scipy.special import expit  # sigmoid function


class PredicateDependencyGraph:
    """
    谓词依赖图
    建模谓词之间的条件依赖关系,如:
    - On(A,B) 和 Clear(B) 之间的互斥关系
    - On(A,B) 和 On(B,C) 之间的传递关系
    """
    
    def __init__(self, object_names: List[str], relation_names: List[str]):
        """
        Args:
            object_names: 物体名称列表
            relation_names: 关系名称列表
        """
        self.object_names = object_names
        self.relation_names = relation_names
        
        # 构建谓词列表
        self.predicates = self._build_predicates()
        self.predicate_to_idx = {p: i for i, p in enumerate(self.predicates)}
        
        # 构建依赖图
        self.graph = self._build_dependency_graph()
        
        # 学习的势函数参数
        self.pairwise_potentials = {}
        self._initialize_potentials()
    
    def _build_predicates(self) -> List[str]:
        """构建所有可能的谓词"""
        predicates = []
        
        for rel in self.relation_names:
            if rel in ['Clear', 'Graspable']:  # 一元谓词
                for obj in self.object_names:
                    predicates.append(f"{rel}({obj})")
            else:  # 二元谓词
                for obj1 in self.object_names:
                    for obj2 in self.object_names:
                        if obj1 != obj2:
                            predicates.append(f"{rel}({obj1},{obj2})")
        
        return predicates
    
    def _build_dependency_graph(self) -> nx.Graph:
        """构建谓词依赖图"""
        G = nx.Graph()
        
        # 添加所有谓词作为节点
        G.add_nodes_from(self.predicates)
        
        # 添加依赖边
        for pred1 in self.predicates:
            for pred2 in self.predicates:
                if pred1 < pred2:  # 避免重复
                    dependency_type = self._check_dependency(pred1, pred2)
                    if dependency_type:
                        G.add_edge(pred1, pred2, type=dependency_type)
        
        return G
    
    def _check_dependency(self, pred1: str, pred2: str) -> Optional[str]:
        """
        检查两个谓词之间的依赖关系
        
        Returns:
            依赖类型: 'mutex', 'implication', 'correlation', None
        """
        # 解析谓词
        rel1, args1 = self._parse_predicate(pred1)
        rel2, args2 = self._parse_predicate(pred2)
        
        # 规则1: On(A,B) 和 Clear(B) 互斥
        if rel1 == 'On' and rel2 == 'Clear':
            if len(args1) == 2 and len(args2) == 1:
                if args1[1] == args2[0]:  # On(A,B) 和 Clear(B)
                    return 'mutex'
        
        if rel1 == 'Clear' and rel2 == 'On':
            if len(args1) == 1 and len(args2) == 2:
                if args1[0] == args2[1]:  # Clear(B) 和 On(A,B)
                    return 'mutex'
        
        # 规则2: On(A,B) 和 On(B,C) 有传递相关性
        if rel1 == 'On' and rel2 == 'On':
            if len(args1) == 2 and len(args2) == 2:
                if args1[1] == args2[0]:  # On(A,B) 和 On(B,C)
                    return 'correlation'
        
        # 规则3: On(A,B) 蕴含 ¬On(B,A)
        if rel1 == 'On' and rel2 == 'On':
            if len(args1) == 2 and len(args2) == 2:
                if args1[0] == args2[1] and args1[1] == args2[0]:
                    return 'mutex'
        
        # 规则4: CloseTo 关系的对称性
        if rel1 == 'CloseTo' and rel2 == 'CloseTo':
            if len(args1) == 2 and len(args2) == 2:
                if args1[0] == args2[1] and args1[1] == args2[0]:
                    return 'correlation'
        
        # 规则5: On(A,B) 蕴含 Touching(A,B)
        if (rel1 == 'On' and rel2 == 'Touching') or (rel1 == 'Touching' and rel2 == 'On'):
            if len(args1) == 2 and len(args2) == 2:
                if args1[0] == args2[0] and args1[1] == args2[1]:
                    return 'implication'
        
        return None
    
    def _parse_predicate(self, predicate: str) -> Tuple[str, List[str]]:
        """解析谓词字符串"""
        if '(' not in predicate:
            return predicate, []
        
        rel = predicate[:predicate.index('(')]
        args_str = predicate[predicate.index('(')+1:predicate.index(')')]
        args = [arg.strip() for arg in args_str.split(',')]
        
        return rel, args
    
    def _initialize_potentials(self):
        """初始化势函数参数"""
        for edge in self.graph.edges(data=True):
            pred1, pred2, data = edge
            dep_type = data['type']
            
            # 根据依赖类型设置初始势函数
            if dep_type == 'mutex':
                # 互斥关系: φ(x1, x2) = exp(-λ * x1 * x2)
                self.pairwise_potentials[(pred1, pred2)] = {
                    'type': 'mutex',
                    'lambda': 5.0  # 强互斥
                }
            elif dep_type == 'implication':
                # 蕴含关系: φ(x1, x2) = exp(λ * x1 * (1-x2))
                self.pairwise_potentials[(pred1, pred2)] = {
                    'type': 'implication',
                    'lambda': 3.0
                }
            elif dep_type == 'correlation':
                # 相关关系: φ(x1, x2) = exp(λ * x1 * x2)
                self.pairwise_potentials[(pred1, pred2)] = {
                    'type': 'correlation',
                    'lambda': 2.0
                }
    
    def compute_pairwise_potential(self, pred1: str, pred2: str, 
                                   val1: float, val2: float) -> float:
        """
        计算两个谓词之间的势函数值
        
        Args:
            pred1, pred2: 谓词名称
            val1, val2: 谓词的概率值 [0, 1]
            
        Returns:
            势函数值
        """
        key = (pred1, pred2) if (pred1, pred2) in self.pairwise_potentials else (pred2, pred1)
        
        if key not in self.pairwise_potentials:
            return 0.0  # 无依赖
        
        potential_params = self.pairwise_potentials[key]
        dep_type = potential_params['type']
        lam = potential_params['lambda']
        
        if dep_type == 'mutex':
            # 互斥: 惩罚两者同时为真
            return -lam * val1 * val2
        elif dep_type == 'implication':
            # 蕴含: 惩罚 val1=1 但 val2=0 的情况
            return -lam * val1 * (1 - val2)
        elif dep_type == 'correlation':
            # 相关: 鼓励两者一致
            return lam * val1 * val2
        
        return 0.0
    
    def visualize_graph(self, output_path: str = 'theory/predicate_dependency_graph.png'):
        """可视化依赖图"""
        plt.figure(figsize=(20, 16))
        
        # 使用spring layout
        pos = nx.spring_layout(self.graph, k=2, iterations=50)
        
        # 根据依赖类型设置边的颜色
        edge_colors = []
        edge_styles = []
        for edge in self.graph.edges(data=True):
            dep_type = edge[2]['type']
            if dep_type == 'mutex':
                edge_colors.append('red')
                edge_styles.append('solid')
            elif dep_type == 'implication':
                edge_colors.append('blue')
                edge_styles.append('dashed')
            elif dep_type == 'correlation':
                edge_colors.append('green')
                edge_styles.append('dotted')
        
        # 绘制图
        nx.draw_networkx_nodes(self.graph, pos, node_size=100, node_color='lightblue')
        nx.draw_networkx_edges(self.graph, pos, edge_color=edge_colors, 
                              style=edge_styles, alpha=0.5)
        
        # 只标注部分节点(避免过于拥挤)
        sample_nodes = list(self.graph.nodes())[:20]
        labels = {node: node for node in sample_nodes}
        nx.draw_networkx_labels(self.graph, pos, labels, font_size=8)
        
        plt.title('Predicate Dependency Graph\nRed=Mutex, Blue=Implication, Green=Correlation', 
                 fontsize=14)
        plt.axis('off')
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"依赖图已保存到: {output_path}")
        print(f"节点数: {self.graph.number_of_nodes()}")
        print(f"边数: {self.graph.number_of_edges()}")


class MarkovRandomField:
    """
    马尔可夫随机场 - 用于不确定性传播
    考虑谓词之间的条件依赖性
    """
    
    def __init__(self, dependency_graph: PredicateDependencyGraph):
        """
        Args:
            dependency_graph: 谓词依赖图
        """
        self.dep_graph = dependency_graph
        self.predicates = dependency_graph.predicates
        self.n_predicates = len(self.predicates)
    
    def compute_energy(self, beliefs: Dict[str, float]) -> float:
        """
        计算配置的能量
        E(x) = -Σ_i φ_i(x_i) - Σ_{i,j} φ_{ij}(x_i, x_j)
        
        Args:
            beliefs: 谓词的信念状态 {predicate: probability}
            
        Returns:
            能量值
        """
        energy = 0.0
        
        # 一元势函数 (来自观测)
        for pred, prob in beliefs.items():
            # 使用log概率作为一元势
            if prob > 0 and prob < 1:
                energy -= prob * np.log(prob) + (1-prob) * np.log(1-prob)
        
        # 二元势函数 (来自依赖关系)
        for pred1, pred2 in self.dep_graph.pairwise_potentials.keys():
            if pred1 in beliefs and pred2 in beliefs:
                val1 = beliefs[pred1]
                val2 = beliefs[pred2]
                potential = self.dep_graph.compute_pairwise_potential(
                    pred1, pred2, val1, val2
                )
                energy -= potential
        
        return energy
    
    def belief_propagation(self, 
                          initial_beliefs: Dict[str, float],
                          max_iterations: int = 100,
                          convergence_threshold: float = 1e-4) -> Dict[str, float]:
        """
        使用置信传播算法推断边缘概率
        考虑谓词之间的依赖关系
        
        Args:
            initial_beliefs: 初始信念 (来自神经网络预测)
            max_iterations: 最大迭代次数
            convergence_threshold: 收敛阈值
            
        Returns:
            更新后的信念
        """
        # 初始化消息
        messages = {}
        for edge in self.dep_graph.graph.edges():
            messages[(edge[0], edge[1])] = 0.5
            messages[(edge[1], edge[0])] = 0.5
        
        beliefs = initial_beliefs.copy()
        
        for iteration in range(max_iterations):
            old_beliefs = beliefs.copy()
            
            # 更新消息
            new_messages = {}
            for pred_i in self.predicates:
                if pred_i not in beliefs:
                    continue
                
                # 获取邻居
                neighbors = list(self.dep_graph.graph.neighbors(pred_i))
                
                for pred_j in neighbors:
                    if pred_j not in beliefs:
                        continue
                    
                    # 计算从i到j的消息
                    # m_{i->j}(x_j) ∝ Σ_{x_i} φ(x_i) φ(x_i, x_j) Π_{k∈N(i)\j} m_{k->i}(x_i)
                    
                    # 简化实现: 使用均值场近似
                    incoming_messages = []
                    for pred_k in neighbors:
                        if pred_k != pred_j and (pred_k, pred_i) in messages:
                            incoming_messages.append(messages[(pred_k, pred_i)])
                    
                    # 计算消息
                    if incoming_messages:
                        avg_message = np.mean(incoming_messages)
                    else:
                        avg_message = beliefs[pred_i]
                    
                    # 考虑势函数
                    potential = self.dep_graph.compute_pairwise_potential(
                        pred_i, pred_j, avg_message, beliefs[pred_j]
                    )
                    
                    # 更新消息 (使用sigmoid保持在[0,1])
                    new_message = expit(potential)
                    new_messages[(pred_i, pred_j)] = new_message
            
            messages = new_messages
            
            # 更新信念
            for pred in self.predicates:
                if pred not in beliefs:
                    continue
                
                # 收集所有incoming messages
                incoming = []
                for neighbor in self.dep_graph.graph.neighbors(pred):
                    if (neighbor, pred) in messages:
                        incoming.append(messages[(neighbor, pred)])
                
                if incoming:
                    # 结合初始信念和消息
                    belief_update = initial_beliefs[pred] * 0.5 + np.mean(incoming) * 0.5
                    beliefs[pred] = np.clip(belief_update, 0.01, 0.99)
            
            # 检查收敛
            max_change = max(abs(beliefs.get(p, 0) - old_beliefs.get(p, 0)) 
                           for p in self.predicates if p in beliefs)
            
            if max_change < convergence_threshold:
                print(f"置信传播在第 {iteration+1} 次迭代后收敛")
                break
        
        return beliefs
    
    def compute_uncertainty(self, beliefs: Dict[str, float]) -> Dict[str, float]:
        """
        计算考虑依赖关系的不确定性
        使用条件熵: H(X_i | X_{N(i)})
        
        Args:
            beliefs: 信念状态
            
        Returns:
            每个谓词的不确定性
        """
        uncertainties = {}
        
        for pred in self.predicates:
            if pred not in beliefs:
                continue
            
            prob = beliefs[pred]
            
            # 基础熵
            if prob > 0 and prob < 1:
                base_entropy = -prob * np.log2(prob) - (1-prob) * np.log2(1-prob)
            else:
                base_entropy = 0.0
            
            # 考虑邻居的影响
            neighbors = list(self.dep_graph.graph.neighbors(pred))
            if neighbors:
                # 计算条件熵的近似
                neighbor_probs = [beliefs.get(n, 0.5) for n in neighbors]
                avg_neighbor_certainty = 1 - np.mean([
                    -p * np.log2(p) - (1-p) * np.log2(1-p) if 0 < p < 1 else 0
                    for p in neighbor_probs
                ])
                
                # 条件熵 ≈ 基础熵 * (1 - 邻居确定性)
                conditional_entropy = base_entropy * (1 - 0.3 * avg_neighbor_certainty)
            else:
                conditional_entropy = base_entropy
            
            uncertainties[pred] = conditional_entropy
        
        return uncertainties


def demonstrate_dependency_modeling():
    """演示依赖建模"""
    print("=" * 80)
    print("谓词依赖关系建模演示")
    print("=" * 80)
    
    # 创建依赖图
    object_names = ['obj_0', 'obj_1', 'obj_2']
    relation_names = ['On', 'Clear', 'CloseTo', 'Touching']
    
    dep_graph = PredicateDependencyGraph(object_names, relation_names)
    
    print(f"\n谓词总数: {len(dep_graph.predicates)}")
    print(f"依赖边数: {dep_graph.graph.number_of_edges()}")
    
    # 可视化
    dep_graph.visualize_graph()
    
    # 示例: 计算势函数
    print("\n示例势函数值:")
    print(f"On(obj_0,obj_1) 和 Clear(obj_1) (互斥):")
    potential = dep_graph.compute_pairwise_potential(
        'On(obj_0,obj_1)', 'Clear(obj_1)', 0.8, 0.7
    )
    print(f"  φ(0.8, 0.7) = {potential:.4f}")
    
    # 创建MRF
    mrf = MarkovRandomField(dep_graph)
    
    # 初始信念 (来自神经网络)
    initial_beliefs = {
        'On(obj_0,obj_1)': 0.85,
        'Clear(obj_1)': 0.60,  # 与On冲突
        'On(obj_1,obj_2)': 0.75,
        'Clear(obj_2)': 0.40,
        'Touching(obj_0,obj_1)': 0.70,
    }
    
    print("\n初始信念:")
    for pred, prob in initial_beliefs.items():
        print(f"  {pred}: {prob:.3f}")
    
    # 置信传播
    print("\n执行置信传播...")
    refined_beliefs = mrf.belief_propagation(initial_beliefs)
    
    print("\n精化后的信念:")
    for pred in initial_beliefs.keys():
        if pred in refined_beliefs:
            print(f"  {pred}: {initial_beliefs[pred]:.3f} -> {refined_beliefs[pred]:.3f}")
    
    # 计算不确定性
    uncertainties = mrf.compute_uncertainty(refined_beliefs)
    print("\n不确定性 (条件熵):")
    for pred in initial_beliefs.keys():
        if pred in uncertainties:
            print(f"  {pred}: {uncertainties[pred]:.4f}")


if __name__ == "__main__":
    demonstrate_dependency_modeling()


