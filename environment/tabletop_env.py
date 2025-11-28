"""
PyBullet桌面操作环境
提供物体摆放、相机渲染、状态查询等功能
"""

import pybullet as p
import pybullet_data
import numpy as np
import cv2
from typing import List, Tuple, Dict, Optional
import os
from .ycb_manager import YcbObjectManager


class TabletopEnvironment:
    """桌面操作环境类"""
    
    def __init__(self, gui=True, table_size=(1.0, 1.0), camera_height=1.5, use_ycb=False):
        """
        初始化环境
        
        Args:
            gui: 是否显示GUI
            table_size: 桌面尺寸 (width, length)
            camera_height: 相机高度
            use_ycb: 是否使用YCB对象
        """
        # 连接物理引擎
        if gui:
            self.physics_client = p.connect(p.GUI)
        else:
            self.physics_client = p.connect(p.DIRECT)
        
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        
        # 设置重力
        p.setGravity(0, 0, -10)
        
        # 环境参数
        self.table_size = table_size
        self.camera_height = camera_height
        self.camera_distance = 2.0
        self.use_ycb = use_ycb

        # YCB管理器
        self.ycb_manager = None
        if self.use_ycb:
            try:
                self.ycb_manager = YcbObjectManager()
            except FileNotFoundError as e:
                print(f"Warning: Could not initialize YcbObjectManager. {e}")
                self.use_ycb = False
        
        # 加载场景
        self.plane_id = None
        self.table_id = None
        self.objects = {}  # {object_id: {'name': str, 'color': tuple, 'shape': str}}
        
        # 初始化场景
        self._load_scene()
        
    def _load_scene(self):
        """加载基础场景（地面和桌面）"""
        # 加载地面
        self.plane_id = p.loadURDF("plane.urdf")
        
        # 创建桌面（使用简单的盒子）
        table_height = 0.5
        table_thickness = 0.05
        table_visual = p.createVisualShape(
            shapeType=p.GEOM_BOX,
            halfExtents=[self.table_size[0]/2, self.table_size[1]/2, table_thickness/2]
        )
        table_collision = p.createCollisionShape(
            shapeType=p.GEOM_BOX,
            halfExtents=[self.table_size[0]/2, self.table_size[1]/2, table_thickness/2]
        )
        self.table_id = p.createMultiBody(
            baseMass=0,
            baseVisualShapeIndex=table_visual,
            baseCollisionShapeIndex=table_collision,
            basePosition=[0, 0, table_height + table_thickness/2]
        )
        
    def add_object(self, name: str, shape: str = "box", 
                   position: Optional[Tuple[float, float, float]] = None,
                   color: Optional[Tuple[float, float, float]] = None,
                   size: float = 0.05) -> int:
        """
        添加物体到场景
        
        Args:
            name: 物体名称
            shape: 形状类型 ("box", "cylinder", "sphere")
            position: 初始位置 (x, y, z)，如果为None则随机生成
            color: RGB颜色 (0-1)，如果为None则随机生成
            size: 物体尺寸
            
        Returns:
            物体ID
        """
        # 随机生成位置（如果未指定）
        if position is None:
            x = np.random.uniform(-self.table_size[0]/2 + size, self.table_size[0]/2 - size)
            y = np.random.uniform(-self.table_size[1]/2 + size, self.table_size[1]/2 - size)
            z = 0.5 + size  # 桌面高度 + 物体半径
            position = [x, y, z]
        
        # 随机生成颜色（如果未指定）
        if color is None:
            color = np.random.uniform(0.3, 1.0, 3).tolist()
        
        # 创建形状
        if shape == "box":
            half_extents = [size, size, size]
            visual_shape = p.createVisualShape(
                shapeType=p.GEOM_BOX,
                halfExtents=half_extents,
                rgbaColor=color + [1.0]
            )
            collision_shape = p.createCollisionShape(
                shapeType=p.GEOM_BOX,
                halfExtents=half_extents
            )
        elif shape == "cylinder":
            visual_shape = p.createVisualShape(
                shapeType=p.GEOM_CYLINDER,
                radius=size,
                length=size*2,
                rgbaColor=color + [1.0]
            )
            collision_shape = p.createCollisionShape(
                shapeType=p.GEOM_CYLINDER,
                radius=size,
                height=size*2
            )
        elif shape == "sphere":
            visual_shape = p.createVisualShape(
                shapeType=p.GEOM_SPHERE,
                radius=size,
                rgbaColor=color + [1.0]
            )
            collision_shape = p.createCollisionShape(
                shapeType=p.GEOM_SPHERE,
                radius=size
            )
        else:
            raise ValueError(f"Unknown shape: {shape}")
        
        # 创建物体
        obj_id = p.createMultiBody(
            baseMass=0.1,
            baseVisualShapeIndex=visual_shape,
            baseCollisionShapeIndex=collision_shape,
            basePosition=position
        )
        
        # 存储物体信息
        self.objects[obj_id] = {
            'name': name,
            'color': color,
            'shape': shape,
            'size': size
        }
        
        return obj_id
    
    def add_ycb_object(self, object_name: str, 
                       position: Optional[Tuple[float, float, float]] = None,
                       scale: float = 1.0,
                       mass: float = 0.1) -> int:
        """
        添加YCB对象到场景
        
        Args:
            object_name: YCB对象名称（如 '002_master_chef_can'）
            position: 初始位置 (x, y, z)，如果为None则随机生成
            scale: 缩放比例
            mass: 质量
            
        Returns:
            物体ID，如果失败则返回-1
        """
        if not self.use_ycb or self.ycb_manager is None:
            print("Error: YCB objects are not enabled. Initialize environment with use_ycb=True")
            return -1
        
        # 随机生成位置（如果未指定）
        if position is None:
            x = np.random.uniform(-self.table_size[0]/2 + 0.1, self.table_size[0]/2 - 0.1)
            y = np.random.uniform(-self.table_size[1]/2 + 0.1, self.table_size[1]/2 - 0.1)
            z = 0.6  # 桌面上方
            position = [x, y, z]
        
        # 使用YCB管理器加载对象
        obj_id = self.ycb_manager.load_object(
            object_name=object_name,
            position=position,
            scale=scale,
            mass=mass
        )
        
        if obj_id == -1:
            return -1
        
        # 获取对象的AABB（轴对齐边界框）来计算尺寸
        aabb_min, aabb_max = p.getAABB(obj_id)
        size = max(aabb_max[0] - aabb_min[0], 
                   aabb_max[1] - aabb_min[1], 
                   aabb_max[2] - aabb_min[2]) / 2.0
        
        # 存储物体信息
        self.objects[obj_id] = {
            'name': object_name,
            'color': [0.8, 0.8, 0.8],  # YCB对象有自己的纹理
            'shape': 'ycb',
            'size': size
        }
        
        return obj_id
    
    def randomize_scene(self, num_objects: int = 5, 
                       object_names: Optional[List[str]] = None):
        """
        随机化场景，清除现有物体并添加新物体
        
        Args:
            num_objects: 物体数量
            object_names: 物体名称列表，如果为None则自动生成（对于YCB对象，这将被忽略）
        """
        # 清除现有物体
        for obj_id in list(self.objects.keys()):
            p.removeBody(obj_id)
        self.objects.clear()
        
        if self.use_ycb and self.ycb_manager is not None:
            # 使用YCB对象
            available_objects = self.ycb_manager.list_available_objects()
            if len(available_objects) == 0:
                print("Warning: No YCB objects available. Falling back to basic shapes.")
                self.use_ycb = False
            else:
                # 随机选择YCB对象
                selected_objects = np.random.choice(
                    available_objects, 
                    size=min(num_objects, len(available_objects)), 
                    replace=False
                )
                # 为每个YCB对象分配标准化的名称（obj_0, obj_1, ...）
                for i, ycb_obj_name in enumerate(selected_objects):
                    standardized_name = f"obj_{i}"
                    obj_id = self.add_ycb_object(ycb_obj_name)
                    if obj_id != -1:
                        # 更新对象名称为标准化的名称，但保留YCB对象名称
                        self.objects[obj_id]['name'] = standardized_name
                        self.objects[obj_id]['ycb_name'] = ycb_obj_name  # 保存原始YCB名称
                # YCB对象已加载，直接返回
                # 等待物理稳定
                for _ in range(100):
                    p.stepSimulation()
                return
        
        # 使用基本几何形状
        if not self.use_ycb:
        # 生成物体名称
            if object_names is None:
                object_names = [f"obj_{i}" for i in range(num_objects)]
        
        # 添加物体
        shapes = ["box", "cylinder", "sphere"]
        for i, name in enumerate(object_names[:num_objects]):
            shape = np.random.choice(shapes)
            self.add_object(name, shape=shape)
        
        # 等待物理稳定
        for _ in range(100):
            p.stepSimulation()
    
    def get_camera_image(self, width: int = 224, height: int = 224) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        获取相机图像（RGB、深度和分割掩码）
        
        Args:
            width: 图像宽度
            height: 图像高度
            
        Returns:
            (rgb_image, depth_image, segmentation_mask)
        """
        # 相机参数
        camera_pos = [0, -self.camera_distance, self.camera_height]
        target_pos = [0, 0, 0.5]
        up_vector = [0, 0, 1]
        
        # 计算视图矩阵
        view_matrix = p.computeViewMatrix(
            cameraEyePosition=camera_pos,
            cameraTargetPosition=target_pos,
            cameraUpVector=up_vector
        )
        
        # 投影矩阵
        aspect = width / height
        fov = 60
        near = 0.01
        far = 10.0
        projection_matrix = p.computeProjectionMatrixFOV(
            fov=fov,
            aspect=aspect,
            nearVal=near,
            farVal=far
        )
        
        # 渲染图像
        # getCameraImage返回: (width, height, rgbPixels, depthPixels, segmentationMaskBuffer)
        _, _, rgb_img, depth_img, seg_img = p.getCameraImage(
            width=width,
            height=height,
            viewMatrix=view_matrix,
            projectionMatrix=projection_matrix,
            renderer=p.ER_BULLET_HARDWARE_OPENGL
        )
        
        # 转换格式
        rgb_array = np.array(rgb_img)[:, :, :3]  # 移除alpha通道
        depth_array = np.array(depth_img)
        seg_array = np.array(seg_img)  # 分割掩码
        
        return rgb_array, depth_array, seg_array
    
    def get_object_positions(self) -> Dict[str, np.ndarray]:
        """获取所有物体的位置"""
        positions = {}
        for obj_id, info in self.objects.items():
            pos, _ = p.getBasePositionAndOrientation(obj_id)
            positions[info['name']] = np.array(pos)
        return positions
    
    def compute_true_symbols(self) -> Dict[str, float]:
        """
        从物理引擎计算真实的符号状态
        
        Returns:
            符号谓词及其真值 (0或1)
        """
        symbols = {}
        obj_ids = list(self.objects.keys())
        obj_names = [self.objects[oid]['name'] for oid in obj_ids]
        
        # 获取所有物体位置
        positions = {}
        for obj_id in obj_ids:
            pos, _ = p.getBasePositionAndOrientation(obj_id)
            positions[obj_id] = np.array(pos)
        
        # 检查On关系（堆叠）
        for i, obj_id1 in enumerate(obj_ids):
            for j, obj_id2 in enumerate(obj_ids):
                if i == j:
                    continue
                
                name1 = self.objects[obj_id1]['name']
                name2 = self.objects[obj_id2]['name']
                
                pos1 = positions[obj_id1]
                pos2 = positions[obj_id2]
                
                # 检查是否在正上方（考虑尺寸）
                size1 = self.objects[obj_id1]['size']
                size2 = self.objects[obj_id2]['size']
                
                # 简单的堆叠检测：x,y接近且z高度差合理
                xy_distance = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
                z_diff = pos1[2] - pos2[2]
                
                if xy_distance < (size1 + size2) * 0.8 and z_diff > size2 * 0.5:
                    symbols[f"On({name1},{name2})"] = 1.0
                else:
                    symbols[f"On({name1},{name2})"] = 0.0
                
                # 检查LeftOf关系
                if pos1[0] < pos2[0] - 0.05:  # 左边，有一定阈值
                    symbols[f"LeftOf({name1},{name2})"] = 1.0
                else:
                    symbols[f"LeftOf({name1},{name2})"] = 0.0
                
                # 检查CloseTo关系
                distance = np.linalg.norm(pos1[:2] - pos2[:2])
                if distance < 0.15:
                    symbols[f"CloseTo({name1},{name2})"] = 1.0
                else:
                    symbols[f"CloseTo({name1},{name2})"] = 0.0
        
        # 检查Clear关系（顶部是否空闲）
        for obj_id in obj_ids:
            name = self.objects[obj_id]['name']
            pos = positions[obj_id]
            top_z = pos[2] + self.objects[obj_id]['size']
            
            # 检查是否有其他物体在其上方
            is_clear = True
            for other_id in obj_ids:
                if other_id == obj_id:
                    continue
                other_pos = positions[other_id]
                other_bottom_z = other_pos[2] - self.objects[other_id]['size']
                
                xy_distance = np.sqrt((pos[0] - other_pos[0])**2 + (pos[1] - other_pos[1])**2)
                if xy_distance < 0.1 and other_bottom_z > top_z - 0.05:
                    is_clear = False
                    break
            
            symbols[f"Clear({name})"] = 1.0 if is_clear else 0.0
        
        return symbols
    
    def step(self):
        """执行一步物理模拟"""
        p.stepSimulation()
    
    def reset(self):
        """重置环境"""
        # 清除所有物体
        for obj_id in list(self.objects.keys()):
            p.removeBody(obj_id)
        self.objects.clear()
    
    def close(self):
        """关闭环境"""
        p.disconnect(self.physics_client)

