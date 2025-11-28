#!/usr/bin/env python3
"""
数据生成脚本
"""

import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.data_generator import generate_training_data

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="生成训练数据")
    parser.add_argument("--num_samples", type=int, default=10000, help="样本数量")
    parser.add_argument("--num_objects", type=int, default=5, help="物体数量")
    parser.add_argument("--output_dir", type=str, default="data/raw", help="输出目录")
    parser.add_argument("--gui", action="store_true", help="显示GUI")
    
    args = parser.parse_args()
    
    generate_training_data(
        num_samples=args.num_samples,
        num_objects=args.num_objects,
        output_dir=args.output_dir,
        gui=args.gui
    )

