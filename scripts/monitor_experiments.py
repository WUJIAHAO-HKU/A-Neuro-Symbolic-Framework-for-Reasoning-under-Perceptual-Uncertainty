#!/usr/bin/env python3
"""
实验进度监控脚本
实时显示实验运行状态和进度
"""

import os
import json
import glob
from pathlib import Path
from datetime import datetime
import time


def monitor_experiments():
    """监控实验进度"""
    results_dir = "experiments/results"
    
    print("="*70)
    print("EXPERIMENT MONITOR")
    print("="*70)
    
    # 查找所有综合实验结果
    comprehensive_files = sorted(
        glob.glob(f"{results_dir}/comprehensive_*.json"),
        key=os.path.getmtime,
        reverse=True
    )
    
    if not comprehensive_files:
        print("No comprehensive experiment results found yet.")
        print("Waiting for experiments to start...")
        return
    
    print(f"\nFound {len(comprehensive_files)} result file(s)")
    print("\nLatest Results:")
    print("-"*70)
    
    for i, result_file in enumerate(comprehensive_files[:5], 1):
        try:
            with open(result_file, 'r') as f:
                data = json.load(f)
            
            scenario = data.get('scenario', {}).get('name', 'Unknown')
            num_trials = data.get('num_trials', 0)
            timestamp = data.get('timestamp', '')
            
            our_method = data.get('our_method', {}).get('analysis', {})
            success_rate = our_method.get('mean_success_rate', 0) * 100
            
            print(f"\n{i}. {scenario}")
            print(f"   File: {os.path.basename(result_file)}")
            print(f"   Trials: {num_trials}")
            print(f"   Success Rate: {success_rate:.1f}%")
            print(f"   Time: {timestamp}")
            
        except Exception as e:
            print(f"   Error reading {result_file}: {e}")
    
    # 检查汇总报告
    summary_files = sorted(
        glob.glob(f"{results_dir}/experiment_summary_*.md"),
        key=os.path.getmtime,
        reverse=True
    )
    
    if summary_files:
        print(f"\n{'='*70}")
        print("Latest Summary Report:")
        print(f"{summary_files[0]}")
        print("="*70)
        with open(summary_files[0], 'r') as f:
            content = f.read()
            # 显示前30行
            lines = content.split('\n')[:30]
            print('\n'.join(lines))
            if len(content.split('\n')) > 30:
                print("\n... (truncated)")
    
    # 检查理论报告
    theory_report = "theory/theoretical_analysis_report.md"
    if os.path.exists(theory_report):
        print(f"\n{'='*70}")
        print("Theoretical Analysis Report:")
        print(f"{theory_report}")
        print("="*70)
        mtime = os.path.getmtime(theory_report)
        print(f"Last updated: {datetime.fromtimestamp(mtime)}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Monitor experiment progress")
    parser.add_argument("--watch", action="store_true",
                       help="Watch mode (continuously monitor)")
    parser.add_argument("--interval", type=int, default=60,
                       help="Update interval in seconds (watch mode)")
    
    args = parser.parse_args()
    
    if args.watch:
        print("Watching experiment progress (Ctrl+C to stop)...")
        try:
            while True:
                os.system('clear')
                monitor_experiments()
                print(f"\nNext update in {args.interval} seconds...")
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nMonitoring stopped.")
    else:
        monitor_experiments()

