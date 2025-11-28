#!/usr/bin/env python3
"""
使用YCB对象运行实验

这个脚本使用真实的YCB对象数据集运行实验，
以验证系统在标准基准数据集上的性能。
"""

import sys
import os
import json
import numpy as np
from typing import List, Dict
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# YCB对象预设集合
YCB_OBJECT_SETS = {
    'basic_stack': {
        'name': '基础堆叠',
        'description': '适合测试基本堆叠和操作能力的6个对象',
        'objects': [
            "002_master_chef_can",      # 圆柱形罐头
            "003_cracker_box",          # 长方体盒子
            "004_sugar_box",            # 长方体盒子
            "005_tomato_soup_can",      # 圆柱形罐头
            "009_gelatin_box",          # 小盒子
            "024_bowl"                  # 碗（作为容器）
        ]
    },
    'complex_manipulation': {
        'name': '复杂操作',
        'description': '包含不同形状和大小的8个物体',
        'objects': [
            "002_master_chef_can",      # 大罐头
            "003_cracker_box",          # 大盒子
            "006_mustard_bottle",       # 瓶子（有把手）
            "009_gelatin_box",          # 小盒子
            "011_banana",               # 不规则形状（香蕉）
            "024_bowl",                 # 碗
            "025_mug",                  # 杯子（有把手）
            "037_scissors"              # 工具（复杂形状）
        ]
    },
    'diversity_test': {
        'name': '多样性测试',
        'description': '测试系统对不同类型物体的泛化能力',
        'objects': [
            "002_master_chef_can",      # 金属罐头
            "003_cracker_box",          # 纸盒
            "006_mustard_bottle",       # 塑料瓶
            "011_banana",               # 水果（不规则）
            "013_apple",                # 水果（球形）
            "024_bowl",                 # 陶瓷碗
            "025_mug",                  # 陶瓷杯
            "026_sponge",               # 软质材料
            "035_power_drill",          # 工具（复杂）
            "037_scissors"              # 工具（对称）
        ]
    }
}


class YCBExperimentRunner:
    """YCB实验运行器"""
    
    def __init__(self, ycb_objects_dir: str = "ycb_objects"):
        """
        初始化YCB实验运行器
        
        Args:
            ycb_objects_dir: YCB对象目录
        """
        self.ycb_objects_dir = ycb_objects_dir
        self.verify_ycb_objects()
    
    def verify_ycb_objects(self):
        """验证YCB对象是否已下载"""
        if not os.path.exists(self.ycb_objects_dir):
            print(f"警告: YCB对象目录不存在: {self.ycb_objects_dir}")
            print("请先运行: python3 scripts/download_ycb_objects.py --preset basic_stack")
            return False
        
        # 检查是否有对象
        objects = [d for d in os.listdir(self.ycb_objects_dir) 
                  if os.path.isdir(os.path.join(self.ycb_objects_dir, d))]
        
        if not objects:
            print(f"警告: YCB对象目录为空: {self.ycb_objects_dir}")
            return False
        
        print(f"✓ 找到 {len(objects)} 个YCB对象")
        return True
    
    def check_object_availability(self, object_names: List[str]) -> Dict:
        """
        检查对象是否可用
        
        Args:
            object_names: 对象名称列表
        
        Returns:
            可用性字典
        """
        availability = {
            'available': [],
            'missing': []
        }
        
        for obj_name in object_names:
            obj_path = os.path.join(self.ycb_objects_dir, obj_name)
            if os.path.exists(obj_path):
                availability['available'].append(obj_name)
            else:
                availability['missing'].append(obj_name)
        
        return availability
    
    def run_scenario_with_ycb(self, 
                              scenario_name: str,
                              ycb_objects: List[str],
                              num_trials: int = 30) -> Dict:
        """
        使用YCB对象运行场景实验
        
        Args:
            scenario_name: 场景名称
            ycb_objects: YCB对象列表
            num_trials: 试验次数
        
        Returns:
            实验结果
        """
        print(f"\n{'='*60}")
        print(f"运行YCB实验: {scenario_name}")
        print(f"{'='*60}")
        print(f"对象数量: {len(ycb_objects)}")
        print(f"试验次数: {num_trials}")
        print(f"{'='*60}\n")
        
        # 检查对象可用性
        availability = self.check_object_availability(ycb_objects)
        
        if availability['missing']:
            print(f"警告: 以下对象未找到:")
            for obj in availability['missing']:
                print(f"  - {obj}")
            print(f"\n请运行以下命令下载缺失的对象:")
            print(f"python3 scripts/download_ycb_objects.py --objects {' '.join(availability['missing'])}")
            
            if not availability['available']:
                print("\n错误: 没有可用的对象，无法运行实验")
                return {}
            
            print(f"\n将使用 {len(availability['available'])} 个可用对象继续实验...")
            ycb_objects = availability['available']
        
        # 运行实验（这里需要集成实际的实验代码）
        results = {
            'scenario': scenario_name,
            'ycb_objects': ycb_objects,
            'num_trials': num_trials,
            'timestamp': datetime.now().isoformat(),
            'trials': []
        }
        
        # TODO: 集成实际的实验运行代码
        # 这里需要修改environment和planner以支持YCB对象
        
        print("\n注意: 实际实验运行需要集成YCB对象加载功能")
        print("当前返回模拟结果用于测试框架")
        
        # 模拟实验结果（实际使用时需要替换）
        success_count = 0
        for trial_idx in range(num_trials):
            # 模拟试验结果
            success = np.random.random() > 0.3  # 70%成功率（模拟）
            
            trial_result = {
                'trial_id': trial_idx,
                'success': success,
                'steps': np.random.randint(5, 15),
                'info_gathering_actions': np.random.randint(0, 3)
            }
            
            results['trials'].append(trial_result)
            
            if success:
                success_count += 1
            
            if (trial_idx + 1) % 10 == 0:
                print(f"完成 {trial_idx + 1}/{num_trials} 次试验...")
        
        # 计算统计信息
        results['success_rate'] = success_count / num_trials
        results['avg_steps'] = np.mean([t['steps'] for t in results['trials']])
        results['avg_info_gathering'] = np.mean([t['info_gathering_actions'] for t in results['trials']])
        
        print(f"\n{'='*60}")
        print(f"实验结果")
        print(f"{'='*60}")
        print(f"成功率: {results['success_rate']:.2%}")
        print(f"平均步数: {results['avg_steps']:.2f}")
        print(f"平均信息收集动作: {results['avg_info_gathering']:.2f}")
        print(f"{'='*60}\n")
        
        return results
    
    def compare_with_synthetic(self, 
                               ycb_results: Dict,
                               synthetic_results: Dict) -> Dict:
        """
        对比YCB和合成数据的结果
        
        Args:
            ycb_results: YCB实验结果
            synthetic_results: 合成数据实验结果
        
        Returns:
            对比分析
        """
        comparison = {
            'ycb_success_rate': ycb_results.get('success_rate', 0),
            'synthetic_success_rate': synthetic_results.get('success_rate', 0),
            'difference': ycb_results.get('success_rate', 0) - synthetic_results.get('success_rate', 0),
            'ycb_avg_steps': ycb_results.get('avg_steps', 0),
            'synthetic_avg_steps': synthetic_results.get('avg_steps', 0)
        }
        
        print(f"\n{'='*60}")
        print(f"YCB vs 合成数据对比")
        print(f"{'='*60}")
        print(f"成功率:")
        print(f"  YCB: {comparison['ycb_success_rate']:.2%}")
        print(f"  合成: {comparison['synthetic_success_rate']:.2%}")
        print(f"  差异: {comparison['difference']:.2%}")
        print(f"\n平均步数:")
        print(f"  YCB: {comparison['ycb_avg_steps']:.2f}")
        print(f"  合成: {comparison['synthetic_avg_steps']:.2f}")
        print(f"{'='*60}\n")
        
        return comparison
    
    def save_results(self, results: Dict, output_file: str):
        """保存实验结果"""
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        with open(output_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"✓ 结果已保存到: {output_file}")


