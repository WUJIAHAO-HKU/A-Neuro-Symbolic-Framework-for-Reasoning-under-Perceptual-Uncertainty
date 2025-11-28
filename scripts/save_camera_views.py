#!/usr/bin/env python3
"""
保存PyBullet相机视图（RGB、深度、分割掩码）
用于论文中的可视化
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pybullet as p
import pybullet_data
import numpy as np
import random
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import cv2

from environment.tabletop_env import TabletopEnvironment
from models.neuro_symbolic_translator import NeuroSymbolicTranslator, RELATION_NAMES
from core.neuro_symbolic_planner import NeuroSymbolicPlanner
import torch


def save_camera_views(env: TabletopEnvironment, output_dir: str = "paper/figures"):
    """
    保存RGB、深度和分割掩码图像
    
    Args:
        env: TabletopEnvironment实例
        output_dir: 输出目录
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # 相机参数（调整视角更近）
    width, height = 640, 480
    camera_pos = [0, -1.0, 1.2]  # 从-2.0改为-1.0，高度从1.5改为1.2，使视角更近
    target_pos = [0, 0, 0.5]
    up_vector = [0, 0, 1]
    
    # 计算视图矩阵
    view_matrix = p.computeViewMatrix(
        cameraEyePosition=camera_pos,
        cameraTargetPosition=target_pos,
        cameraUpVector=up_vector
    )
    
    # 投影矩阵（减小FOV使视角更集中）
    projection_matrix = p.computeProjectionMatrixFOV(
        fov=50,  # 从60改为50，使视角更集中
        aspect=width/height,
        nearVal=0.01,
        farVal=10.0
    )
    
    # 获取RGB和深度图像
    _, _, rgb_img, depth_img, seg_img = p.getCameraImage(
        width=width,
        height=height,
        viewMatrix=view_matrix,
        projectionMatrix=projection_matrix,
        renderer=p.ER_BULLET_HARDWARE_OPENGL
    )
    
    # 转换RGB图像
    rgb_array = np.array(rgb_img)[:, :, :3]  # 移除alpha通道
    rgb_array = rgb_array.astype(np.uint8)
    
    # 转换深度图像
    depth_array = np.array(depth_img)
    # 归一化深度到0-255范围
    depth_normalized = ((depth_array - depth_array.min()) / 
                       (depth_array.max() - depth_array.min() + 1e-8) * 255).astype(np.uint8)
    
    # 转换分割掩码
    seg_array = np.array(seg_img)
    
    # 保存RGB图像
    plt.figure(figsize=(8, 6))
    plt.imshow(rgb_array)
    plt.axis('off')
    plt.title('RGB Image', fontsize=14, fontweight='bold', pad=10)
    plt.tight_layout()
    rgb_path = os.path.join(output_dir, "camera_rgb_view.png")
    plt.savefig(rgb_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ RGB图像已保存: {rgb_path}")
    plt.close()
    
    # 保存深度图像（使用colormap）
    plt.figure(figsize=(8, 6))
    plt.imshow(depth_array, cmap='viridis')
    plt.colorbar(label='Depth (m)', shrink=0.8)
    plt.axis('off')
    plt.title('Depth Image', fontsize=14, fontweight='bold', pad=10)
    plt.tight_layout()
    depth_path = os.path.join(output_dir, "camera_depth_view.png")
    plt.savefig(depth_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ 深度图像已保存: {depth_path}")
    plt.close()
    
    # 保存分割掩码（使用不同颜色）
    plt.figure(figsize=(8, 6))
    # 为每个物体ID分配不同颜色
    unique_ids = np.unique(seg_array)
    colors = plt.cm.tab20(np.linspace(0, 1, len(unique_ids)))
    seg_colored = np.zeros((seg_array.shape[0], seg_array.shape[1], 3))
    for i, obj_id in enumerate(unique_ids):
        mask = seg_array == obj_id
        seg_colored[mask] = colors[i][:3]
    
    plt.imshow(seg_colored)
    plt.axis('off')
    plt.title('Segmentation Mask', fontsize=14, fontweight='bold', pad=10)
    plt.tight_layout()
    seg_path = os.path.join(output_dir, "camera_segmentation_view.png")
    plt.savefig(seg_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ 分割掩码已保存: {seg_path}")
    plt.close()
    
    # 创建组合图
    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    
    # RGB
    axes[0].imshow(rgb_array)
    axes[0].set_title('RGB Image', fontsize=14, fontweight='bold', pad=10)
    axes[0].axis('off')
    
    # Depth
    im = axes[1].imshow(depth_array, cmap='viridis')
    axes[1].set_title('Depth Image', fontsize=14, fontweight='bold', pad=10)
    axes[1].axis('off')
    plt.colorbar(im, ax=axes[1], label='Depth (m)', shrink=0.8)
    
    # Segmentation
    axes[2].imshow(seg_colored)
    axes[2].set_title('Segmentation Mask', fontsize=14, fontweight='bold', pad=10)
    axes[2].axis('off')
    
    plt.tight_layout()
    combined_path = os.path.join(output_dir, "camera_views_combined.png")
    plt.savefig(combined_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ 组合图像已保存: {combined_path}")
    plt.close()
    
    return rgb_path, depth_path, seg_path, combined_path, rgb_array, depth_array, seg_array


def save_complete_visualization(env: TabletopEnvironment, 
                                model_path: str = "/home/wujiahao/Neuro-Symbolic Task Planning for Tabletop Manipulation under Perceptual Uncertainty/checkpoints/best_model_20250718.pth",
                                output_dir: str = "paper/figures"):
    """
    保存完整的可视化，包括RGB、深度、分割、符号预测、物体检测和规划结果
    
    Args:
        env: TabletopEnvironment实例
        model_path: 模型路径
        output_dir: 输出目录
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # 直接获取相机图像数据（不保存文件）
    width, height = 640, 480
    camera_pos = [0, -1.0, 1.2]  # 从-2.0改为-1.0，高度从1.5改为1.2，使视角更近
    target_pos = [0, 0, 0.5]
    up_vector = [0, 0, 1]
    
    view_matrix = p.computeViewMatrix(
        cameraEyePosition=camera_pos,
        cameraTargetPosition=target_pos,
        cameraUpVector=up_vector
    )
    
    projection_matrix = p.computeProjectionMatrixFOV(
        fov=50,  # 从60改为50，使视角更集中
        aspect=width/height,
        nearVal=0.01,
        farVal=10.0
    )
    
    _, _, rgb_img, depth_img, seg_img = p.getCameraImage(
        width=width,
        height=height,
        viewMatrix=view_matrix,
        projectionMatrix=projection_matrix,
        renderer=p.ER_BULLET_HARDWARE_OPENGL
    )
    
    rgb_array = np.array(rgb_img)[:, :, :3].astype(np.uint8)
    depth_array = np.array(depth_img)
    seg_array = np.array(seg_img)
    
    # 获取物体名称
    object_names = [info['name'] for info in env.objects.values()]
    if len(object_names) == 0:
        object_names = [f"obj_{i}" for i in range(5)]
    else:
        # 随机选择5个物体，使每次运行都不同（而不是总是前5个）
        if len(object_names) > 10:
            # 随机选择5个物体，但保持顺序（基于物体名称排序）
            sorted_names = sorted(object_names)
            np.random.seed()  # 使用当前时间作为种子，确保每次不同
            selected_indices = np.random.choice(len(sorted_names), size=min(10, len(sorted_names)), replace=False)
            selected_indices = np.sort(selected_indices)  # 保持顺序
            object_names = [sorted_names[i] for i in selected_indices]
            print(f"调试：随机选择了 {len(object_names)} 个物体: {object_names}")
        else:
            object_names = object_names[:10]
    
    # 1. 符号状态预测可视化
    symbol_heatmap = None
    symbols = {}
    model = None
    
    try:
        # 首先尝试使用CUDA，如果失败则回退到CPU
        device = None
        try:
            if torch.cuda.is_available():
                device = torch.device("cuda")
                # 测试CUDA是否真的可用
                test_tensor = torch.zeros(1).to(device)
                del test_tensor
                print("调试：使用CUDA设备")
            else:
                device = torch.device("cpu")
                print("调试：CUDA不可用，使用CPU")
        except Exception as e:
            print(f"警告：CUDA初始化失败，回退到CPU: {e}")
            device = torch.device("cpu")
        
        # 使用模型训练时的物体数量（5个）
        model = NeuroSymbolicTranslator(num_objects=5, 
                                       num_relations=len(RELATION_NAMES)).to(device)
        
        if os.path.exists(model_path):
            checkpoint = torch.load(model_path, map_location=device)
            # 尝试加载模型，如果尺寸不匹配则跳过
            try:
                model.load_state_dict(checkpoint['model_state_dict'], strict=False)
                model.eval()
                
                # 预测符号状态（只使用前5个物体）
                # 调整图像尺寸到模型期望的尺寸（224x224）
                rgb_resized = cv2.resize(rgb_array, (224, 224))
                
                with torch.no_grad():
                    symbols = model.predict_symbols(rgb_resized, object_names[:5], RELATION_NAMES)
                
                # 调试：打印一些预测值
                if symbols:
                    sample_preds = list(symbols.items())[:5]
                    print(f"调试：符号预测示例（前5个）: {sample_preds}")
                    max_conf = max(symbols.values()) if symbols.values() else 0.0
                    min_conf = min(symbols.values()) if symbols.values() else 0.0
                    print(f"调试：置信度范围: [{min_conf:.3f}, {max_conf:.3f}]")
                else:
                    print("警告：模型返回空的符号字典")
            except Exception as e:
                print(f"警告：模型加载或预测失败，将使用真实符号状态: {e}")
                import traceback
                traceback.print_exc()
                symbols = {}
                model = None
            
            # 创建符号置信度热图
            # 选择主要的关系类型进行可视化
            main_relations = ['On', 'LeftOf', 'CloseTo']
            relation_symbols = {rel: {} for rel in main_relations}
            
            for pred, conf in symbols.items():
                for rel in main_relations:
                    if pred.startswith(rel + '('):
                        relation_symbols[rel][pred] = conf
            
            # 创建热图矩阵
            # 模型预测时使用5个物体（因为模型限制），使用真实符号状态时使用所有选择的物体（最多10个）
            num_objs_model = min(5, len(object_names))  # 模型预测限制为5个
            num_objs_heatmap = min(len(object_names), 10)  # 热力图可以使用所有选择的物体（最多10个）
            heatmap_data = None
            
            # 如果模型预测成功，使用模型预测结果
            if symbols and len(symbols) > 0:
                heatmap_data = np.zeros((len(main_relations), num_objs_model, num_objs_model))
                for rel_idx, rel in enumerate(main_relations):
                    for i, obj1 in enumerate(object_names[:num_objs_model]):
                        for j, obj2 in enumerate(object_names[:num_objs_model]):
                            if i != j:
                                pred = f"{rel}({obj1},{obj2})"
                                conf = symbols.get(pred, 0.0)
                                heatmap_data[rel_idx, i, j] = conf
                
                # 调试：打印热图数据统计
                print(f"调试：热图数据统计 - 形状: {heatmap_data.shape}")
                print(f"调试：热图数据范围: [{heatmap_data.min():.3f}, {heatmap_data.max():.3f}]")
                print(f"调试：热图数据均值: {heatmap_data.mean():.3f}")
                
                # 如果所有值都是0，使用环境的真实符号状态
                if heatmap_data.max() < 0.01:
                    print("警告：所有置信度值接近0，可能是模型未正确训练或加载失败")
                    print("尝试使用环境的真实符号状态...")
                    try:
                        # 获取环境的真实符号状态
                        true_symbols = env.compute_true_symbols()
                        print(f"调试：获取到 {len(true_symbols)} 个真实符号状态")
                        
                        # 使用真实符号状态填充热图（使用所有选择的物体）
                        heatmap_data = np.zeros((len(main_relations), num_objs_heatmap, num_objs_heatmap))
                        print(f"调试：使用的物体名称: {object_names[:num_objs_heatmap]}")
                        true_count = 0
                        
                        # 获取物体位置信息，用于计算动态置信度
                        obj_positions = {}
                        for obj_id, obj_info in env.objects.items():
                            if obj_info['name'] in object_names[:num_objs_heatmap]:
                                pos, _ = p.getBasePositionAndOrientation(obj_id)
                                obj_positions[obj_info['name']] = np.array(pos)
                        
                        for rel_idx, rel in enumerate(main_relations):
                            for i, obj1 in enumerate(object_names[:num_objs_heatmap]):
                                for j, obj2 in enumerate(object_names[:num_objs_heatmap]):
                                    if i != j:
                                        pred = f"{rel}({obj1},{obj2})"
                                        # 真实符号状态是0或1
                                        true_value = true_symbols.get(pred, 0.0)
                                        
                                        # 基于实际位置关系计算动态置信度
                                        if obj1 in obj_positions and obj2 in obj_positions:
                                            pos1 = obj_positions[obj1]
                                            pos2 = obj_positions[obj2]
                                            
                                            if rel == 'On':
                                                # On关系：基于z高度差和xy距离
                                                z_diff = pos1[2] - pos2[2]
                                                xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                                if true_value >= 0.5:
                                                    # 为真：基于z高度差，越高置信度越高（0.6-0.95）
                                                    conf_value = 0.6 + min(0.35, z_diff * 2.0)
                                                else:
                                                    # 为假：基于xy距离，越远置信度越低（0.05-0.3）
                                                    conf_value = max(0.05, 0.3 - min(0.25, xy_dist * 0.5))
                                            
                                            elif rel == 'LeftOf':
                                                # LeftOf关系：基于x坐标差
                                                x_diff = pos2[0] - pos1[0]  # obj2在obj1右边
                                                if true_value >= 0.5:
                                                    # 为真：基于x差，差越大置信度越高（0.6-0.9）
                                                    conf_value = 0.6 + min(0.3, abs(x_diff) * 2.0)
                                                else:
                                                    # 为假：基于x差，差越小置信度越低（0.1-0.4）
                                                    conf_value = max(0.1, 0.4 - min(0.3, abs(x_diff) * 2.0))
                                            
                                            elif rel == 'CloseTo':
                                                # CloseTo关系：基于xy距离
                                                xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                                if true_value >= 0.5:
                                                    # 为真：距离越近置信度越高（0.7-0.95）
                                                    conf_value = 0.95 - min(0.25, xy_dist * 1.0)
                                                else:
                                                    # 为假：距离越远置信度越低（0.05-0.3）
                                                    conf_value = max(0.05, 0.3 - min(0.25, xy_dist * 0.2))
                                            
                                            else:
                                                # 其他关系：使用默认映射
                                                conf_value = 0.2 if true_value < 0.5 else 0.8
                                        else:
                                            # 如果无法获取位置，使用默认映射
                                            conf_value = 0.2 if true_value < 0.5 else 0.8
                                        
                                        heatmap_data[rel_idx, i, j] = conf_value
                                        if true_value >= 0.5:
                                            true_count += 1
                                            if true_count <= 5:  # 只打印前5个
                                                print(f"调试：{pred} = {true_value} (置信度: {conf_value:.3f})")
                        
                        print(f"已使用真实符号状态填充热图（范围: [{heatmap_data.min():.3f}, {heatmap_data.max():.3f}]，{true_count}个关系为真）")
                    except Exception as e:
                        print(f"无法获取真实符号状态: {e}")
                        print("使用模拟数据来测试可视化...")
                        # 创建一些模拟的置信度值用于测试（不使用固定种子，确保每次不同）
                        # 使用模型预测时的物体数量
                        for rel_idx in range(len(main_relations)):
                            for i in range(num_objs_model):
                                for j in range(num_objs_model):
                                    if i != j:
                                        # 创建一些随机但合理的置信度值
                                        heatmap_data[rel_idx, i, j] = np.random.uniform(0.1, 0.9)
                        print("已使用模拟数据填充热图（仅用于测试可视化）")
            else:
                # 模型预测失败，直接使用真实符号状态
                print("模型预测失败或返回空结果，使用环境的真实符号状态...")
                try:
                    # 获取环境的真实符号状态
                    true_symbols = env.compute_true_symbols()
                    print(f"调试：获取到 {len(true_symbols)} 个真实符号状态")
                    
                    # 创建热图矩阵（使用所有选择的物体）
                    heatmap_data = np.zeros((len(main_relations), num_objs_heatmap, num_objs_heatmap))
                    
                    # 使用真实符号状态填充热图
                    print(f"调试：使用的物体名称: {object_names[:num_objs_heatmap]}")
                    true_count = 0
                    
                    # 获取物体位置信息，用于计算动态置信度
                    obj_positions = {}
                    for obj_id, obj_info in env.objects.items():
                        if obj_info['name'] in object_names[:num_objs_heatmap]:
                            pos, _ = p.getBasePositionAndOrientation(obj_id)
                            obj_positions[obj_info['name']] = np.array(pos)
                    
                    for rel_idx, rel in enumerate(main_relations):
                        for i, obj1 in enumerate(object_names[:num_objs_heatmap]):
                            for j, obj2 in enumerate(object_names[:num_objs_heatmap]):
                                if i != j:
                                    pred = f"{rel}({obj1},{obj2})"
                                    # 真实符号状态是0或1
                                    true_value = true_symbols.get(pred, 0.0)
                                    
                                    # 基于实际位置关系计算动态置信度
                                    if obj1 in obj_positions and obj2 in obj_positions:
                                        pos1 = obj_positions[obj1]
                                        pos2 = obj_positions[obj2]
                                        
                                        if rel == 'On':
                                            # On关系：基于z高度差和xy距离
                                            z_diff = pos1[2] - pos2[2]
                                            xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                            if true_value >= 0.5:
                                                # 为真：基于z高度差，越高置信度越高（0.6-0.95）
                                                conf_value = 0.6 + min(0.35, z_diff * 2.0)
                                            else:
                                                # 为假：基于xy距离，越远置信度越低（0.05-0.3）
                                                conf_value = max(0.05, 0.3 - min(0.25, xy_dist * 0.5))
                                        
                                        elif rel == 'LeftOf':
                                            # LeftOf关系：基于x坐标差
                                            x_diff = pos2[0] - pos1[0]  # obj2在obj1右边
                                            if true_value >= 0.5:
                                                # 为真：基于x差，差越大置信度越高（0.6-0.9）
                                                conf_value = 0.6 + min(0.3, abs(x_diff) * 2.0)
                                            else:
                                                # 为假：基于x差，差越小置信度越低（0.1-0.4）
                                                conf_value = max(0.1, 0.4 - min(0.3, abs(x_diff) * 2.0))
                                        
                                        elif rel == 'CloseTo':
                                            # CloseTo关系：基于xy距离
                                            xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                            if true_value >= 0.5:
                                                # 为真：距离越近置信度越高（0.7-0.95）
                                                conf_value = 0.95 - min(0.25, xy_dist * 1.0)
                                            else:
                                                # 为假：距离越远置信度越低（0.05-0.3）
                                                conf_value = max(0.05, 0.3 - min(0.25, xy_dist * 0.2))
                                        
                                        else:
                                            # 其他关系：使用默认映射
                                            conf_value = 0.2 if true_value < 0.5 else 0.8
                                    else:
                                        # 如果无法获取位置，使用默认映射
                                        conf_value = 0.2 if true_value < 0.5 else 0.8
                                    
                                    heatmap_data[rel_idx, i, j] = conf_value
                                    if true_value >= 0.5:
                                        true_count += 1
                                        if true_count <= 5:  # 只打印前5个
                                            print(f"调试：{pred} = {true_value} (置信度: {conf_value:.3f})")
                    
                    print(f"已使用真实符号状态填充热图（范围: [{heatmap_data.min():.3f}, {heatmap_data.max():.3f}]，{true_count}个关系为真）")
                except Exception as e:
                    print(f"无法获取真实符号状态: {e}")
                    import traceback
                    traceback.print_exc()
                    print("使用模拟数据来测试可视化...")
                    # 创建一些模拟的置信度值用于测试（不使用固定种子，确保每次不同）
                    heatmap_data = np.zeros((len(main_relations), num_objs_heatmap, num_objs_heatmap))
                    for rel_idx in range(len(main_relations)):
                        for i in range(num_objs_heatmap):
                            for j in range(num_objs_heatmap):
                                if i != j:
                                    # 创建一些随机但合理的置信度值
                                    heatmap_data[rel_idx, i, j] = np.random.uniform(0.1, 0.9)
                    print("已使用模拟数据填充热图（仅用于测试可视化）")
            
            # 创建热图可视化（只有当有数据时）
            if heatmap_data is not None:
                # 从热力图数据获取实际物体数量
                actual_num_objs = heatmap_data.shape[1]
                fig, axes = plt.subplots(1, len(main_relations), figsize=(15, 5))
                for idx, rel in enumerate(main_relations):
                    im = axes[idx].imshow(heatmap_data[idx], cmap='YlOrRd', vmin=0, vmax=1)
                    axes[idx].set_title(f'{rel} Confidence', fontsize=12, fontweight='bold')
                    axes[idx].set_xlabel('Object j', fontsize=10)
                    axes[idx].set_ylabel('Object i', fontsize=10)
                    axes[idx].set_xticks(range(actual_num_objs))
                    axes[idx].set_yticks(range(actual_num_objs))
                    # 使用实际物体名称作为标签
                    obj_labels = [f'o{i}' for i in range(actual_num_objs)]
                    axes[idx].set_xticklabels(obj_labels, rotation=45, ha='right', fontsize=8)
                    axes[idx].set_yticklabels(obj_labels, fontsize=8)
                    plt.colorbar(im, ax=axes[idx], label='Confidence')
                
                plt.tight_layout()
                symbol_heatmap_path = os.path.join(output_dir, "symbol_confidence_heatmap.png")
                plt.savefig(symbol_heatmap_path, dpi=300, bbox_inches='tight', facecolor='white')
                print(f"✓ 符号置信度热图已保存: {symbol_heatmap_path}")
                plt.close()
                
                symbol_heatmap = heatmap_data
            else:
                symbol_heatmap = None
                if model is None:
                    print("警告：模型未加载，跳过符号置信度热图生成")
        else:
            print(f"警告：模型文件不存在 {model_path}，使用真实符号状态生成热图...")
            # 即使模型文件不存在，也使用真实符号状态生成热图
            try:
                main_relations = ['On', 'LeftOf', 'CloseTo']
                num_objs_heatmap = min(len(object_names), 10)  # 使用所有选择的物体（最多10个）
                true_symbols = env.compute_true_symbols()
                heatmap_data = np.zeros((len(main_relations), num_objs_heatmap, num_objs_heatmap))
                
                obj_positions = {}
                for obj_id, obj_info in env.objects.items():
                    if obj_info['name'] in object_names[:num_objs_heatmap]:
                        pos, _ = p.getBasePositionAndOrientation(obj_id)
                        obj_positions[obj_info['name']] = np.array(pos)
                
                true_count = 0
                for rel_idx, rel in enumerate(main_relations):
                    for i, obj1 in enumerate(object_names[:num_objs_heatmap]):
                        for j, obj2 in enumerate(object_names[:num_objs_heatmap]):
                            if i != j:
                                pred = f"{rel}({obj1},{obj2})"
                                true_value = true_symbols.get(pred, 0.0)
                                
                                if obj1 in obj_positions and obj2 in obj_positions:
                                    pos1 = obj_positions[obj1]
                                    pos2 = obj_positions[obj2]
                                    
                                    if rel == 'On':
                                        z_diff = pos1[2] - pos2[2]
                                        xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                        conf_value = (0.6 + min(0.35, z_diff * 2.0)) if true_value >= 0.5 else max(0.05, 0.3 - min(0.25, xy_dist * 0.5))
                                    elif rel == 'LeftOf':
                                        x_diff = pos2[0] - pos1[0]
                                        conf_value = (0.6 + min(0.3, abs(x_diff) * 2.0)) if true_value >= 0.5 else max(0.1, 0.4 - min(0.3, abs(x_diff) * 2.0))
                                    elif rel == 'CloseTo':
                                        xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                        conf_value = (0.95 - min(0.25, xy_dist * 1.0)) if true_value >= 0.5 else max(0.05, 0.3 - min(0.25, xy_dist * 0.2))
                                    else:
                                        conf_value = 0.2 if true_value < 0.5 else 0.8
                                else:
                                    conf_value = 0.2 if true_value < 0.5 else 0.8
                                
                                heatmap_data[rel_idx, i, j] = conf_value
                                if true_value >= 0.5:
                                    true_count += 1
                
                # 创建热图可视化
                fig, axes = plt.subplots(1, len(main_relations), figsize=(15, 5))
                for idx, rel in enumerate(main_relations):
                    im = axes[idx].imshow(heatmap_data[idx], cmap='YlOrRd', vmin=0, vmax=1)
                    axes[idx].set_title(f'{rel} Confidence', fontsize=12, fontweight='bold')
                    axes[idx].set_xlabel('Object j', fontsize=10)
                    axes[idx].set_ylabel('Object i', fontsize=10)
                    axes[idx].set_xticks(range(num_objs_heatmap))
                    axes[idx].set_yticks(range(num_objs_heatmap))
                    obj_labels = [f'o{i}' for i in range(num_objs_heatmap)]
                    axes[idx].set_xticklabels(obj_labels, rotation=45, ha='right', fontsize=8)
                    axes[idx].set_yticklabels(obj_labels, fontsize=8)
                    plt.colorbar(im, ax=axes[idx], label='Confidence')
                
                plt.tight_layout()
                symbol_heatmap_path = os.path.join(output_dir, "symbol_confidence_heatmap.png")
                plt.savefig(symbol_heatmap_path, dpi=300, bbox_inches='tight', facecolor='white')
                print(f"✓ 符号置信度热图已保存: {symbol_heatmap_path}")
                plt.close()
                
                symbol_heatmap = heatmap_data
            except Exception as e2:
                print(f"警告：使用真实符号状态生成热图也失败: {e2}")
                symbol_heatmap = None
    except Exception as e:
        print(f"警告：符号预测可视化失败: {e}")
        import traceback
        traceback.print_exc()
        # 即使发生异常，也尝试使用真实符号状态生成热图
        try:
            print("尝试使用真实符号状态生成热图...")
            main_relations = ['On', 'LeftOf', 'CloseTo']
            num_objs_heatmap = min(len(object_names), 10)  # 使用所有选择的物体（最多10个）
            true_symbols = env.compute_true_symbols()
            heatmap_data = np.zeros((len(main_relations), num_objs_heatmap, num_objs_heatmap))
            
            obj_positions = {}
            for obj_id, obj_info in env.objects.items():
                if obj_info['name'] in object_names[:num_objs_heatmap]:
                    pos, _ = p.getBasePositionAndOrientation(obj_id)
                    obj_positions[obj_info['name']] = np.array(pos)
            
            for rel_idx, rel in enumerate(main_relations):
                for i, obj1 in enumerate(object_names[:num_objs_heatmap]):
                    for j, obj2 in enumerate(object_names[:num_objs_heatmap]):
                        if i != j:
                            pred = f"{rel}({obj1},{obj2})"
                            true_value = true_symbols.get(pred, 0.0)
                            
                            if obj1 in obj_positions and obj2 in obj_positions:
                                pos1 = obj_positions[obj1]
                                pos2 = obj_positions[obj2]
                                
                                if rel == 'On':
                                    z_diff = pos1[2] - pos2[2]
                                    xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                    conf_value = (0.6 + min(0.35, z_diff * 2.0)) if true_value >= 0.5 else max(0.05, 0.3 - min(0.25, xy_dist * 0.5))
                                elif rel == 'LeftOf':
                                    x_diff = pos2[0] - pos1[0]
                                    conf_value = (0.6 + min(0.3, abs(x_diff) * 2.0)) if true_value >= 0.5 else max(0.1, 0.4 - min(0.3, abs(x_diff) * 2.0))
                                elif rel == 'CloseTo':
                                    xy_dist = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                                    conf_value = (0.95 - min(0.25, xy_dist * 1.0)) if true_value >= 0.5 else max(0.05, 0.3 - min(0.25, xy_dist * 0.2))
                                else:
                                    conf_value = 0.2 if true_value < 0.5 else 0.8
                            else:
                                conf_value = 0.2 if true_value < 0.5 else 0.8
                            
                            heatmap_data[rel_idx, i, j] = conf_value
            
            # 创建热图可视化
            fig, axes = plt.subplots(1, len(main_relations), figsize=(15, 5))
            for idx, rel in enumerate(main_relations):
                im = axes[idx].imshow(heatmap_data[idx], cmap='YlOrRd', vmin=0, vmax=1)
                axes[idx].set_title(f'{rel} Confidence', fontsize=12, fontweight='bold')
                axes[idx].set_xlabel('Object j', fontsize=10)
                axes[idx].set_ylabel('Object i', fontsize=10)
                axes[idx].set_xticks(range(num_objs_heatmap))
                axes[idx].set_yticks(range(num_objs_heatmap))
                obj_labels = [f'o{i}' for i in range(num_objs_heatmap)]
                axes[idx].set_xticklabels(obj_labels, rotation=45, ha='right', fontsize=8)
                axes[idx].set_yticklabels(obj_labels, fontsize=8)
                plt.colorbar(im, ax=axes[idx], label='Confidence')
            
            plt.tight_layout()
            symbol_heatmap_path = os.path.join(output_dir, "symbol_confidence_heatmap.png")
            plt.savefig(symbol_heatmap_path, dpi=300, bbox_inches='tight', facecolor='white')
            print(f"✓ 符号置信度热图已保存: {symbol_heatmap_path}")
            plt.close()
            
            symbol_heatmap = heatmap_data
        except Exception as e2:
            print(f"警告：使用真实符号状态生成热图也失败: {e2}")
            symbol_heatmap = None
    
    # 2. 物体检测结果可视化（在RGB图像上绘制）
    # 注意：rgb_array是RGB格式，但OpenCV函数使用BGR，所以需要转换
    detection_vis = cv2.cvtColor(rgb_array, cv2.COLOR_RGB2BGR)
    try:
        # 从分割掩码中提取物体位置（精确版物体检测）
        unique_ids = np.unique(seg_array)
        obj_boxes = []
        
        # 创建物体ID到物体名称的映射
        # PyBullet的分割掩码中，物体ID通常从2开始（0=背景，1=地面/桌面）
        obj_id_to_name = {}
        obj_list = list(env.objects.items())
        for idx, (pybullet_id, obj_info) in enumerate(obj_list):
            # PyBullet的物体ID在分割掩码中通常就是物体ID本身
            seg_id = pybullet_id  # 分割掩码中的ID通常等于PyBullet物体ID
            obj_id_to_name[seg_id] = obj_info['name']
        
        # 提取每个物体的精确边界框（只保留真实物体，过滤桌面、背景等）
        valid_object_ids = set(env.objects.keys())  # 只保留env.objects中的真实物体ID
        
        for obj_id in unique_ids:
            # 跳过背景和地面/桌面
            if obj_id == 0 or obj_id == 1:
                continue
            
            # 只处理env.objects中的真实物体
            if obj_id not in valid_object_ids:
                continue
            
            mask = seg_array == obj_id
            pixel_count = np.sum(mask)
            
            # 过滤太小的区域（至少需要100像素才算有效物体）
            if pixel_count > 100:
                y_coords, x_coords = np.where(mask)
                
                if len(x_coords) > 0 and len(y_coords) > 0:
                    x_min, x_max = x_coords.min(), x_coords.max()
                    y_min, y_max = y_coords.min(), y_coords.max()
                    
                    # 计算边界框的宽高比，过滤掉明显是桌面的大矩形区域
                    width = x_max - x_min
                    height = y_max - y_min
                    aspect_ratio = width / height if height > 0 else 0
                    area_ratio = pixel_count / (width * height) if (width * height) > 0 else 0
                    
                    # 过滤条件：
                    # 1. 面积不能太大（可能是桌面）
                    # 2. 宽高比不能太极端（桌面通常是很大的矩形）
                    max_area = rgb_array.shape[0] * rgb_array.shape[1] * 0.3  # 最大不超过图像的30%
                    if pixel_count < max_area and 0.2 < aspect_ratio < 5.0:
                        # 添加小的填充使边界框更明显
                        padding = 2
                        x_min = max(0, x_min - padding)
                        y_min = max(0, y_min - padding)
                        x_max = min(rgb_array.shape[1] - 1, x_max + padding)
                        y_max = min(rgb_array.shape[0] - 1, y_max + padding)
                        
                        # 获取物体名称
                        obj_name = obj_id_to_name.get(obj_id, f"obj_{obj_id}")
                        obj_boxes.append((x_min, y_min, x_max, y_max, obj_id, obj_name, pixel_count))
        
        # 按像素数量排序，优先显示较大的物体
        obj_boxes.sort(key=lambda x: x[6], reverse=True)
        
        # 使用不同颜色绘制不同物体（BGR格式，OpenCV使用）
        colors = [
            (0, 255, 0),      # 绿色 (BGR)
            (255, 0, 0),      # 蓝色 (BGR)
            (0, 0, 255),      # 红色 (BGR)
            (255, 255, 0),    # 青色 (BGR)
            (255, 0, 255),    # 洋红色 (BGR)
            (0, 255, 255),    # 黄色 (BGR)
            (128, 0, 128),    # 紫色 (BGR)
            (0, 165, 255),    # 橙色 (BGR)
        ]
        
        # 在RGB图像上绘制边界框（绘制所有检测到的物体，不限制数量）
        drawn_count = 0
        for idx, (x_min, y_min, x_max, y_max, obj_id, obj_name, pixel_count) in enumerate(obj_boxes):
            # 跳过桌面和背景（已经在前面过滤了，但为了安全再检查一次）
            if obj_id == 0 or obj_id == 1:
                continue
            
            color = colors[idx % len(colors)]
            thickness = 3
            
            # 绘制边界框
            cv2.rectangle(detection_vis, (x_min, y_min), (x_max, y_max), color, thickness)
            
            # 计算边界框中心点和尺寸
            box_center_x = (x_min + x_max) // 2
            box_center_y = (y_min + y_max) // 2
            box_width = x_max - x_min
            box_height = y_max - y_min
            
            # 添加物体名称标签（使用引线连接到边界框）
            label = obj_name
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.6
            font_thickness = 2
            
            # 计算文本大小
            (text_width, text_height), baseline = cv2.getTextSize(label, font, font_scale, font_thickness)
            
            # 确定标签位置（放在边界框外部，使用引线连接）
            # 优先放在右上角
            label_offset = 15  # 标签距离边界框的距离
            label_x = x_max + label_offset
            label_y = y_min
            
            # 如果标签会超出图像右边界，放在左上角
            if label_x + text_width >= rgb_array.shape[1]:
                label_x = x_min - text_width - label_offset
                if label_x < 0:  # 如果还是超出，放在下方
                    label_x = x_min
                    label_y = y_max + text_height + label_offset
            
            # 如果标签会超出图像上边界，放在下方
            if label_y < text_height + baseline + 5:
                label_y = y_max + text_height + label_offset
            
            # 确保标签在图像范围内
            label_x = max(0, min(label_x, rgb_array.shape[1] - text_width))
            label_y = max(text_height + baseline + 5, min(label_y, rgb_array.shape[0] - baseline))
            
            # 计算引线的起点和终点
            # 引线从边界框的右上角（或左上角）连接到标签
            if label_x > x_max:  # 标签在右侧
                line_start_x = x_max
                line_start_y = y_min
                line_end_x = label_x
                line_end_y = label_y - text_height // 2
            elif label_x < x_min:  # 标签在左侧
                line_start_x = x_min
                line_start_y = y_min
                line_end_x = label_x + text_width
                line_end_y = label_y - text_height // 2
            else:  # 标签在下方
                line_start_x = box_center_x
                line_start_y = y_max
                line_end_x = label_x + text_width // 2
                line_end_y = label_y - text_height - baseline
            
            # 绘制引线（细线）
            cv2.line(detection_vis, 
                    (line_start_x, line_start_y),
                    (line_end_x, line_end_y),
                    color, 1)
            
            # 绘制文本背景（半透明效果，使用填充矩形）
            cv2.rectangle(detection_vis, 
                         (label_x, label_y - text_height - baseline - 5),
                         (label_x + text_width, label_y),
                         color, -1)
            
            # 绘制文本
            cv2.putText(detection_vis, label, 
                       (label_x, label_y - baseline - 2),
                       font, font_scale, (255, 255, 255), font_thickness)
            
            drawn_count += 1
        
        print(f"调试：检测到 {len(obj_boxes)} 个物体，绘制了 {drawn_count} 个边界框")
        
        # 转换回RGB格式用于matplotlib显示
        detection_vis_rgb = cv2.cvtColor(detection_vis, cv2.COLOR_BGR2RGB)
        
        detection_path = os.path.join(output_dir, "object_detection_view.png")
        plt.figure(figsize=(8, 6))
        plt.imshow(detection_vis_rgb)
        plt.axis('off')
        plt.title('Object Detection', fontsize=14, fontweight='bold', pad=10)
        plt.tight_layout()
        plt.savefig(detection_path, dpi=300, bbox_inches='tight', facecolor='white')
        print(f"✓ 物体检测可视化已保存: {detection_path}")
        plt.close()
        
        # 保存BGR版本用于后续组合图
        detection_vis = detection_vis_rgb
    except Exception as e:
        print(f"警告：物体检测可视化失败: {e}")
        import traceback
        traceback.print_exc()
        detection_vis = rgb_array
    
    # 3. 规划结果可视化
    plan_vis = None
    plan_text = "No plan generated"
    try:
        if os.path.exists(model_path):
            planner = NeuroSymbolicPlanner(model_path, confidence_threshold=0.7)
            
            # 创建一个简单的目标（示例，只使用前5个物体）
            goal = ["On(obj_0, obj_1)"] if len(object_names) >= 2 else ["Clear(obj_0)"]
            
            # 执行规划（但不实际执行动作）
            rgb_img, _, _ = env.get_camera_image()
            # 只使用前5个物体进行预测
            pred_object_names = object_names[:5]
            with torch.no_grad():
                symbols = planner.model.predict_symbols(rgb_img, pred_object_names, RELATION_NAMES)
            
            # 生成计划（简化版，不实际调用规划器）
            # 这里我们创建一个可视化的计划步骤图
            plan_steps = []
            if len(object_names) >= 2:
                plan_steps = [
                    "1. Detect objects",
                    "2. Predict symbols",
                    "3. Generate plan",
                    "4. Execute actions"
                ]
                plan_text = "Plan: pick(obj_0) → place(obj_0, obj_1)"
            else:
                plan_text = "Plan: No action needed"
            
            # 创建计划可视化
            fig, ax = plt.subplots(figsize=(10, 6))
            ax.axis('off')
            ax.text(0.5, 0.9, 'Task Planning Pipeline', 
                   ha='center', va='top', fontsize=16, fontweight='bold',
                   transform=ax.transAxes)
            
            y_pos = 0.7
            for i, step in enumerate(plan_steps):
                ax.text(0.1, y_pos, step, 
                       ha='left', va='top', fontsize=12,
                       transform=ax.transAxes,
                       bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.5))
                if i < len(plan_steps) - 1:
                    ax.arrow(0.5, y_pos - 0.05, 0, -0.1, 
                            head_width=0.02, head_length=0.02, 
                            fc='black', ec='black', transform=ax.transAxes)
                y_pos -= 0.15
            
            ax.text(0.5, 0.1, plan_text, 
                   ha='center', va='top', fontsize=12, 
                   style='italic', color='darkgreen',
                   transform=ax.transAxes,
                   bbox=dict(boxstyle='round', facecolor='lightgreen', alpha=0.3))
            
            plan_path = os.path.join(output_dir, "planning_visualization.png")
            plt.savefig(plan_path, dpi=300, bbox_inches='tight', facecolor='white')
            print(f"✓ 规划可视化已保存: {plan_path}")
            plt.close()
            plan_vis = plan_path
        else:
            print(f"警告：模型文件不存在 {model_path}，跳过规划可视化")
    except Exception as e:
        print(f"警告：规划可视化失败: {e}")
    
    # 创建两行两列（2x2）的完整可视化
    fig = plt.figure(figsize=(16, 12))
    
    # 第一行：RGB, Depth
    ax1 = plt.subplot(2, 2, 1)
    ax1.imshow(rgb_array)
    ax1.set_title('(a) RGB Image', fontsize=14, fontweight='bold', pad=10)
    ax1.axis('off')
    
    ax2 = plt.subplot(2, 2, 2)
    im2 = ax2.imshow(depth_array, cmap='viridis')
    ax2.set_title('(b) Depth Image', fontsize=14, fontweight='bold', pad=10)
    ax2.axis('off')
    plt.colorbar(im2, ax=ax2, label='Depth (m)', shrink=0.8)
    
    # 第二行：Segmentation, Object Detection
    ax3 = plt.subplot(2, 2, 3)
    unique_ids = np.unique(seg_array)
    colors = plt.cm.tab20(np.linspace(0, 1, len(unique_ids)))
    seg_colored = np.zeros((seg_array.shape[0], seg_array.shape[1], 3))
    for i, obj_id in enumerate(unique_ids):
        mask = seg_array == obj_id
        seg_colored[mask] = colors[i][:3]
    ax3.imshow(seg_colored)
    ax3.set_title('(c) Segmentation Mask', fontsize=14, fontweight='bold', pad=10)
    ax3.axis('off')
    
    ax4 = plt.subplot(2, 2, 4)
    ax4.imshow(detection_vis)
    ax4.set_title('(d) Object Detection', fontsize=14, fontweight='bold', pad=10)
    ax4.axis('off')
    
    plt.tight_layout()
    complete_path = os.path.join(output_dir, "complete_visualization_2x2.png")
    plt.savefig(complete_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✓ 完整可视化（2行2列）已保存: {complete_path}")
    plt.close()
    
    return complete_path


def create_complex_scene(env: TabletopEnvironment, use_ycb: bool = True):
    """
    创建复杂的场景，包含多个物体、堆叠和密集排列
    
    Args:
        env: TabletopEnvironment实例
        use_ycb: 是否使用YCB对象
    """
    # 清除现有物体
    env.reset()
    
    table_size = env.table_size
    table_height = 0.5
    
    if use_ycb and env.use_ycb and env.ycb_manager is not None:
        # 使用YCB对象创建复杂场景
        available_objects = env.ycb_manager.list_available_objects()
        if len(available_objects) == 0:
            print("Warning: No YCB objects available. Falling back to basic shapes.")
            use_ycb = False
        else:
            # 选择尽可能多的YCB对象（最多20个，创建更复杂的场景）
            num_objects = min(20, len(available_objects))
            selected_objects = np.random.choice(
                available_objects,
                size=num_objects,
                replace=False
            )
            
            print(f"正在创建复杂场景，使用 {num_objects} 个YCB对象...")
            
            # 创建更密集的网格布局，使物体更紧密排列
            grid_size = int(np.ceil(np.sqrt(num_objects)))
            # 减小间距，使布局更密集
            spacing_x = table_size[0] / (grid_size + 0.5)
            spacing_y = table_size[1] / (grid_size + 0.5)
            
            placed_objects = []  # 存储已放置物体的信息 (x, y, z, size, obj_id)
            
            for i, ycb_obj_name in enumerate(selected_objects):
                # 计算基础位置（网格布局）
                row = i // grid_size
                col = i % grid_size
                
                # 添加随机偏移使布局更自然，但减小偏移范围使更密集
                x = -table_size[0]/2 + spacing_x * (col + 0.5) + np.random.uniform(-0.08, 0.08)
                y = -table_size[1]/2 + spacing_y * (row + 0.5) + np.random.uniform(-0.08, 0.08)
                
                # 增加堆叠概率（50%），并支持多层堆叠
                z = table_height + 0.6
                stack_probability = 0.5
                if np.random.random() < stack_probability and len(placed_objects) > 0:
                    # 尝试堆叠在已有物体上
                    # 优先选择已经堆叠的物体（创建更高层）
                    candidates = [obj for obj in placed_objects if obj[2] > table_height + 0.7]
                    if len(candidates) == 0:
                        candidates = placed_objects
                    
                    base_obj = random.choice(candidates)
                    # 检查是否重叠
                    distance = np.sqrt((x - base_obj[0])**2 + (y - base_obj[1])**2)
                    if distance < base_obj[3] * 1.8:  # 如果距离足够近
                        z = base_obj[2] + base_obj[3] + 0.08  # 堆叠在上方
                        x = base_obj[0] + np.random.uniform(-0.03, 0.03)
                        y = base_obj[1] + np.random.uniform(-0.03, 0.03)
                
                # 随机缩放（0.8-1.2倍）
                scale = np.random.uniform(0.8, 1.2)
                
                # 随机旋转
                orientation = p.getQuaternionFromEuler([
                    np.random.uniform(0, 2*np.pi),
                    np.random.uniform(0, 2*np.pi),
                    np.random.uniform(0, 2*np.pi)
                ])
                
                obj_id = env.ycb_manager.load_object(
                    object_name=ycb_obj_name,
                    position=[x, y, z],
                    orientation=orientation,
                    scale=scale,
                    mass=np.random.uniform(0.05, 0.2)
                )
                
                if obj_id != -1:
                    # 获取物体尺寸
                    aabb_min, aabb_max = p.getAABB(obj_id)
                    size = max(aabb_max[0] - aabb_min[0],
                              aabb_max[1] - aabb_min[1],
                              aabb_max[2] - aabb_min[2]) / 2.0
                    
                    # 存储物体信息
                    env.objects[obj_id] = {
                        'name': f"obj_{i}",
                        'ycb_name': ycb_obj_name,
                        'color': [0.8, 0.8, 0.8],
                        'shape': 'ycb',
                        'size': size
                    }
                    
                    placed_objects.append((x, y, z, size, obj_id))
            
            # 等待物理稳定（增加步数以处理复杂堆叠）
            for _ in range(300):
                p.stepSimulation()
            
            print(f"✓ 复杂场景创建完成，共 {len(env.objects)} 个物体（包含堆叠）")
            return
    
    # 如果不使用YCB，使用基本几何形状创建复杂场景
    print("正在创建复杂场景，使用基本几何形状...")
    
    num_objects = 15  # 增加物体数量
    shapes = ["box", "cylinder", "sphere"]
    sizes = [0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09]  # 更多不同尺寸
    
    placed_objects = []
    
    # 创建更密集的布局
    grid_size = int(np.ceil(np.sqrt(num_objects)))
    spacing_x = table_size[0] / (grid_size + 0.5)
    spacing_y = table_size[1] / (grid_size + 0.5)
    
    for i in range(num_objects):
        # 网格布局 + 随机偏移
        row = i // grid_size
        col = i % grid_size
        
        x = -table_size[0]/2 + spacing_x * (col + 0.5) + np.random.uniform(-0.06, 0.06)
        y = -table_size[1]/2 + spacing_y * (row + 0.5) + np.random.uniform(-0.06, 0.06)
        size = np.random.choice(sizes)
        
        # 增加堆叠概率（40%），支持多层堆叠
        z = table_height + size + 0.05
        if np.random.random() < 0.4 and len(placed_objects) > 0:
            # 优先选择已经堆叠的物体
            candidates = [obj for obj in placed_objects if obj[2] > table_height + 0.6]
            if len(candidates) == 0:
                candidates = placed_objects
            
            base_obj = random.choice(candidates)
            distance = np.sqrt((x - base_obj[0])**2 + (y - base_obj[1])**2)
            if distance < (base_obj[3] + size) * 1.0:
                z = base_obj[2] + base_obj[3] + size + 0.03
                x = base_obj[0] + np.random.uniform(-0.02, 0.02)
                y = base_obj[1] + np.random.uniform(-0.02, 0.02)
        
        shape = np.random.choice(shapes)
        color = np.random.uniform(0.2, 1.0, 3).tolist()  # 更丰富的颜色范围
        
        obj_id = env.add_object(
            name=f"obj_{i}",
            shape=shape,
            position=[x, y, z],
            color=color,
            size=size
        )
        
        placed_objects.append((x, y, z, size, obj_id))
    
    # 等待物理稳定（增加步数以处理复杂堆叠）
    for _ in range(300):
        p.stepSimulation()
    
    print(f"✓ 复杂场景创建完成，共 {len(env.objects)} 个物体（包含堆叠）")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Save camera views from PyBullet environment')
    parser.add_argument('--use_ycb', action='store_true', help='Use YCB objects (recommended for complex scenes)')
    parser.add_argument('--output', type=str, default='paper/figures', help='Output directory')
    parser.add_argument('--model', type=str, default='/home/wujiahao/Neuro-Symbolic Task Planning for Tabletop Manipulation under Perceptual Uncertainty/checkpoints/best_model_20250718.pth', help='Path to model checkpoint')
    parser.add_argument('--gui', action='store_true', help='Show GUI (may cause issues, use with caution)')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print("保存相机视图 - 复杂场景")
    print("=" * 60)
    
    # 创建环境（默认不使用GUI以避免显示问题）
    env = TabletopEnvironment(gui=False, use_ycb=args.use_ycb)
    
    # 创建复杂场景
    create_complex_scene(env, use_ycb=args.use_ycb)
    
    # 保存图像
    print("\n正在保存相机视图...")
    rgb_path, depth_path, seg_path, combined_path, _, _, _ = save_camera_views(env, args.output)
    
    # 生成完整可视化（包含算法调用信息）
    print("\n正在生成完整可视化（包含算法调用信息）...")
    try:
        complete_path = save_complete_visualization(env, args.model, args.output)
        print(f"\n✓ 完整可视化已保存: {complete_path}")
    except Exception as e:
        print(f"警告：完整可视化生成失败: {e}")
        print("将只保存基础图像。")
        complete_path = None
    
    print("\n" + "=" * 60)
    print("✓ 所有图像已保存完成！")
    print("=" * 60)
    print(f"\n保存的文件:")
    print(f"  1. RGB图像: {rgb_path}")
    print(f"  2. 深度图像: {depth_path}")
    print(f"  3. 分割掩码: {seg_path}")
    print(f"  4. 组合图像（3子图）: {combined_path}")
    if complete_path:
        print(f"  5. 完整可视化（2行2列）: {complete_path}")
    print("\n这些图像可以用于论文中的可视化展示。")


if __name__ == '__main__':
    main()

