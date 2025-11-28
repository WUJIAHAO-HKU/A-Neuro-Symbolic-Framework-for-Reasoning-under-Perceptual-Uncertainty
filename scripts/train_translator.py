#!/usr/bin/env python3
"""
训练神经符号转换器
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.tensorboard import SummaryWriter
import numpy as np
import yaml
import os
import sys
from tqdm import tqdm
from datetime import datetime

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.neuro_symbolic_translator import NeuroSymbolicTranslator, RELATION_NAMES
from utils.dataset import create_dataloaders


class FocalLoss(nn.Module):
    """Focal Loss用于处理类别不平衡"""
    
    def __init__(self, alpha=1.0, gamma=2.0):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma
        
    def forward(self, pred, target):
        bce = nn.functional.binary_cross_entropy(pred, target, reduction='none')
        pt = torch.exp(-bce)
        focal_loss = self.alpha * (1 - pt) ** self.gamma * bce
        return focal_loss.mean()


def train_epoch(model, train_loader, criterion, optimizer, device, epoch):
    """训练一个epoch"""
    model.train()
    total_loss = 0.0
    num_batches = 0
    
    pbar = tqdm(train_loader, desc=f"Epoch {epoch} [Train]")
    for batch in pbar:
        if len(batch) == 3:
            images, symbols, positions = batch
        else:
            images, symbols = batch
            positions = None
        images = images.to(device)
        symbols = symbols.to(device)
        if positions is not None:
            positions = positions.to(device)
        
        # 前向传播
        optimizer.zero_grad()
        obj_pred, relations = model(images, obj_positions_3d=positions)
        
        # 计算损失
        # 模型输出: relations [B, num_relations, num_objects, num_objects]
        # 标签: symbols [B, num_symbols] 其中num_symbols = 4*5*4 + 5 = 85
        # 需要将模型输出转换为与标签对应的格式
        
        batch_size = images.size(0)
        num_objects = model.num_objects
        num_relations = model.num_relations
        
        # 构建目标关系矩阵（与模型输出维度匹配）
        # 模型输出包含所有物体对，包括自己对自己
        target_relations = torch.zeros(batch_size, num_relations, num_objects, num_objects, 
                                      device=symbols.device)
        
        # 从symbols重构关系矩阵
        # 注意：这里需要根据dataset中的symbol_to_idx映射来重构
        # 为了简化，我们直接使用relations的sigmoid输出与symbols计算损失
        # 但需要提取对应的关系对
        
        # 将relations展平并提取有效的关系对（排除自己对自己的关系）
        # 注意：Clear是一元关系，需要单独处理
        relations_valid = []
        
        # 前4个关系是二元关系（On, LeftOf, CloseTo, Touching）
        # 每个关系有 num_objects × (num_objects-1) 个有效对
        for rel_idx in range(num_relations - 1):  # 排除最后一个（Clear）
            for obj1_idx in range(num_objects):
                for obj2_idx in range(num_objects):
                    if obj1_idx != obj2_idx:  # 只包含不同物体之间的对
                        relations_valid.append(relations[:, rel_idx, obj1_idx, obj2_idx])
        
        # Clear是一元关系，使用物体检测的置信度
        clear_idx = num_relations - 1  # Clear是最后一个关系
        for obj_idx in range(num_objects):
            # 对于Clear，我们使用物体检测的置信度，或者使用relations中某个值
            # 这里简化处理，使用物体检测的置信度
            relations_valid.append(obj_pred[:, obj_idx, 4])
        
        # 堆叠为 [B, num_valid_relations]
        relations_flat = torch.stack(relations_valid, dim=1)
        
        # 计算损失
        loss = criterion(relations_flat, symbols)
        
        # 反向传播
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item()
        num_batches += 1
        
        pbar.set_postfix({'loss': f'{loss.item():.4f}'})
    
    return total_loss / num_batches


def validate(model, val_loader, criterion, device):
    """验证"""
    model.eval()
    total_loss = 0.0
    num_batches = 0
    
    with torch.no_grad():
        for batch in tqdm(val_loader, desc="Validating"):
            if len(batch) == 3:
                images, symbols, positions = batch
            else:
                images, symbols = batch
                positions = None
            images = images.to(device)
            symbols = symbols.to(device)
            if positions is not None:
                positions = positions.to(device)
            
            obj_pred, relations = model(images, obj_positions_3d=positions)
            
            batch_size = images.size(0)
            num_objects = model.num_objects
            num_relations = model.num_relations
            
            # 使用与训练相同的逻辑提取有效关系对
            relations_valid = []
            
            # 前4个关系是二元关系
            for rel_idx in range(num_relations - 1):  # 排除最后一个（Clear）
                for obj1_idx in range(num_objects):
                    for obj2_idx in range(num_objects):
                        if obj1_idx != obj2_idx:
                            relations_valid.append(relations[:, rel_idx, obj1_idx, obj2_idx])
            
            # Clear是一元关系
            for obj_idx in range(num_objects):
                relations_valid.append(obj_pred[:, obj_idx, 4])
            
            relations_flat = torch.stack(relations_valid, dim=1)
            loss = criterion(relations_flat, symbols)
            
            total_loss += loss.item()
            num_batches += 1
    
    return total_loss / num_batches


def train(config_path: str = "configs/train_config.yaml"):
    """主训练函数"""
    # 加载配置
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
    
    # 设置设备
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用设备: {device}")
    
    # 创建输出目录
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_dir = os.path.join(config['logging']['log_dir'], f"run_{timestamp}")
    save_dir = config['logging']['save_dir']
    os.makedirs(log_dir, exist_ok=True)
    os.makedirs(save_dir, exist_ok=True)
    
    # 初始化模型
    model = NeuroSymbolicTranslator(
        num_objects=config['model']['num_objects'],
        num_relations=config['model']['num_relations'],
        hidden_dim=config['model']['hidden_dim'],
        backbone=config['model']['backbone']
    ).to(device)
    
    # 损失函数和优化器
    criterion = nn.BCEWithLogitsLoss()  # 或使用FocalLoss
    
    # 确保学习率和权重衰减是浮点数
    learning_rate = float(config['training']['learning_rate'])
    weight_decay = float(config['training']['weight_decay'])
    
    optimizer = optim.Adam(
        model.parameters(),
        lr=learning_rate,
        weight_decay=weight_decay
    )
    
    # 学习率调度器
    if config['training']['scheduler'] == 'cosine':
        scheduler = optim.lr_scheduler.CosineAnnealingLR(
            optimizer, T_max=config['training']['num_epochs']
        )
    else:
        scheduler = None
    
    # 数据加载器
    object_names = [f"obj_{i}" for i in range(config['model']['num_objects'])]
    dataset_path = "data/raw/dataset_10000.pkl"  # 需要根据实际情况调整
    
    if not os.path.exists(dataset_path):
        print(f"数据集不存在: {dataset_path}")
        print("请先运行数据生成脚本: python scripts/generate_data.py")
        return
    
    train_loader, val_loader, test_loader = create_dataloaders(
        dataset_path=dataset_path,
        object_names=object_names,
        relation_names=RELATION_NAMES,
        batch_size=config['training']['batch_size'],
        train_split=config['data']['train_split'],
        val_split=config['data']['val_split'],
        test_split=config['data']['test_split']
    )
    
    # TensorBoard
    writer = SummaryWriter(log_dir) if config['logging']['tensorboard'] else None
    
    # 训练循环
    best_val_loss = float('inf')
    
    for epoch in range(1, config['training']['num_epochs'] + 1):
        # 训练
        train_loss = train_epoch(model, train_loader, criterion, optimizer, device, epoch)
        
        # 验证
        val_loss = validate(model, val_loader, criterion, device)
        
        # 更新学习率
        if scheduler:
            scheduler.step()
        
        # 记录
        print(f"Epoch {epoch}/{config['training']['num_epochs']}")
        print(f"  Train Loss: {train_loss:.4f}")
        print(f"  Val Loss: {val_loss:.4f}")
        
        if writer:
            writer.add_scalar('Loss/Train', train_loss, epoch)
            writer.add_scalar('Loss/Val', val_loss, epoch)
            writer.add_scalar('LR', optimizer.param_groups[0]['lr'], epoch)
        
        # 保存最佳模型
        if val_loss < best_val_loss:
            best_val_loss = val_loss
            checkpoint_path = os.path.join(save_dir, 'best_model.pth')
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_loss,
                'config': config
            }, checkpoint_path)
            print(f"  保存最佳模型: {checkpoint_path}")
        
        # 定期保存
        if epoch % config['logging']['save_frequency'] == 0:
            checkpoint_path = os.path.join(save_dir, f'checkpoint_epoch_{epoch}.pth')
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_loss,
            }, checkpoint_path)
    
    if writer:
        writer.close()
    
    print("训练完成！")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="训练神经符号转换器")
    parser.add_argument("--config", type=str, default="configs/train_config.yaml",
                       help="配置文件路径")
    
    args = parser.parse_args()
    train(args.config)

