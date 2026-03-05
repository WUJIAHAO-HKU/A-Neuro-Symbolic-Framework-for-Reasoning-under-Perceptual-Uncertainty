#!/usr/bin/env python3
"""
其他神经符号方法基线
包括：NS-CL (Neural-Symbolic Concept Learning), 
      Neural-Symbolic VQA等方法的简化实现
"""

import torch
import torch.nn as nn
import numpy as np
from typing import List, Dict
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class NS_CLBaseline:
    """
    Neural-Symbolic Concept Learning (NS-CL) 基线
    基于概念学习的神经符号方法
    """
    
    def __init__(self, model_path: str = None):
        from models.neuro_symbolic_translator import NeuroSymbolicTranslator
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = NeuroSymbolicTranslator(num_objects=5, num_relations=5).to(self.device)
        
        if model_path and os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location=self.device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
        
        self.model.eval()
    
    def predict_symbols(self, image: np.ndarray) -> Dict[str, float]:
        """预测符号状态（使用概念学习）"""
        object_names = [f"obj_{i}" for i in range(5)]
        relation_names = ["On", "LeftOf", "CloseTo", "Touching", "Clear"]
        
        with torch.no_grad():
            symbols = self.model.predict_symbols(image, object_names, relation_names)
        
        # NS-CL特点：使用更严格的概念阈值
        # 只返回高置信度的概念
        filtered_symbols = {k: v for k, v in symbols.items() if v > 0.8}
        
        return filtered_symbols
    
    def evaluate(self, env, goal: List[str], num_trials: int = 30) -> Dict:
        """评估NS-CL方法"""
        from planning.pddl_planner import PDDLPlanner
        from utils.symbol_utils import symbols_to_pddl
        from experiments.enhanced_experiments import StatisticalAnalyzer
        
        planner = PDDLPlanner()
        object_names = [f"obj_{i}" for i in range(5)]
        
        results = []
        for trial in range(num_trials):
            env.randomize_scene(num_objects=5, object_names=object_names)
            rgb_img, _, _ = env.get_camera_image()
            
            symbols = self.predict_symbols(rgb_img)
            certain_symbols, _ = symbols_to_pddl(symbols, confidence_threshold=0.8)
            
            plan = planner.plan(certain_symbols, goal, object_names)
            
            results.append({
                'success': plan is not None and len(plan) > 0,
                'num_steps': len(plan) if plan else 0
            })
        
        return StatisticalAnalyzer.analyze_results(results)


class NeuralSymbolicVQABaseline:
    """
    Neural-Symbolic VQA 基线
    基于视觉问答的神经符号方法
    """
    
    def __init__(self, model_path: str = None):
        from models.neuro_symbolic_translator import NeuroSymbolicTranslator
        
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.model = NeuroSymbolicTranslator(num_objects=5, num_relations=5).to(self.device)
        
        if model_path and os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location=self.device)
            self.model.load_state_dict(checkpoint['model_state_dict'])
        
        self.model.eval()
    
    def answer_question(self, image: np.ndarray, question: str) -> float:
        """
        回答关于图像的问题（VQA风格）
        问题格式：如 "Is obj_0 on obj_1?"
        """
        object_names = [f"obj_{i}" for i in range(5)]
        relation_names = ["On", "LeftOf", "CloseTo", "Touching", "Clear"]
        
        with torch.no_grad():
            symbols = self.model.predict_symbols(image, object_names, relation_names)
        
        # 解析问题
        if "on" in question.lower():
            # 提取物体
            obj1 = "obj_0"  # 简化
            obj2 = "obj_1"
            predicate = f"On({obj1},{obj2})"
            return symbols.get(predicate, 0.0)
        
        return 0.0
    
    def evaluate(self, env, goal: List[str], num_trials: int = 30) -> Dict:
        """评估VQA方法"""
        from planning.pddl_planner import PDDLPlanner
        from utils.symbol_utils import symbols_to_pddl
        from experiments.enhanced_experiments import StatisticalAnalyzer
        
        planner = PDDLPlanner()
        object_names = [f"obj_{i}" for i in range(5)]
        
        results = []
        for trial in range(num_trials):
            env.randomize_scene(num_objects=5, object_names=object_names)
            rgb_img, _, _ = env.get_camera_image()
            
            # 使用VQA方式获取符号状态
            symbols = {}
            for obj1 in object_names:
                for obj2 in object_names:
                    if obj1 != obj2:
                        question = f"Is {obj1} on {obj2}?"
                        symbols[f"On({obj1},{obj2})"] = self.answer_question(rgb_img, question)
            
            certain_symbols, _ = symbols_to_pddl(symbols, confidence_threshold=0.7)
            plan = planner.plan(certain_symbols, goal, object_names)
            
            results.append({
                'success': plan is not None and len(plan) > 0,
                'num_steps': len(plan) if plan else 0
            })
        
        return StatisticalAnalyzer.analyze_results(results)

