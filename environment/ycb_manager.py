#!/usr/bin/env python3
"""
YCB对象管理器

负责发现、加载和管理YCB数据集中的对象。
"""

import pybullet as p
import os
import random

class YcbObjectManager:
    """
    封装YCB对象的加载和管理逻辑
    """
    def __init__(self, ycb_dir: str = "ycb_objects"):
        """
        初始化对象管理器

        Args:
            ycb_dir (str): 存放YCB对象模型的根目录。
        """
        if not os.path.exists(ycb_dir):
            raise FileNotFoundError(f"YCB directory not found at: {ycb_dir}")
        
        self.ycb_dir = ycb_dir
        self.available_objects = self._discover_objects()
        self.loaded_objects = {}

        print(f"✓ YCB Manager initialized. Found {len(self.available_objects)} objects.")

    def _discover_objects(self) -> list:
        """
        扫描YCB目录，发现所有可用的对象。
        """
        discovered = []
        for obj_folder in os.listdir(self.ycb_dir):
            full_path = os.path.join(self.ycb_dir, obj_folder)
            if os.path.isdir(full_path):
                # 确认模型文件存在
                if os.path.exists(os.path.join(full_path, "tsdf", "textured.obj")):
                    discovered.append(obj_folder)
        return sorted(discovered)

    def list_available_objects(self) -> list:
        """
        返回所有可用的YCB对象名称列表。
        """
        return self.available_objects

    def get_object_path(self, object_name: str) -> str:
        """
        获取指定对象模型文件的绝对路径。

        Args:
            object_name (str): 对象的名称 (例如, '002_master_chef_can').

        Returns:
            str: 模型文件 'textured.obj' 的路径。
        """
        if object_name not in self.available_objects:
            raise ValueError(f"Object '{object_name}' not found in available objects.")
        
        # 优先使用tsdf目录，它通常更适合物理仿真
        model_path = os.path.join(self.ycb_dir, object_name, "tsdf", "textured.obj")
        if not os.path.exists(model_path):
            # 如果tsdf不存在，则使用poisson
            model_path = os.path.join(self.ycb_dir, object_name, "poisson", "textured.obj")

        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Could not find model file for '{object_name}' in tsdf or poisson dirs.")
        
        return model_path

    def load_object(
        self, 
        object_name: str, 
        position: list, 
        orientation: list = None, 
        scale: float = 1.0, 
        mass: float = 0.1
    ) -> int:
        """
        在PyBullet中加载一个YCB对象。

        Args:
            object_name (str): 要加载的对象名称。
            position (list): 对象在世界坐标系中的位置 [x, y, z]。
            orientation (list, optional): 对象的四元数方向 [x, y, z, w]。默认为 [0, 0, 0, 1]。
            scale (float, optional): 对象的缩放比例。默认为 1.0。
            mass (float, optional): 对象的质量。默认为 0.1 kg。

        Returns:
            int: PyBullet中创建的物体的唯一ID。
        """
        if orientation is None:
            orientation = [0, 0, 0, 1]

        model_path = self.get_object_path(object_name)
        
        try:
            visual_shape_id = p.createVisualShape(
                shapeType=p.GEOM_MESH,
                fileName=model_path,
                meshScale=[scale] * 3
            )
            
            collision_shape_id = p.createCollisionShape(
                shapeType=p.GEOM_MESH,
                fileName=model_path,
                meshScale=[scale] * 3
            )

            body_id = p.createMultiBody(
                baseMass=mass,
                baseCollisionShapeIndex=collision_shape_id,
                baseVisualShapeIndex=visual_shape_id,
                basePosition=position,
                baseOrientation=orientation
            )
            
            self.loaded_objects[body_id] = {
                "name": object_name,
                "path": model_path
            }
            print(f"  ✓ Successfully loaded '{object_name}' with ID: {body_id}")
            return body_id
        except Exception as e:
            print(f"  ✗ Error loading object '{object_name}': {e}")
            return -1

    def get_random_object(self) -> str:
        """
        从可用对象列表中随机选择一个对象。
        """
        return random.choice(self.available_objects)

