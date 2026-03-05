#!/usr/bin/env python3
"""
YCB实验结果分析脚本
分析YCB综合实验的结果，生成详细的性能报告
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
from datetime import datetime
import argparse

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class YCBResultsAnalyzer:
    """YCB实验结果分析器"""
    
    def __init__(self, results_file: str):
        """
        初始化分析器
        
        Args:
            results_file: 结果JSON文件路径
        """
        self.results_file = results_file
        with open(results_file, 'r') as f:
            self.data = json.load(f)
        
        self.scenario = self.data['scenario']
        self.num_trials = self.data['num_trials']
        self.timestamp = self.data.get('timestamp', '')
    
    def analyze_method(self, method_name: str, method_data: Dict) -> Dict:
        """
        分析单个方法的性能
        
        Args:
            method_name: 方法名称
            method_data: 方法数据（包含results和analysis）
        
        Returns:
            分析结果字典
        """
        if 'analysis' in method_data:
            analysis = method_data['analysis']
        else:
            # 如果没有analysis，从results计算
            results = method_data.get('results', [])
            if not results:
                return {}
            
            success_rates = [r.get('success', False) for r in results]
            num_steps = [r.get('num_steps', 0) for r in results if r.get('success', False)]
            
            analysis = {
                'mean_success_rate': np.mean(success_rates),
                'std_success_rate': np.std(success_rates),
                'mean_steps': np.mean(num_steps) if num_steps else 0,
                'std_steps': np.std(num_steps) if num_steps else 0,
                'num_trials': len(results),
                'num_successes': sum(success_rates)
            }
        
        return {
            'method': method_name,
            'success_rate': analysis.get('mean_success_rate', 0),
            'success_rate_std': analysis.get('std_success_rate', 0),
            'success_rate_ci': analysis.get('success_rate_ci', [0, 0]),
            'avg_steps': analysis.get('mean_steps', 0),
            'std_steps': analysis.get('std_steps', 0),
            'num_trials': analysis.get('num_trials', 0),
            'num_successes': analysis.get('num_successes', 0),
            'num_failures': analysis.get('num_trials', 0) - analysis.get('num_successes', 0)
        }
    
    def generate_report(self) -> str:
        """
        生成详细的分析报告
        
        Returns:
            报告字符串
        """
        report = []
        report.append("=" * 80)
        report.append("YCB Comprehensive Experiment Results Analysis")
        report.append("=" * 80)
        report.append(f"\nScenario: {self.scenario['name']}")
        report.append(f"Goal: {', '.join(self.scenario['goal'])}")
        report.append(f"Number of Objects: {self.scenario['num_objects']}")
        report.append(f"Object Set: {self.data['object_set']}")
        report.append(f"Number of Trials: {self.num_trials}")
        report.append(f"Timestamp: {self.timestamp}")
        report.append("\n" + "=" * 80)
        
        # 1. 我们的方法
        report.append("\n[1] Our Method (Neuro-Symbolic with Information Gathering)")
        report.append("-" * 80)
        if 'our_method' in self.data:
            our_analysis = self.analyze_method('Our Method', self.data['our_method'])
            report.append(f"Success Rate: {our_analysis['success_rate']:.2%} "
                         f"(±{our_analysis['success_rate_std']:.2%})")
            report.append(f"95% Confidence Interval: "
                         f"[{our_analysis['success_rate_ci'][0]:.2%}, "
                         f"{our_analysis['success_rate_ci'][1]:.2%}]")
            report.append(f"Average Steps: {our_analysis['avg_steps']:.2f} "
                         f"(±{our_analysis['std_steps']:.2f})")
            report.append(f"Successes: {our_analysis['num_successes']}/{our_analysis['num_trials']}")
        
        # 2. 消融实验
        report.append("\n[2] Ablation Studies")
        report.append("-" * 80)
        
        if 'ablation_studies' in self.data:
            ablations = self.data['ablation_studies']
            
            # 无信息收集
            if 'no_info_gathering' in ablations:
                no_info = self.analyze_method('No Information Gathering', 
                                            {'analysis': ablations['no_info_gathering']})
                report.append(f"\n2.1 No Information Gathering:")
                report.append(f"  Success Rate: {no_info['success_rate']:.2%} "
                             f"(±{no_info['success_rate_std']:.2%})")
                report.append(f"  Average Steps: {no_info['avg_steps']:.2f}")
                if 'our_method' in self.data:
                    our_analysis = self.analyze_method('Our Method', self.data['our_method'])
                    improvement = (our_analysis['success_rate'] - no_info['success_rate']) * 100
                    report.append(f"  Improvement with Info Gathering: +{improvement:.1f}%")
            
            # 不同置信度阈值
            if 'confidence_thresholds' in ablations:
                report.append(f"\n2.2 Confidence Threshold Analysis:")
                thresholds = ablations['confidence_thresholds']
                for key, threshold_data in sorted(thresholds.items()):
                    if 'analysis' in threshold_data:
                        threshold_analysis = self.analyze_method(key, threshold_data)
                        threshold_val = key.replace('threshold_', '')
                        report.append(f"  Threshold {threshold_val}: "
                                   f"{threshold_analysis['success_rate']:.2%} "
                                   f"(±{threshold_analysis['success_rate_std']:.2%})")
        
        # 3. 基线方法
        report.append("\n[3] Baseline Methods")
        report.append("-" * 80)
        
        if 'baselines' in self.data:
            baselines = self.data['baselines']
            
            baseline_names = {
                'perfect_perception': 'Perfect Perception',
                'neural_end_to_end': 'Neural End-to-End',
                'traditional_planner': 'Traditional Planner'
            }
            
            for key, name in baseline_names.items():
                if key in baselines:
                    baseline_analysis = self.analyze_method(name, 
                                                          {'analysis': baselines[key]})
                    report.append(f"\n3.{list(baseline_names.keys()).index(key) + 1} {name}:")
                    report.append(f"  Success Rate: {baseline_analysis['success_rate']:.2%} "
                                 f"(±{baseline_analysis['success_rate_std']:.2%})")
                    report.append(f"  Average Steps: {baseline_analysis['avg_steps']:.2f}")
                    
                    if 'our_method' in self.data:
                        our_analysis = self.analyze_method('Our Method', self.data['our_method'])
                        diff = (our_analysis['success_rate'] - baseline_analysis['success_rate']) * 100
                        report.append(f"  vs Our Method: {diff:+.1f}%")
        
        # 4. 统计分析
        report.append("\n[4] Statistical Analysis")
        report.append("-" * 80)
        
        if 'statistical_tests' in self.data:
            stats = self.data['statistical_tests']
            for test_name, test_result in stats.items():
                report.append(f"\n{test_name.replace('_', ' ').title()}:")
                if 'p_value' in test_result:
                    report.append(f"  p-value: {test_result['p_value']:.4f}")
                if 't_statistic' in test_result:
                    report.append(f"  t-statistic: {test_result['t_statistic']:.4f}")
                if 'significant' in test_result:
                    significance = "Significant" if test_result['significant'] else "Not Significant"
                    report.append(f"  Significance: {significance}")
        
        # 5. 总结
        report.append("\n" + "=" * 80)
        report.append("Summary")
        report.append("=" * 80)
        
        if 'our_method' in self.data:
            our_analysis = self.analyze_method('Our Method', self.data['our_method'])
            report.append(f"\nOur Method achieved {our_analysis['success_rate']:.1%} success rate "
                         f"on {self.scenario['name']} scenario with {self.num_trials} trials.")
            
            if 'ablation_studies' in self.data and 'no_info_gathering' in self.data['ablation_studies']:
                no_info = self.analyze_method('No Information Gathering', 
                                            {'analysis': self.data['ablation_studies']['no_info_gathering']})
                improvement = (our_analysis['success_rate'] - no_info['success_rate']) * 100
                report.append(f"Information gathering provides {improvement:.1f}% improvement "
                             f"over no information gathering ({no_info['success_rate']:.1%}).")
        
        report.append("\n" + "=" * 80)
        
        return "\n".join(report)
    
    def export_summary_table(self) -> Dict:
        """
        导出摘要表格数据（用于LaTeX表格）
        
        Returns:
            摘要数据字典
        """
        summary = {
            'scenario': self.scenario['name'],
            'num_trials': self.num_trials,
            'methods': {}
        }
        
        # 我们的方法
        if 'our_method' in self.data:
            our_analysis = self.analyze_method('Our Method', self.data['our_method'])
            summary['methods']['Our Method'] = our_analysis
        
        # 消融实验
        if 'ablation_studies' in self.data:
            ablations = self.data['ablation_studies']
            if 'no_info_gathering' in ablations:
                no_info = self.analyze_method('No Info Gathering', 
                                            {'analysis': ablations['no_info_gathering']})
                summary['methods']['No Info Gathering'] = no_info
        
        # 基线方法
        if 'baselines' in self.data:
            baselines = self.data['baselines']
            baseline_names = {
                'perfect_perception': 'Perfect Perception',
                'neural_end_to_end': 'Neural End-to-End',
                'traditional_planner': 'Traditional Planner'
            }
            
            for key, name in baseline_names.items():
                if key in baselines:
                    baseline_analysis = self.analyze_method(name, 
                                                          {'analysis': baselines[key]})
                    summary['methods'][name] = baseline_analysis
        
        return summary


def main():
    parser = argparse.ArgumentParser(description='Analyze YCB experiment results')
    parser.add_argument('--input', type=str, required=True,
                       help='Input JSON results file')
    parser.add_argument('--output', type=str, default=None,
                       help='Output report file (default: print to stdout)')
    parser.add_argument('--format', type=str, choices=['text', 'json'], default='text',
                       help='Output format')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"Error: Results file not found: {args.input}")
        sys.exit(1)
    
    analyzer = YCBResultsAnalyzer(args.input)
    
    if args.format == 'text':
        report = analyzer.generate_report()
        if args.output:
            with open(args.output, 'w') as f:
                f.write(report)
            print(f"✓ Report saved to: {args.output}")
        else:
            print(report)
    elif args.format == 'json':
        summary = analyzer.export_summary_table()
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(summary, f, indent=2)
            print(f"✓ Summary saved to: {args.output}")
        else:
            print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()