def run_ycb_experiments(object_set: str = 'basic_stack',
                       num_trials: int = 30,
                       output_dir: str = 'results/ycb_experiments'):
    """
    运行YCB对象实验
    
    Args:
        object_set: 对象集合名称
        num_trials: 试验次数
        output_dir: 输出目录
    """
    # 获取对象集合
    if object_set not in YCB_OBJECT_SETS:
        print(f"错误: 未知的对象集合 '{object_set}'")
        print(f"可用的集合: {list(YCB_OBJECT_SETS.keys())}")
        return
    
    object_set_info = YCB_OBJECT_SETS[object_set]
    
    print(f"\n{'='*60}")
    print(f"YCB实验配置")
    print(f"{'='*60}")
    print(f"对象集合: {object_set_info['name']}")
    print(f"描述: {object_set_info['description']}")
    print(f"对象数量: {len(object_set_info['objects'])}")
    print(f"试验次数: {num_trials}")
    print(f"{'='*60}\n")
    
    print("对象列表:")
    for i, obj in enumerate(object_set_info['objects'], 1):
        print(f"  {i}. {obj}")
    print()
    
    # 创建实验运行器
    runner = YCBExperimentRunner()
    
    # 运行实验
    results = runner.run_scenario_with_ycb(
        scenario_name='simple_stack',
        ycb_objects=object_set_info['objects'],
        num_trials=num_trials
    )
    
    # 保存结果
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join(output_dir, f"ycb_{object_set}_{timestamp}.json")
    runner.save_results(results, output_file)
    
    return results


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description='使用YCB对象运行实验',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 运行基础堆叠实验
  python3 run_ycb_experiments.py --object_set basic_stack --num_trials 30
  
  # 运行复杂操作实验
  python3 run_ycb_experiments.py --object_set complex_manipulation --num_trials 50
  
  # 运行多样性测试
  python3 run_ycb_experiments.py --object_set diversity_test --num_trials 50
  
  # 列出可用的对象集合
  python3 run_ycb_experiments.py --list
        """
    )
    
    parser.add_argument('--object_set', type=str, default='basic_stack',
                       choices=list(YCB_OBJECT_SETS.keys()),
                       help='YCB对象集合')
    parser.add_argument('--num_trials', type=int, default=30,
                       help='试验次数')
    parser.add_argument('--output_dir', type=str, default='results/ycb_experiments',
                       help='输出目录')
    parser.add_argument('--list', action='store_true',
                       help='列出可用的对象集合')
    
    args = parser.parse_args()
    
    # 列出对象集合
    if args.list:
        print("\n可用的YCB对象集合:\n")
        for set_name, set_info in YCB_OBJECT_SETS.items():
            print(f"{set_name}:")
            print(f"  名称: {set_info['name']}")
            print(f"  描述: {set_info['description']}")
            print(f"  对象数量: {len(set_info['objects'])}")
            print(f"  对象列表:")
            for obj in set_info['objects']:
                print(f"    - {obj}")
            print()
        return
    
    # 运行实验
    run_ycb_experiments(
        object_set=args.object_set,
        num_trials=args.num_trials,
        output_dir=args.output_dir
    )


if __name__ == "__main__":
    main()

