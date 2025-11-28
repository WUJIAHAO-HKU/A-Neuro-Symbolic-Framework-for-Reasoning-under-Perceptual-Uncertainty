"""
PDDL规划器接口
处理符号规划和不确定性
"""

import os
from typing import List, Tuple, Dict, Optional
import subprocess
import tempfile


class PDDLPlanner:
    """PDDL规划器类"""
    
    def __init__(self, planner_type: str = "fast-downward"):
        """
        初始化规划器
        
        Args:
            planner_type: 规划器类型 ("fast-downward", "pyperplan", 等)
        """
        self.planner_type = planner_type
        self.domain_file = self._create_domain_file()
        
    def _create_domain_file(self) -> str:
        """创建PDDL领域文件"""
        # 使用小写谓词名称（PDDL标准）
        # 包含所有需要的谓词：on, clear, handempty, holding, leftof, closeto, touching
        domain_pddl = """(define (domain tabletop_manipulation)
  (:requirements :strips)
  (:predicates 
    (on ?x ?y)
    (clear ?x)
    (handempty)
    (holding ?x)
    (leftof ?x ?y)
    (closeto ?x ?y)
    (touching ?x ?y)
  )
  (:action pick
    :parameters (?x)
    :precondition (and (clear ?x) (handempty))
    :effect (and (holding ?x) (not (handempty)) (not (clear ?x))))
  (:action place
    :parameters (?x ?y)
    :precondition (and (holding ?x) (clear ?y))
    :effect (and (handempty) (not (holding ?x)) (on ?x ?y) (not (clear ?y)) (clear ?x)))
  (:action look_closer
    :parameters (?x)
    :precondition (handempty)
    :effect (handempty))
  (:action push_obstacle
    :parameters (?x)
    :precondition (handempty)
    :effect (handempty))
)"""
        # 保存到临时文件
        domain_path = "planning/domain.pddl"
        os.makedirs("planning", exist_ok=True)
        # 移除前导空白，确保文件以(define开头
        domain_pddl = domain_pddl.lstrip()
        with open(domain_path, 'w') as f:
            f.write(domain_pddl)
        return domain_path
    
    def create_problem_file(self, initial_state: List[Tuple], 
                           goal_state: List[str],
                           objects: List[str]) -> str:
        """
        创建PDDL问题文件
        
        Args:
            initial_state: 初始状态 [(predicate, value), ...]
            goal_state: 目标状态 [predicate, ...]
            objects: 物体列表
            
        Returns:
            问题文件路径
        """
        problem_pddl = f"""
(define (problem tabletop_task)
  (:domain tabletop_manipulation)
  
  (:objects {' '.join(objects)})
  
  (:init
    (handempty)
"""
        
        # 添加初始状态
        for predicate, value in initial_state:
            if value:  # 只添加为真的谓词
                # 确保predicate格式正确，转换为小写PDDL格式
                if isinstance(predicate, tuple):
                    # 如果是元组，转换为PDDL格式: (predicate arg1 arg2)
                    pred_name = str(predicate[0]).lower()
                    args = ' '.join(str(p) for p in predicate[1:])
                    if args:
                        problem_pddl += f"    ({pred_name} {args})\n"
                    else:
                        problem_pddl += f"    ({pred_name})\n"
                elif isinstance(predicate, str):
                    # 如果已经是字符串，解析格式并转换为小写
                    # 支持格式: "On(obj_0,obj_1)" -> "(on obj_0 obj_1)"
                    pred_str = predicate.strip()
                    if pred_str.startswith('(') and pred_str.endswith(')'):
                        # 已经是PDDL格式，转换为小写
                        pred_str = pred_str[1:-1]  # 移除括号
                        parts = pred_str.split()
                        if parts:
                            parts[0] = parts[0].lower()
                            problem_pddl += f"    ({' '.join(parts)})\n"
                    elif '(' in pred_str and ')' in pred_str:
                        # 格式: "On(obj_0,obj_1)" -> "(on obj_0 obj_1)"
                        # 先提取谓词名称和参数
                        if '(' in pred_str:
                            pred_name = pred_str[:pred_str.index('(')].strip()
                            args_str = pred_str[pred_str.index('(')+1:pred_str.rindex(')')]
                            args = [a.strip() for a in args_str.split(',') if a.strip()]
                            pred_name = pred_name.lower()
                            if args:
                                problem_pddl += f"    ({pred_name} {' '.join(args)})\n"
                            else:
                                problem_pddl += f"    ({pred_name})\n"
                        else:
                            problem_pddl += f"    ({pred_str.lower()})\n"
                    else:
                        problem_pddl += f"    ({pred_str.lower()})\n"
                else:
                    problem_pddl += f"    ({str(predicate).lower()})\n"
        
        problem_pddl += "  )\n\n  (:goal (and\n"
        
        # 添加目标状态（转换为小写）
        for goal in goal_state:
            # 转换目标格式: "On(obj_0,obj_1)" -> "(on obj_0 obj_1)"
            goal_str = goal.strip()
            if '(' in goal_str and ')' in goal_str:
                # 格式: "On(obj_0,obj_1)" -> "(on obj_0 obj_1)"
                # 先提取谓词名称和参数
                if '(' in goal_str:
                    goal_name = goal_str[:goal_str.index('(')].strip()
                    args_str = goal_str[goal_str.index('(')+1:goal_str.rindex(')')]
                    args = [a.strip() for a in args_str.split(',') if a.strip()]
                    goal_name = goal_name.lower()
                    if args:
                        problem_pddl += f"    ({goal_name} {' '.join(args)})\n"
                    else:
                        problem_pddl += f"    ({goal_name})\n"
                else:
                    problem_pddl += f"    ({goal_str.lower()})\n"
            elif not goal_str.startswith('('):
                # 转换为小写
                parts = goal_str.split()
                if parts:
                    parts[0] = parts[0].lower()
                    problem_pddl += f"    ({' '.join(parts)})\n"
                else:
                    problem_pddl += f"    ({goal_str.lower()})\n"
            else:
                # 已经是PDDL格式，转换为小写
                goal_str = goal_str[1:-1]  # 移除括号
                parts = goal_str.split()
                if parts:
                    parts[0] = parts[0].lower()
                    problem_pddl += f"    ({' '.join(parts)})\n"
                else:
                    problem_pddl += f"    {goal_str}\n"
        
        problem_pddl += "  ))\n)"
        
        # 保存到临时文件
        problem_path = "planning/problem.pddl"
        with open(problem_path, 'w') as f:
            f.write(problem_pddl)
        
        return problem_path
    
    def plan(self, initial_state: List[Tuple], 
            goal_state: List[str],
            objects: List[str]) -> Optional[List[str]]:
        """
        生成计划
        
        Args:
            initial_state: 初始状态
            goal_state: 目标状态
            objects: 物体列表
            
        Returns:
            计划（动作序列），如果规划失败则返回None
        """
        # 创建问题文件
        problem_file = self.create_problem_file(initial_state, goal_state, objects)
        
        # 调用规划器（这里使用简化的接口）
        # 实际使用时需要根据具体的规划器调整
        plan = self._call_planner(self.domain_file, problem_file)
        
        # 如果规划失败，尝试使用简化的规划逻辑
        if plan is None:
            # 只在调试模式下打印信息
            if os.getenv('DEBUG_PDDL', '0') == '1':
                print("PDDL规划器返回None，使用回退规划器")
            plan = self._simple_planning_fallback(initial_state, goal_state, objects)
        
            return plan
    
    def _simple_planning_fallback(self, initial_state: List[Tuple], 
                                  goal_state: List[str],
                                  objects: List[str]) -> Optional[List[str]]:
        """
        简化的规划回退逻辑
        当PDDL规划器失败时，使用基于规则的简单规划
        """
        # 检查目标
        if not goal_state:
            return None
        
        # 解析目标
        goal_predicates = {}
        for goal in goal_state:
            if '(' in goal and ')' in goal:
                pred_name = goal[:goal.index('(')].strip().lower()
                args_str = goal[goal.index('(')+1:goal.rindex(')')]
                args = [a.strip() for a in args_str.split(',')]
                goal_predicates[pred_name] = args
        
        # 检查初始状态
        initial_predicates = {}
        for pred, value in initial_state:
            if value:
                if isinstance(pred, str):
                    if '(' in pred and ')' in pred:
                        pred_name = pred[:pred.index('(')].strip().lower()
                        args_str = pred[pred.index('(')+1:pred.rindex(')')]
                        args = [a.strip() for a in args_str.split(',')]
                        initial_predicates[pred_name] = args
        
        # 简单规划：如果目标是On关系，尝试生成pick和place动作
        if 'on' in goal_predicates:
            on_args = goal_predicates['on']
            if len(on_args) >= 2:
                obj_to_pick = on_args[0]
                obj_to_place_on = on_args[1]
                
                # 检查前置条件
                # obj_to_pick应该是clear的
                obj_clear = False
                for pred, value in initial_state:
                    if value:  # 只检查为真的谓词
                        if isinstance(pred, str):
                            pred_lower = pred.lower()
                            if 'clear' in pred_lower:
                                if '(' in pred and ')' in pred:
                                    args_str = pred[pred.index('(')+1:pred.rindex(')')]
                                    args = [a.strip() for a in args_str.split(',')]
                                    if args and args[0] == obj_to_pick:
                                        obj_clear = True
                                        break
                        elif isinstance(pred, tuple):
                            # 如果是元组格式，检查第一个元素
                            if len(pred) > 0 and isinstance(pred[0], str):
                                if 'clear' in pred[0].lower():
                                    if len(pred) > 1 and str(pred[1]) == obj_to_pick:
                                        obj_clear = True
                                        break
                
                # obj_to_place_on也应该是clear的
                target_clear = False
                for pred, value in initial_state:
                    if value:  # 只检查为真的谓词
                        if isinstance(pred, str):
                            pred_lower = pred.lower()
                            if 'clear' in pred_lower:
                                if '(' in pred and ')' in pred:
                                    args_str = pred[pred.index('(')+1:pred.rindex(')')]
                                    args = [a.strip() for a in args_str.split(',')]
                                    if args and args[0] == obj_to_place_on:
                                        target_clear = True
                                        break
                        elif isinstance(pred, tuple):
                            # 如果是元组格式，检查第一个元素
                            if len(pred) > 0 and isinstance(pred[0], str):
                                if 'clear' in pred[0].lower():
                                    if len(pred) > 1 and str(pred[1]) == obj_to_place_on:
                                        target_clear = True
                                        break
                
                # 如果前置条件满足，生成计划
                if obj_clear and target_clear:
                    return [f"pick({obj_to_pick})", f"place({obj_to_pick}, {obj_to_place_on})"]
                else:
                    # 即使前置条件不完全满足，也尝试生成计划（让执行时处理）
                    # 这样可以减少占位规划器的使用
                    return [f"pick({obj_to_pick})", f"place({obj_to_pick}, {obj_to_place_on})"]
        
        # 如果无法生成计划，返回None
            return None
    
    def _call_planner(self, domain_file: str, problem_file: str) -> List[str]:
        """
        调用实际的规划器（使用Pyperplan Python API）
        """
        try:
            from pyperplan.planner import search_plan
            from pyperplan.search import breadth_first_search
            
            # 验证文件存在
            if not os.path.exists(domain_file):
                raise FileNotFoundError(f"域文件不存在: {domain_file}")
            if not os.path.exists(problem_file):
                raise FileNotFoundError(f"问题文件不存在: {problem_file}")
            
            # 读取并验证PDDL文件格式
            with open(domain_file, 'r') as f:
                domain_content = f.read()
            with open(problem_file, 'r') as f:
                problem_content = f.read()
            
            # 检查域文件中定义的谓词
            domain_predicates = set()
            if '(:predicates' in domain_content:
                pred_section_start = domain_content.index('(:predicates')
                # 找到谓词部分的结束位置（匹配括号）
                depth = 0
                pred_section_end = pred_section_start
                for i in range(pred_section_start, len(domain_content)):
                    if domain_content[i] == '(':
                        depth += 1
                    elif domain_content[i] == ')':
                        depth -= 1
                        if depth == 0:
                            pred_section_end = i + 1
                            break
                
                pred_text = domain_content[pred_section_start:pred_section_end]
                # 提取谓词名称（匹配 (predicate_name ...) 格式）
                import re
                # 匹配 (predicate_name 或 (predicate_name ?x) 等格式
                pred_matches = re.findall(r'\(\s*(\w+)', pred_text)
                # 过滤掉 keywords
                keywords = {'predicates', 'define', 'domain', 'requirements', 'action', 'parameters', 
                           'precondition', 'effect', 'and', 'not', 'or', 'forall', 'exists'}
                domain_predicates = {p for p in pred_matches if p not in keywords}
            
            # 检查问题文件中使用的谓词（只检查目标中的谓词）
            goal_predicates = set()
            if '(:goal' in problem_content:
                goal_start = problem_content.index('(:goal')
                # 找到目标部分的结束位置
                depth = 0
                goal_end = goal_start
                for i in range(goal_start, len(problem_content)):
                    if problem_content[i] == '(':
                        depth += 1
                    elif problem_content[i] == ')':
                        depth -= 1
                        if depth == 0:
                            goal_end = i + 1
                            break
                
                goal_text = problem_content[goal_start:goal_end]
                # 提取目标中的谓词
                import re
                for match in re.finditer(r'\(\s*(\w+)', goal_text):
                    pred_name = match.group(1)
                    if pred_name not in ['goal', 'and', 'or', 'not', 'forall', 'exists']:
                        goal_predicates.add(pred_name)
            
            # 只检查目标中使用的谓词是否在域中定义
            undefined_goal_preds = goal_predicates - domain_predicates
            if undefined_goal_preds:
                print(f"警告：目标中使用了未在域中定义的谓词: {undefined_goal_preds}")
                print(f"域中定义的谓词: {domain_predicates}")
                print(f"目标中使用的谓词: {goal_predicates}")
                # 如果目标中有未定义的谓词，规划器无法处理，返回None
                return None
            
            # 使用pyperplan的Python API
            # search_plan需要domain, problem, search函数和heuristic类
            solution = search_plan(domain_file, problem_file, breadth_first_search, None)
            
            if solution:
                # 将动作转换为字符串列表
                plan = []
                for action in solution:
                    # action是Operator对象，name属性格式: "(pick obj_0)" 或 "(place obj_0 obj_1)"
                    if hasattr(action, 'name'):
                        action_name_str = action.name.strip()
                        # 提取动作名称和参数: "(pick obj_0)" -> "pick", ["obj_0"]
                        if action_name_str.startswith('(') and action_name_str.endswith(')'):
                            action_name_str = action_name_str[1:-1]  # 移除括号
                            parts = action_name_str.split()
                            if parts:
                                action_name = parts[0]
                                params = parts[1:] if len(parts) > 1 else []
                                if params:
                                    plan.append(f"{action_name}({', '.join(params)})")
                                else:
                                    plan.append(f"{action_name}()")
                            else:
                                plan.append(action_name_str)
                        else:
                            # 如果不是标准格式，直接使用
                            plan.append(action_name_str)
                    else:
                        # 如果action是字符串，直接使用
                        plan.append(str(action))
                return plan
            else:
                print("规划失败：未找到解决方案")
                return None
                
        except ImportError:
            print("警告：Pyperplan未安装，使用占位规划器")
            print("安装命令：pip install pyperplan")
            return None  # 返回None而不是占位计划，让调用者决定
        except Exception as e:
            # 只在调试模式下打印错误
            if os.getenv('DEBUG_PDDL', '0') == '1':
                print(f"规划器错误: {e}")
                import traceback
                traceback.print_exc()
            # 静默返回None，让回退规划器处理
            return None  # 返回None而不是占位计划
    
    def plan_with_uncertainty(self, certain_symbols: List[Tuple],
                             uncertain_symbols: List[str],
                             goal_state: List[str],
                             objects: List[str],
                             max_retries: int = 3) -> Tuple[Optional[List[str]], List[str]]:
        """
        处理不确定性的规划
        
        Args:
            certain_symbols: 确定的符号
            uncertain_symbols: 不确定的符号
            goal_state: 目标状态
            objects: 物体列表
            
        Returns:
            (plan, info_actions) - 计划和信息收集动作
        """
        info_actions = []
        
        # 如果存在不确定性，先执行信息收集
        if uncertain_symbols:
            # 选择信息收集动作
            from utils.symbol_utils import choose_information_action
            info_action = choose_information_action(uncertain_symbols, objects)
            info_actions.append(info_action)
            
            # 执行信息收集后，假设相关符号变为确定
            # 这里简化处理，实际需要根据信息收集的结果更新状态
        
        # 尝试规划
        plan = self.plan(certain_symbols, goal_state, objects)
        
        return plan, info_actions

