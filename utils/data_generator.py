"""
数据生成器
自动生成训练数据：场景图像和对应的符号状态
"""

import numpy as np
import os
import pickle
from typing import List, Tuple, Dict
from tqdm import tqdm
import sys

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from environment.tabletop_env import TabletopEnvironment
from models.neuro_symbolic_translator import RELATION_NAMES


class DataGenerator:
    """数据生成器类"""
    
    def __init__(self, num_objects: int = 5, image_size: Tuple[int, int] = (224, 224)):
        """
        初始化数据生成器
        
        Args:
            num_objects: 物体数量
            image_size: 图像尺寸 (width, height)
        """
        self.num_objects = num_objects
        self.image_size = image_size
        self.object_names = [f"obj_{i}" for i in range(num_objects)]
        self.relation_names = RELATION_NAMES
        
    def generate_sample(self, env: TabletopEnvironment) -> Tuple[np.ndarray, Dict[str, float], np.ndarray]:
        """
        生成一个样本
        
        Args:
            env: 环境实例
            
        Returns:
            (rgb_image, true_symbols, object_positions_3d)
        """
        # 随机化场景
        env.randomize_scene(num_objects=self.num_objects, object_names=self.object_names)
        
        # 等待物理稳定
        for _ in range(50):
            env.step()
        
        # 获取图像
        rgb_img, _, _ = env.get_camera_image(width=self.image_size[0], height=self.image_size[1])
        
        # 获取真实符号状态与三维位置
        true_symbols = env.compute_true_symbols()
        positions_dict = env.get_object_positions()
        positions = np.zeros((self.num_objects, 3), dtype=np.float32)
        for idx, name in enumerate(self.object_names[:self.num_objects]):
            if name in positions_dict:
                positions[idx] = positions_dict[name]
        
        return rgb_img, true_symbols, positions
    
    def generate_dataset(self, num_samples: int, 
                        output_dir: str = "data/raw",
                        gui: bool = False) -> List[Tuple[np.ndarray, Dict[str, float]]]:
        """
        生成数据集
        
        Args:
            num_samples: 样本数量
            output_dir: 输出目录
            gui: 是否显示GUI（False可以加速生成）
            
        Returns:
            数据集列表
        """
        # 创建输出目录
        os.makedirs(output_dir, exist_ok=True)
        
        # 初始化环境
        env = TabletopEnvironment(gui=gui)
        
        dataset = []
        
        print(f"生成 {num_samples} 个样本...")
        for i in tqdm(range(num_samples)):
            try:
                rgb_img, true_symbols, positions = self.generate_sample(env)
                dataset.append((rgb_img, true_symbols, positions))
            except Exception as e:
                print(f"生成样本 {i} 时出错: {e}")
                continue
        
        env.close()
        
        # 保存数据集
        output_path = os.path.join(output_dir, f"dataset_{num_samples}.pkl")
        with open(output_path, 'wb') as f:
            pickle.dump(dataset, f)
        
        print(f"数据集已保存到: {output_path}")
        print(f"实际生成样本数: {len(dataset)}")
        
        return dataset


def generate_training_data(num_samples: int = 10000, 
                          num_objects: int = 5,
                          image_size: Tuple[int, int] = (224, 224),
                          output_dir: str = "data/raw",
                          gui: bool = False):
    """
    生成训练数据的便捷函数
    
    Args:
        num_samples: 样本数量
        num_objects: 物体数量
        image_size: 图像尺寸
        output_dir: 输出目录
        gui: 是否显示GUI
    """
    generator = DataGenerator(num_objects=num_objects, image_size=image_size)
    dataset = generator.generate_dataset(num_samples, output_dir=output_dir, gui=gui)
    return dataset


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

