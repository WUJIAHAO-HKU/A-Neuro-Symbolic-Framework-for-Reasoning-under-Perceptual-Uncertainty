"""
数据集类
用于加载和预处理训练数据
"""

import torch
from torch.utils.data import Dataset, DataLoader
import numpy as np
from typing import Tuple, Dict, List
import pickle
import os


class SymbolDataset(Dataset):
    """符号数据集类"""
    
    def __init__(self, data: List[Tuple[np.ndarray, Dict[str, float]]], 
                 object_names: List[str],
                 relation_names: List[str],
                 transform=None):
        """
        初始化数据集
        
        Args:
            data: 数据列表，每个元素为 (image, symbols_dict, optional\_positions)
            object_names: 物体名称列表
            relation_names: 关系名称列表
            transform: 图像变换
        """
        self.data = data
        self.object_names = object_names
        self.num_objects = len(object_names)
        self.relation_names = relation_names
        self.transform = transform
        
        # 构建符号到索引的映射
        self._build_symbol_mapping()
        
    def _build_symbol_mapping(self):
        """构建符号到索引的映射"""
        self.symbol_to_idx = {}
        idx = 0
        
        # 二元关系
        for rel_name in self.relation_names:
            if rel_name == "Clear":  # Clear是一元关系，单独处理
                continue
            for obj1 in self.object_names:
                for obj2 in self.object_names:
                    if obj1 != obj2:
                        symbol = f"{rel_name}({obj1},{obj2})"
                        self.symbol_to_idx[symbol] = idx
                        idx += 1
        
        # 一元关系（Clear）
        if "Clear" in self.relation_names:
            for obj in self.object_names:
                symbol = f"Clear({obj})"
                self.symbol_to_idx[symbol] = idx
                idx += 1
        
        self.num_symbols = len(self.symbol_to_idx)
        
    def __len__(self):
        return len(self.data)
    
    def __getitem__(self, idx):
        """
        获取一个样本
        
        Returns:
            image: 图像张量 [3, H, W]
            symbols: 符号标签 [num_symbols]
        """
        sample = self.data[idx]

        if isinstance(sample, tuple):
            if len(sample) == 3:
                rgb_img, true_symbols, positions = sample
            elif len(sample) == 2:
                rgb_img, true_symbols = sample
                positions = None
            else:
                raise ValueError("Unexpected sample format in dataset")
        else:
            raise ValueError("Dataset sample must be a tuple")
        
        # 图像预处理
        if isinstance(rgb_img, np.ndarray):
            # 转换为torch tensor
            image = torch.from_numpy(rgb_img).float()
            # 调整维度顺序 [H, W, C] -> [C, H, W]
            if image.dim() == 3 and image.shape[2] == 3:
                image = image.permute(2, 0, 1)
            # 归一化到[0, 1]
            image = image / 255.0
        else:
            image = rgb_img
        
        # 应用变换
        if self.transform:
            image = self.transform(image)
        
        # 构建符号标签向量
        symbols = torch.zeros(self.num_symbols)
        for symbol, value in true_symbols.items():
            if symbol in self.symbol_to_idx:
                symbols[self.symbol_to_idx[symbol]] = float(value)
        
        # 三维物体位置（若无则填充0）
        positions_tensor = torch.zeros(self.num_objects, 3, dtype=torch.float32)
        if positions is not None:
            positions_arr = torch.as_tensor(positions, dtype=torch.float32)
            max_objects = min(self.num_objects, positions_arr.shape[0])
            positions_tensor[:max_objects] = positions_arr[:max_objects]
        
        return image, symbols, positions_tensor
    
    @staticmethod
    def load_from_file(file_path: str, object_names: List[str], 
                      relation_names: List[str], transform=None):
        """从文件加载数据集"""
        with open(file_path, 'rb') as f:
            data = pickle.load(f)
        return SymbolDataset(data, object_names, relation_names, transform)


def create_dataloaders(dataset_path: str,
                       object_names: List[str],
                       relation_names: List[str],
                       batch_size: int = 32,
                       train_split: float = 0.8,
                       val_split: float = 0.1,
                       test_split: float = 0.1,
                       num_workers: int = 4):
    """
    创建数据加载器
    
    Args:
        dataset_path: 数据集文件路径
        object_names: 物体名称列表
        relation_names: 关系名称列表
        batch_size: 批次大小
        train_split: 训练集比例
        val_split: 验证集比例
        test_split: 测试集比例
        num_workers: 数据加载线程数
        
    Returns:
        (train_loader, val_loader, test_loader)
    """
    # 加载数据集
    dataset = SymbolDataset.load_from_file(
        dataset_path, object_names, relation_names
    )
    
    # 划分数据集
    total_size = len(dataset)
    train_size = int(total_size * train_split)
    val_size = int(total_size * val_split)
    test_size = total_size - train_size - val_size
    
    train_dataset, val_dataset, test_dataset = torch.utils.data.random_split(
        dataset, [train_size, val_size, test_size],
        generator=torch.Generator().manual_seed(42)
    )
    
    # 创建数据加载器
    train_loader = DataLoader(
        train_dataset, batch_size=batch_size, shuffle=True, num_workers=num_workers
    )
    val_loader = DataLoader(
        val_dataset, batch_size=batch_size, shuffle=False, num_workers=num_workers
    )
    test_loader = DataLoader(
        test_dataset, batch_size=batch_size, shuffle=False, num_workers=num_workers
    )
    
    return train_loader, val_loader, test_loader

