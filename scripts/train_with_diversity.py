#!/usr/bin/env python3
"""
使用diversity_test训练神经符号转换器（支持可变数量的物体）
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
from typing import List, Tuple, Dict
import pickle
import signal
import atexit

# 添加项目根目录到路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.neuro_symbolic_translator import NeuroSymbolicTranslator, RELATION_NAMES
from environment.tabletop_env import TabletopEnvironment


class WeightedFocalLoss(nn.Module):
    """加权Focal Loss用于处理类别不平衡和不同关系/场景的重要性"""
    
    def __init__(self, alpha=1.0, gamma=2.0, 
                 relation_weights: Dict[str, float] = None,
                 num_objects_weights: Dict[int, float] = None):
        super().__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.relation_weights = relation_weights or {}
        self.num_objects_weights = num_objects_weights or {}
        
    def forward(self, pred, target, relation_indices=None, num_objects=None):
        """
        Args:
            pred: 预测值 [B, num_symbols]
            target: 真实值 [B, num_symbols]
            relation_indices: 每个符号对应的关系索引 [B, num_symbols] (可选)
            num_objects: 每个样本的物体数量 [B] (可选)
        """
        bce = nn.functional.binary_cross_entropy(pred, target, reduction='none')
        pt = torch.exp(-bce)
        focal_loss = self.alpha * (1 - pt) ** self.gamma * bce
        
        # 应用关系权重
        if relation_indices is not None and self.relation_weights:
            weights = torch.ones_like(focal_loss)
            for rel_name, weight in self.relation_weights.items():
                # 这里需要根据实际的符号索引映射关系
                # 简化处理：假设relation_indices包含关系信息
                mask = relation_indices == hash(rel_name) % 1000  # 简化的映射
                weights[mask] = weight
            focal_loss = focal_loss * weights
        
        # 应用物体数量权重
        if num_objects is not None and self.num_objects_weights:
            batch_weights = torch.ones(pred.shape[0], device=pred.device)
            for num_obj, weight in self.num_objects_weights.items():
                mask = num_objects == num_obj
                batch_weights[mask] = weight
            focal_loss = focal_loss * batch_weights.unsqueeze(1)
        
        return focal_loss.mean()


def save_checkpoint_safely(checkpoint_path: str, dataset: List, last_index: int, num_samples: int):
    """安全保存检查点"""
    try:
        checkpoint_data = {
            'dataset': dataset,
            'last_index': last_index,
            'num_samples': num_samples
        }
        os.makedirs(os.path.dirname(checkpoint_path), exist_ok=True)
        # 先保存到临时文件，然后重命名（原子操作）
        temp_path = checkpoint_path + '.tmp'
        with open(temp_path, 'wb') as f:
            pickle.dump(checkpoint_data, f)
        os.rename(temp_path, checkpoint_path)
        return True
    except Exception as e:
        print(f"保存检查点失败: {e}")
        return False


def generate_diversity_dataset(num_samples: int, 
                               num_objects_range: Tuple[int, int] = (3, 10),
                               use_ycb: bool = True,
                               output_path: str = "data/raw/diversity_dataset.pkl",
                               physics_steps: int = 20,
                               save_interval: int = 200):
    """
    生成diversity_test数据集（支持可变数量的物体）
    支持定期保存和断点续传
    
    Args:
        num_samples: 样本数量
        num_objects_range: 物体数量范围 (min, max)
        use_ycb: 是否使用YCB对象
        output_path: 输出路径
        physics_steps: 物理模拟步数（减少可加快速度，但可能影响稳定性）
        save_interval: 每N个样本保存一次（避免内存溢出）
    """
    print(f"生成diversity_test数据集，样本数: {num_samples}, 物体数量范围: {num_objects_range}")
    print(f"每 {save_interval} 个样本保存一次，避免内存溢出")
    
    # 检查是否有部分生成的数据
    checkpoint_path = output_path.replace('.pkl', '_checkpoint.pkl')
    start_idx = 0
    dataset = []
    
    if os.path.exists(checkpoint_path):
        print(f"发现检查点文件: {checkpoint_path}")
        try:
            with open(checkpoint_path, 'rb') as f:
                checkpoint_data = pickle.load(f)
                dataset = checkpoint_data.get('dataset', [])
                start_idx = checkpoint_data.get('last_index', 0) + 1
                print(f"从样本 {start_idx} 继续生成（已有 {len(dataset)} 个样本）")
        except Exception as e:
            print(f"加载检查点失败: {e}，从头开始生成")
            start_idx = 0
            dataset = []
    
    env = TabletopEnvironment(gui=False, use_ycb=use_ycb)
    if use_ycb and env.ycb_manager is None:
        print("警告：YCB管理器初始化失败，将使用基本几何形状")
        use_ycb = False
    
    # 用于信号处理的变量
    current_index = [start_idx]  # 使用列表以便在嵌套函数中修改
    
    # 设置信号处理，在收到kill信号时保存数据
    def signal_handler(signum, frame):
        print(f"\n收到信号 {signum}，正在保存检查点...")
        if len(dataset) > 0:
            last_idx = current_index[0] - 1 if current_index[0] > start_idx else start_idx - 1
            save_checkpoint_safely(checkpoint_path, dataset, last_idx, num_samples)
            print(f"已保存 {len(dataset)} 个样本到检查点文件")
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)  # Ctrl+C
    signal.signal(signal.SIGTERM, signal_handler)  # kill命令
    
    # 注册退出时的保存函数
    def save_on_exit():
        if len(dataset) > 0:
            last_idx = current_index[0] - 1 if current_index[0] > start_idx else start_idx - 1
            save_checkpoint_safely(checkpoint_path, dataset, last_idx, num_samples)
    
    atexit.register(save_on_exit)
    
    # diversity_test的理想物体列表
    ideal_diversity_objects = [
        "002_master_chef_can",
        "003_cracker_box",
        "006_mustard_bottle",
        "011_banana",
        "013_apple",
        "024_bowl",
        "025_mug",
        "026_sponge",
        "035_power_drill",
        "037_scissors"
    ]
    
    # 获取实际可用的YCB对象
    if use_ycb and env.ycb_manager:
        available_objects = env.ycb_manager.list_available_objects()
        # 只使用实际存在的对象
        diversity_objects = [obj for obj in ideal_diversity_objects if obj in available_objects]
        print(f"实际可用的diversity对象: {diversity_objects} (共{len(diversity_objects)}个)")
        if len(diversity_objects) < num_objects_range[0]:
            print(f"警告：可用对象数量({len(diversity_objects)})少于最小物体数量({num_objects_range[0]})")
            print(f"将使用所有可用对象: {available_objects}")
            diversity_objects = available_objects[:10]  # 最多使用10个
    else:
        diversity_objects = ideal_diversity_objects
    
    # 加权采样：增加3-4个物体场景的概率
    # 使用加权随机选择，3-4个物体有更高的概率
    def weighted_sample_num_objects(min_obj, max_obj):
        """加权采样物体数量，3-4个物体有更高概率"""
        weights = []
        for n in range(min_obj, max_obj + 1):
            if n in [3, 4]:
                weights.append(3.0)  # 3-4个物体权重为3
            else:
                weights.append(1.0)  # 其他物体数量权重为1
        weights = np.array(weights)
        weights = weights / weights.sum()
        return np.random.choice(range(min_obj, max_obj + 1), p=weights)
    
    for i in tqdm(range(start_idx, num_samples), desc="生成数据", initial=start_idx, total=num_samples):
        current_index[0] = i  # 更新当前索引
        try:
            # 加权随机选择物体数量（增加3-4个物体的概率）
            max_available = min(num_objects_range[1], len(diversity_objects))
            min_available = min(num_objects_range[0], len(diversity_objects))
            if max_available < min_available:
                max_available = min_available
            num_objects = weighted_sample_num_objects(min_available, max_available)
            
            # 随机选择物体
            if use_ycb and env.ycb_manager:
                selected_objects = np.random.choice(
                    diversity_objects,
                    size=num_objects,
                    replace=False
                )
                # 创建场景
                env.reset()
                object_names = []
                
                # 对于3-4个物体场景，增加On关系的概率（通过堆叠放置）
                force_on_relation = (num_objects in [3, 4] and np.random.random() < 0.4)  # 40%概率强制创建On关系
                stacked_objects = []
                
                for j, ycb_name in enumerate(selected_objects):
                    if force_on_relation and j > 0 and np.random.random() < 0.5:
                        # 尝试堆叠在当前物体上
                        if len(stacked_objects) > 0:
                            base_obj = stacked_objects[-1]
                            base_pos = env.get_object_positions().get(base_obj, None)
                            if base_pos is not None:
                                x = base_pos[0] + np.random.uniform(-0.02, 0.02)
                                y = base_pos[1] + np.random.uniform(-0.02, 0.02)
                                z = base_pos[2] + 0.05 + np.random.uniform(0, 0.03)  # 堆叠在上方
                            else:
                                x = np.random.uniform(-0.3, 0.3)
                                y = np.random.uniform(-0.3, 0.3)
                                z = 0.6
                        else:
                            x = np.random.uniform(-0.3, 0.3)
                            y = np.random.uniform(-0.3, 0.3)
                            z = 0.6
                    else:
                        x = np.random.uniform(-0.3, 0.3)
                        y = np.random.uniform(-0.3, 0.3)
                        z = 0.6
                    try:
                        obj_id = env.ycb_manager.load_object(
                            object_name=ycb_name,
                            position=[x, y, z],
                            orientation=[0, 0, 0, 1],
                            scale=1.0
                        )
                        if obj_id != -1:
                            env.objects[obj_id] = {
                                'name': f"obj_{j}",
                                'ycb_name': ycb_name,
                                'size': 0.05
                            }
                            object_names.append(f"obj_{j}")
                            if force_on_relation and z > 0.6:
                                stacked_objects.append(f"obj_{j}")
                    except Exception as e:
                        print(f"加载对象 {ycb_name} 失败: {e}")
                        continue
            else:
                # 使用基本几何形状
                env.randomize_scene(num_objects=num_objects)
                object_names = [f"obj_{i}" for i in range(num_objects)]
            
            # 检查是否有足够的物体
            if len(object_names) < num_objects_range[0]:
                continue
            
            # 等待物理稳定（减少步数以加快速度）
            for _ in range(physics_steps):
                env.step()
            
            # 获取图像和符号状态
            rgb_img, _, _ = env.get_camera_image()
            true_symbols = env.compute_true_symbols()
            
            # 获取物体位置（用于空间验证）
            object_positions = env.get_object_positions()
            
            # 检查是否有On关系，如果有则增加采样权重
            has_on_relation = any('On(' in pred for pred in true_symbols.keys() if true_symbols.get(pred, 0) > 0.5)
            
            dataset.append({
                'image': rgb_img,
                'symbols': true_symbols,
                'object_names': object_names,
                'num_objects': len(object_names),
                'object_positions': object_positions,
                'has_on_relation': has_on_relation
            })
            
            # 如果包含On关系，增加采样权重（特别是3-4个物体场景）
            if has_on_relation:
                # 对于3-4个物体场景，100%概率额外生成
                # 对于其他场景，50%概率额外生成
                duplicate_prob = 1.0 if len(object_names) in [3, 4] else 0.5
                if np.random.random() < duplicate_prob:
                    dataset.append({
                        'image': rgb_img.copy(),
                        'symbols': true_symbols.copy(),
                        'object_names': object_names.copy(),
                        'num_objects': len(object_names),
                        'object_positions': {k: v.copy() for k, v in object_positions.items()},
                        'has_on_relation': True
                    })
            
            # 定期保存检查点（避免内存溢出）
            if (i + 1) % save_interval == 0:
                if save_checkpoint_safely(checkpoint_path, dataset, i, num_samples):
                    print(f"\n已保存检查点: {len(dataset)} 个样本 (进度: {i+1}/{num_samples})")
            
        except Exception as e:
            print(f"生成样本 {i} 时出错: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    env.close()
    
    # 最终保存数据集
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'wb') as f:
        pickle.dump(dataset, f)
    
    # 删除检查点文件
    if os.path.exists(checkpoint_path):
        os.remove(checkpoint_path)
        print(f"已删除检查点文件: {checkpoint_path}")
    
    print(f"\n数据集已保存到: {output_path}")
    print(f"实际生成样本数: {len(dataset)}")
    if len(dataset) > 0:
        num_objects_list = [d['num_objects'] for d in dataset]
        max_obj = max(num_objects_list)
        obj_dist = np.bincount(num_objects_list, minlength=max_obj+1)
        print(f"物体数量分布: {dict(enumerate(obj_dist))}")
    
    return dataset


def create_dataloader_from_dataset(dataset: List[Dict], 
                                   batch_size: int = 32,
                                   shuffle: bool = True):
    """
    从数据集创建数据加载器（支持可变数量的物体）
    """
    # 按物体数量分组
    from collections import defaultdict
    grouped = defaultdict(list)
    for item in dataset:
        grouped[item['num_objects']].append(item)
    
    # 为每个物体数量创建数据加载器
    dataloaders = {}
    for num_objs, items in grouped.items():
        # 转换为模型输入格式
        images = []
        symbols_list = []
        object_names_list = []
        
        for item in items:
            images.append(item['image'])
            symbols_list.append(item['symbols'])
            object_names_list.append(item['object_names'])
        
        # 转换为tensor
        images_tensor = torch.stack([torch.from_numpy(img).float().permute(2, 0, 1) / 255.0 
                                    for img in images])
        
        # 构建符号tensor（需要固定大小，使用max_objects）
        max_objects = max(grouped.keys())
        num_relations = len(RELATION_NAMES)
        num_symbols = (num_relations - 1) * max_objects * (max_objects - 1) + max_objects  # 二元关系 + Clear
        
        symbols_tensor = torch.zeros(len(items), num_symbols)
        for idx, symbols in enumerate(symbols_list):
            symbol_idx = 0
            # 二元关系
            for rel_name in RELATION_NAMES:
                if rel_name == "Clear":
                    continue
                for i in range(max_objects):
                    for j in range(max_objects):
                        if i != j:
                            obj1 = f"obj_{i}" if i < len(object_names_list[idx]) else None
                            obj2 = f"obj_{j}" if j < len(object_names_list[idx]) else None
                            if obj1 and obj2:
                                pred = f"{rel_name}({obj1},{obj2})"
                                symbols_tensor[idx, symbol_idx] = symbols.get(pred, 0.0)
                            symbol_idx += 1
            # Clear关系
            for i in range(max_objects):
                if i < len(object_names_list[idx]):
                    obj = f"obj_{i}"
                    pred = f"Clear({obj})"
                    symbols_tensor[idx, symbol_idx] = symbols.get(pred, 0.0)
                symbol_idx += 1
        
        dataset_tensor = torch.utils.data.TensorDataset(images_tensor, symbols_tensor)
        dataloader = torch.utils.data.DataLoader(
            dataset_tensor,
            batch_size=batch_size,
            shuffle=shuffle
        )
        dataloaders[num_objs] = dataloader
    
    return dataloaders


def train_epoch_variable(model, dataloaders, criterion, optimizer, device, epoch):
    """训练一个epoch（支持可变数量的物体，使用加权损失）"""
    model.train()
    total_loss = 0.0
    num_batches = 0
    
    # 遍历不同物体数量的数据
    for num_objects, dataloader in dataloaders.items():
        pbar = tqdm(dataloader, desc=f"Epoch {epoch} [Train, {num_objects} objects]")
        for images, symbols in pbar:
            images = images.to(device)
            symbols = symbols.to(device)
            
            optimizer.zero_grad()
            
            # 前向传播（使用实际物体数量）
            obj_pred, relations = model(images, num_objects=num_objects)
            
            # 计算损失（需要匹配符号格式）
            batch_size = images.size(0)
            num_relations = model.num_relations
            
            # 提取有效关系对
            relations_valid = []
            for rel_idx in range(num_relations - 1):  # 排除Clear
                for i in range(num_objects):
                    for j in range(num_objects):
                        if i != j:
                            relations_valid.append(relations[:, rel_idx, i, j])
            
            # Clear关系
            for i in range(num_objects):
                relations_valid.append(obj_pred[:, i, 4])
            
            relations_flat = torch.stack(relations_valid, dim=1)
            
            # 只使用对应的符号（前num_objects个物体）
            num_symbols_per_obj = (num_relations - 1) * model.max_objects * (model.max_objects - 1) + model.max_objects
            symbols_selected = symbols[:, :len(relations_flat[0])]
            
            if symbols_selected.size(1) != relations_flat.size(1):
                # 调整大小以匹配
                min_size = min(symbols_selected.size(1), relations_flat.size(1))
                symbols_selected = symbols_selected[:, :min_size]
                relations_flat = relations_flat[:, :min_size]
            
            # 使用加权损失（传递物体数量信息）
            if isinstance(criterion, WeightedFocalLoss):
                # 创建num_objects tensor
                num_objects_tensor = torch.full((batch_size,), num_objects, device=device, dtype=torch.long)
                loss = criterion(relations_flat, symbols_selected, num_objects=num_objects_tensor)
            else:
                loss = criterion(relations_flat, symbols_selected)
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            num_batches += 1
            pbar.set_postfix({'loss': f'{loss.item():.4f}'})
    
    return total_loss / num_batches if num_batches > 0 else 0.0


def find_latest_checkpoint(checkpoint_dir: str) -> str:
    """查找最新的checkpoint文件"""
    if not os.path.exists(checkpoint_dir):
        return None
    
    # 首先检查是否有latest_checkpoint.pth（每个epoch都保存）
    latest_checkpoint_path = os.path.join(checkpoint_dir, 'latest_checkpoint.pth')
    if os.path.exists(latest_checkpoint_path):
        return latest_checkpoint_path
    
    # 如果没有latest_checkpoint，查找定期保存的checkpoint
    checkpoint_files = []
    for f in os.listdir(checkpoint_dir):
        if f.startswith('checkpoint_epoch_') and f.endswith('.pth'):
            try:
                epoch_num = int(f.replace('checkpoint_epoch_', '').replace('.pth', ''))
                checkpoint_files.append((epoch_num, os.path.join(checkpoint_dir, f)))
            except ValueError:
                continue
    
    if checkpoint_files:
        # 返回最新的定期checkpoint
        checkpoint_files.sort(key=lambda x: x[0], reverse=True)
        return checkpoint_files[0][1]
    
    # 如果都没有，检查是否有best_model
    best_model_path = os.path.join(checkpoint_dir, 'best_model.pth')
    if os.path.exists(best_model_path):
        return best_model_path
    
    return None


def train_diversity(max_objects: int = 10,
                   num_epochs: int = 50,
                   batch_size: int = 32,
                   learning_rate: float = 1e-4,
                   use_ycb: bool = True,
                   num_samples: int = 10000,
                   num_objects_range: Tuple[int, int] = (3, 10),
                   physics_steps: int = 20,
                   save_interval: int = 200,
                   use_checkpoint: bool = False,
                   resume_from: str = None,
                   auto_resume: bool = True):
    """
    使用diversity_test训练模型
    
    Args:
        max_objects: 最大物体数量
        num_epochs: 训练轮数
        batch_size: 批次大小
        learning_rate: 学习率
        use_ycb: 是否使用YCB对象
        num_samples: 数据集样本数
        num_objects_range: 物体数量范围
    """
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"使用设备: {device}")
    
    # 创建输出目录
    # 如果指定了resume_from，使用该目录；否则创建新目录
    if resume_from and os.path.exists(resume_from):
        save_dir = resume_from
        log_dir = save_dir.replace('checkpoints/', 'logs/')
        if not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        print(f"从checkpoint恢复训练: {save_dir}")
    elif auto_resume:
        # 查找是否有最新的checkpoint目录
        checkpoints_base = "checkpoints"
        if os.path.exists(checkpoints_base):
            diversity_dirs = [d for d in os.listdir(checkpoints_base) 
                            if d.startswith('diversity_') and os.path.isdir(os.path.join(checkpoints_base, d))]
            if diversity_dirs:
                # 按时间戳排序，找最新的
                diversity_dirs.sort(reverse=True)
                latest_dir = os.path.join(checkpoints_base, diversity_dirs[0])
                latest_checkpoint = find_latest_checkpoint(latest_dir)
                if latest_checkpoint:
                    save_dir = latest_dir
                    log_dir = save_dir.replace('checkpoints/', 'logs/')
                    if not os.path.exists(log_dir):
                        os.makedirs(log_dir, exist_ok=True)
                    resume_from = latest_checkpoint
                    print(f"自动发现checkpoint: {resume_from}")
                    print(f"将从此checkpoint恢复训练")
                else:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    save_dir = f"checkpoints/diversity_{timestamp}"
                    log_dir = f"logs/diversity_{timestamp}"
                    os.makedirs(save_dir, exist_ok=True)
                    os.makedirs(log_dir, exist_ok=True)
            else:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                save_dir = f"checkpoints/diversity_{timestamp}"
                log_dir = f"logs/diversity_{timestamp}"
                os.makedirs(save_dir, exist_ok=True)
                os.makedirs(log_dir, exist_ok=True)
        else:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            save_dir = f"checkpoints/diversity_{timestamp}"
            log_dir = f"logs/diversity_{timestamp}"
            os.makedirs(save_dir, exist_ok=True)
            os.makedirs(log_dir, exist_ok=True)
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_dir = f"checkpoints/diversity_{timestamp}"
        log_dir = f"logs/diversity_{timestamp}"
        os.makedirs(save_dir, exist_ok=True)
        os.makedirs(log_dir, exist_ok=True)
    
    # 生成数据集
    dataset_path = "data/raw/diversity_dataset.pkl"
    checkpoint_path = dataset_path.replace('.pkl', '_checkpoint.pkl')
    
    # 检查是否有完整数据集或检查点
    if os.path.exists(dataset_path):
        print(f"加载已有完整数据集: {dataset_path}")
        with open(dataset_path, 'rb') as f:
            dataset = pickle.load(f)
        print(f"已加载 {len(dataset)} 个样本")
    elif os.path.exists(checkpoint_path):
        print(f"发现未完成的检查点: {checkpoint_path}")
        with open(checkpoint_path, 'rb') as f:
            checkpoint_data = pickle.load(f)
            dataset = checkpoint_data.get('dataset', [])
            saved_count = len(dataset)
            last_index = checkpoint_data.get('last_index', -1)
        
        print(f"检查点中包含 {saved_count} 个样本 (最后索引: {last_index})")
        print(f"目标样本数: {num_samples}")
        
        # 决定是否使用现有数据或继续生成
        use_existing = use_checkpoint or saved_count >= 10000  # 如果指定了--use_checkpoint或已有10000+样本，直接使用
        
        if use_existing:
            print(f"\n✓ 使用现有 {saved_count} 个样本开始训练（足够用于初步实验）")
            print("提示：如果想继续生成到目标数量，可以去掉--use_checkpoint参数重新运行")
        else:
            print(f"\n继续生成数据到目标数量 {num_samples}...")
            dataset = generate_diversity_dataset(
                num_samples=num_samples,
                num_objects_range=num_objects_range,
                use_ycb=use_ycb,
                output_path=dataset_path,
                physics_steps=physics_steps,
                save_interval=save_interval
            )
    else:
        print("生成diversity_test数据集...")
        print("提示：数据生成可能需要较长时间，建议先用较小的num_samples测试")
        print(f"提示：每{save_interval}个样本会自动保存检查点，可以中断后继续")
        dataset = generate_diversity_dataset(
            num_samples=num_samples,
            num_objects_range=num_objects_range,
            use_ycb=use_ycb,
            output_path=dataset_path,
            physics_steps=physics_steps,
            save_interval=save_interval
        )
    
    # 创建数据加载器
    print("创建数据加载器...")
    dataloaders = create_dataloader_from_dataset(dataset, batch_size=batch_size)
    
    # 初始化模型（使用注意力机制）
    model = NeuroSymbolicTranslator(
        max_objects=max_objects,
        num_relations=len(RELATION_NAMES),
        hidden_dim=256,
        backbone="resnet18",
        use_attention=True
    ).to(device)
    
    # 损失函数和优化器（使用加权Focal Loss）
    # 设置关系权重：On关系权重更高
    relation_weights = {
        'On': 2.0,      # On关系权重为2（因为表现较差）
        'LeftOf': 1.0,
        'CloseTo': 1.0,
        'Clear': 1.0
    }
    # 设置物体数量权重：3-4个物体场景权重更高
    num_objects_weights = {
        3: 2.0,  # 3个物体权重为2
        4: 2.0,  # 4个物体权重为2
        5: 1.0,
        6: 1.0,
        7: 1.0,
        8: 1.0,
        9: 1.0
    }
    criterion = WeightedFocalLoss(
        alpha=1.0, 
        gamma=2.0,
        relation_weights=relation_weights,
        num_objects_weights=num_objects_weights
    )
    optimizer = optim.Adam(model.parameters(), lr=learning_rate, weight_decay=1e-5)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=num_epochs)
    
    # TensorBoard
    writer = SummaryWriter(log_dir)
    
    # 训练循环
    best_loss = float('inf')
    start_epoch = 1
    
    # 尝试从checkpoint恢复
    if resume_from and os.path.exists(resume_from):
        print(f"\n加载checkpoint: {resume_from}")
        try:
            checkpoint = torch.load(resume_from, map_location=device)
            model.load_state_dict(checkpoint['model_state_dict'])
            optimizer.load_state_dict(checkpoint['optimizer_state_dict'])
            if 'scheduler_state_dict' in checkpoint:
                scheduler.load_state_dict(checkpoint['scheduler_state_dict'])
            start_epoch = checkpoint.get('epoch', 1) + 1
            best_loss = checkpoint.get('train_loss', float('inf'))
            print(f"成功加载checkpoint:")
            print(f"  - 从epoch {start_epoch} 继续训练")
            print(f"  - 最佳loss: {best_loss:.4f}")
            if 'train_loss' in checkpoint:
                print(f"  - Checkpoint loss: {checkpoint['train_loss']:.4f}")
        except Exception as e:
            print(f"加载checkpoint失败: {e}")
            print("从头开始训练...")
            start_epoch = 1
            best_loss = float('inf')
    
    for epoch in range(start_epoch, num_epochs + 1):
        train_loss = train_epoch_variable(model, dataloaders, criterion, optimizer, device, epoch)
        scheduler.step()
        
        print(f"Epoch {epoch}/{num_epochs}, Train Loss: {train_loss:.4f}")
        writer.add_scalar('Loss/Train', train_loss, epoch)
        writer.add_scalar('LR', optimizer.param_groups[0]['lr'], epoch)
        
        # 保存最佳模型
        if train_loss < best_loss:
            best_loss = train_loss
            checkpoint_path = os.path.join(save_dir, 'best_model.pth')
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'train_loss': train_loss,
                'max_objects': max_objects,
                'use_attention': True
            }, checkpoint_path)
            print(f"  保存最佳模型: {checkpoint_path}")
        
        # 定期保存checkpoint（每10个epoch）
        if epoch % 10 == 0:
            checkpoint_path = os.path.join(save_dir, f'checkpoint_epoch_{epoch}.pth')
            torch.save({
                'epoch': epoch,
                'model_state_dict': model.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'scheduler_state_dict': scheduler.state_dict(),
                'train_loss': train_loss,
                'best_loss': best_loss,
                'max_objects': max_objects,
                'use_attention': True
            }, checkpoint_path)
            print(f"  保存checkpoint: {checkpoint_path}")
        
        # 每个epoch都保存最新的checkpoint（用于恢复）
        latest_checkpoint_path = os.path.join(save_dir, 'latest_checkpoint.pth')
        torch.save({
            'epoch': epoch,
            'model_state_dict': model.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'scheduler_state_dict': scheduler.state_dict(),
            'train_loss': train_loss,
            'best_loss': best_loss,
            'max_objects': max_objects,
            'use_attention': True
        }, latest_checkpoint_path)
    
    writer.close()
    print("训练完成！")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="使用diversity_test训练模型")
    parser.add_argument("--max_objects", type=int, default=10, help="最大物体数量")
    parser.add_argument("--num_epochs", type=int, default=50, help="训练轮数")
    parser.add_argument("--batch_size", type=int, default=32, help="批次大小")
    parser.add_argument("--learning_rate", type=float, default=1e-4, help="学习率")
    parser.add_argument("--use_ycb", action="store_true", help="使用YCB对象")
    parser.add_argument("--num_samples", type=int, default=10000, help="数据集样本数")
    parser.add_argument("--min_objects", type=int, default=3, help="最小物体数量")
    parser.add_argument("--max_objects_range", type=int, default=10, help="最大物体数量范围")
    parser.add_argument("--physics_steps", type=int, default=20, help="物理模拟步数（减少可加快数据生成，但可能影响稳定性）")
    parser.add_argument("--save_interval", type=int, default=200, help="每N个样本保存一次检查点（减少内存占用，默认200）")
    parser.add_argument("--use_checkpoint", action="store_true", help="如果存在检查点，直接使用检查点数据而不继续生成")
    parser.add_argument("--resume_from", type=str, default=None, help="从指定的checkpoint文件恢复训练（例如：checkpoints/diversity_xxx/latest_checkpoint.pth）")
    parser.add_argument("--no_auto_resume", action="store_true", help="禁用自动恢复训练（默认会自动查找最新的checkpoint）")
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("训练配置")
    print("=" * 60)
    print(f"最大物体数量: {args.max_objects}")
    print(f"物体数量范围: {args.min_objects}-{args.max_objects_range}")
    print(f"训练轮数: {args.num_epochs}")
    print(f"批次大小: {args.batch_size}")
    print(f"学习率: {args.learning_rate}")
    print(f"使用YCB对象: {args.use_ycb}")
    print(f"数据集样本数: {args.num_samples}")
    print(f"物理模拟步数: {args.physics_steps}")
    print("=" * 60)
    print("\n注意：数据生成速度慢的原因：")
    print("1. PyBullet物理模拟（每个样本需要等待物理稳定）")
    print("2. YCB对象加载（每个对象需要从文件加载模型）")
    print("3. 图像渲染（相机图像获取）")
    print("4. 符号状态计算（计算所有物体间的关系）")
    print("\n自注意力机制只影响训练和推理速度，不影响数据生成速度。")
    print("=" * 60)
    print()
    
    train_diversity(
        max_objects=args.max_objects,
        num_epochs=args.num_epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        use_ycb=args.use_ycb,
        num_samples=args.num_samples,
        num_objects_range=(args.min_objects, args.max_objects_range),
        physics_steps=args.physics_steps,
        save_interval=args.save_interval,
        use_checkpoint=args.use_checkpoint,
        resume_from=args.resume_from,
        auto_resume=not args.no_auto_resume
    )

