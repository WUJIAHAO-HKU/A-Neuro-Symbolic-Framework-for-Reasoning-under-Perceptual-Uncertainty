#!/usr/bin/env python3
"""
生成桌面操作仿真截图：
支持 Panda 或 UR5 机器人，展示机器人在桌面前与堆叠的物体
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pybullet as p
import pybullet_data
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from environment.tabletop_env import TabletopEnvironment
from environment.ycb_manager import YcbObjectManager


def load_panda_robot():
    """加载并设置Franka Panda机器人的姿态"""
    # 设置PyBullet数据路径
    p.setAdditionalSearchPath(pybullet_data.getDataPath())
    
    # 尝试加载Panda机器人URDF
    # 注意：需要确保panda.urdf文件在pybullet_data路径中
    # 如果没有，可以使用pybullet提供的其他机器人或创建简化版本
    
    try:
        # 尝试加载Panda机器人（如果pybullet_data中有）
        panda_path = os.path.join(pybullet_data.getDataPath(), "franka_panda", "panda.urdf")
        if os.path.exists(panda_path):
            robot_id = p.loadURDF(
                panda_path,
                basePosition=[0, -0.5, 0.5],
                baseOrientation=p.getQuaternionFromEuler([0, 0, 0]),
                useFixedBase=True,
            )
            # 设置一个更自然的弯曲姿态
            panda_arm_joints = [0, 1, 2, 3, 4, 5, 6]  # Panda的前7个关节是手臂
            joint_pose = [0, -0.6, 1.0, -2.5, 0, 1.9, 0.8]  # 一个典型的“准备”姿势
            for i, joint_index in enumerate(panda_arm_joints):
                p.resetJointState(robot_id, joint_index, joint_pose[i])
        else:
            # 如果没有Panda，创建一个简化的机器人表示
            print("警告：未找到Panda机器人URDF，使用简化表示")
            robot_id = create_simplified_robot()
    except Exception as e:
        print(f"警告：加载Panda机器人失败: {e}，使用简化表示")
        robot_id = create_simplified_robot()
    
    return robot_id


def load_ur5_robot():
    """加载UR5机器人"""
    p.setAdditionalSearchPath(pybullet_data.getDataPath())
    
    try:
        ur5_path = "/home/wujiahao/Neuro-Symbolic Task Planning for Tabletop Manipulation under Perceptual Uncertainty/robotics/ur5-bullet/UR5/ur_e_description/urdf/ur5e.urdf"  # 使用您提供的模型文件
        if os.path.exists(ur5_path):
            robot_id = p.loadURDF(
                ur5_path,
                basePosition=[0, -0.6, 0.4],
                baseOrientation=p.getQuaternionFromEuler([0, 0, 0]),
                useFixedBase=True,
            )
            # 设置一个自然的弯曲姿态
            # ur5_arm_joints = [0, 1, 2, 3, 4, 5]  # UR5有6个关节
            # 一个常见的“准备”姿势
            # joint_pose = [0, -np.pi/2, np.pi/2, -np.pi/2, -np.pi/2, 0]
            # for i, joint_index in enumerate(ur5_arm_joints):
                # p.resetJointState(robot_id, joint_index, joint_pose[i])
        else:
            print("警告：未找到UR5机器人URDF，使用简化表示")
            robot_id = create_simplified_robot()
    except Exception as e:
        print(f"警告：加载UR5机器人失败: {e}，使用简化表示")
        robot_id = create_simplified_robot()
    
    return robot_id


def create_simplified_robot():
    """创建简化的Panda机器人表示（用于可视化）"""
    robot_parts = []
    
    # 创建机器人基座（固定在桌面边缘）
    base_visual = p.createVisualShape(
        shapeType=p.GEOM_BOX,
        halfExtents=[0.12, 0.12, 0.15],
        rgbaColor=[0.25, 0.25, 0.25, 1.0]  # 深灰色
    )
    base_collision = p.createCollisionShape(
        shapeType=p.GEOM_BOX,
        halfExtents=[0.12, 0.12, 0.15]
    )
    base_id = p.createMultiBody(
        baseMass=0,  # 固定基座
        baseVisualShapeIndex=base_visual,
        baseCollisionShapeIndex=base_collision,
        basePosition=[0, -0.6, 0.15]
    )
    robot_parts.append(base_id)
    
    # 肩部关节（圆柱形）
    shoulder_visual = p.createVisualShape(
        shapeType=p.GEOM_CYLINDER,
        radius=0.10,
        length=0.25,
        rgbaColor=[0.4, 0.4, 0.4, 1.0]  # 灰色
    )
    shoulder_id = p.createMultiBody(
        baseMass=0,  # 固定
        baseVisualShapeIndex=shoulder_visual,
        basePosition=[0, -0.6, 0.45],
        baseOrientation=p.getQuaternionFromEuler([np.pi/2, 0, 0])
    )
    robot_parts.append(shoulder_id)
    
    # 上臂（向前延伸）
    upper_arm_visual = p.createVisualShape(
        shapeType=p.GEOM_BOX,
        halfExtents=[0.05, 0.20, 0.05],
        rgbaColor=[0.6, 0.6, 0.6, 1.0]  # 浅灰色
    )
    upper_arm_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=upper_arm_visual,
        basePosition=[0, -0.35, 0.55],
        baseOrientation=p.getQuaternionFromEuler([0, np.pi/6, 0])
    )
    robot_parts.append(upper_arm_id)
    
    # 肘部关节
    elbow_visual = p.createVisualShape(
        shapeType=p.GEOM_SPHERE,
        radius=0.06,
        rgbaColor=[0.5, 0.5, 0.5, 1.0]
    )
    elbow_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=elbow_visual,
        basePosition=[0.1, -0.25, 0.65]
    )
    robot_parts.append(elbow_id)
    
    # 前臂（延伸到桌面）
    forearm_visual = p.createVisualShape(
        shapeType=p.GEOM_BOX,
        halfExtents=[0.04, 0.18, 0.04],
        rgbaColor=[0.55, 0.55, 0.55, 1.0]
    )
    forearm_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=forearm_visual,
        basePosition=[0.2, -0.05, 0.70],
        baseOrientation=p.getQuaternionFromEuler([0, np.pi/4, 0])
    )
    robot_parts.append(forearm_id)
    
    # 腕部关节
    wrist_visual = p.createVisualShape(
        shapeType=p.GEOM_SPHERE,
        radius=0.05,
        rgbaColor=[0.45, 0.45, 0.45, 1.0]
    )
    wrist_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=wrist_visual,
        basePosition=[0.3, 0.05, 0.75]
    )
    robot_parts.append(wrist_id)
    
    # 末端执行器（夹爪，指向桌面）
    gripper_base_visual = p.createVisualShape(
        shapeType=p.GEOM_BOX,
        halfExtents=[0.03, 0.08, 0.03],
        rgbaColor=[0.2, 0.2, 0.7, 1.0]  # 蓝色
    )
    gripper_base_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=gripper_base_visual,
        basePosition=[0.35, 0.12, 0.78]
    )
    robot_parts.append(gripper_base_id)
    
    # 夹爪手指（两个）
    finger1_visual = p.createVisualShape(
        shapeType=p.GEOM_BOX,
        halfExtents=[0.015, 0.04, 0.02],
        rgbaColor=[0.15, 0.15, 0.6, 1.0]
    )
    finger1_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=finger1_visual,
        basePosition=[0.35, 0.18, 0.78]
    )
    robot_parts.append(finger1_id)
    
    finger2_visual = p.createVisualShape(
        shapeType=p.GEOM_BOX,
        halfExtents=[0.015, 0.04, 0.02],
        rgbaColor=[0.15, 0.15, 0.6, 1.0]
    )
    finger2_id = p.createMultiBody(
        baseMass=0,
        baseVisualShapeIndex=finger2_visual,
        basePosition=[0.35, 0.06, 0.78]
    )
    robot_parts.append(finger2_id)
    
    # 返回基座ID作为主要标识
    return base_id


def create_stacked_objects(env, num_objects=5):
    """在桌面上创建堆叠的物体"""
    table_height = 0.5
    objects_placed = []
    
    # 使用YCB对象或基本形状
    if env.use_ycb and env.ycb_manager is not None:
        available_objects = env.ycb_manager.list_available_objects()
        if len(available_objects) > 0:
            selected_objects = np.random.choice(
                available_objects,
                size=min(num_objects, len(available_objects)),
                replace=False
            )
            
            # 创建堆叠配置（在桌面中心偏前，靠近机器人工作区域）
            base_x, base_y = 0.15, 0.0  # 稍微靠前，在机器人可达范围内
            for i, ycb_name in enumerate(selected_objects):
                if i == 0:
                    # 第一个物体放在桌面上
                    z = table_height + 0.6
                    x, y = base_x, base_y
                else:
                    # 后续物体堆叠在前一个上
                    prev_obj = objects_placed[-1]
                    pos, _ = p.getBasePositionAndOrientation(prev_obj['id'])
                    # 获取前一个物体的高度
                    aabb_min, aabb_max = p.getAABB(prev_obj['id'])
                    prev_height = aabb_max[2] - aabb_min[2]
                    z = pos[2] + prev_height/2 + 0.05  # 堆叠高度
                    x = pos[0] + np.random.uniform(-0.015, 0.015)
                    y = pos[1] + np.random.uniform(-0.015, 0.015)
                
                scale = np.random.uniform(0.8, 1.0)
                orientation = p.getQuaternionFromEuler([
                    np.random.uniform(0, 2*np.pi),
                    np.random.uniform(0, 2*np.pi),
                    np.random.uniform(0, 2*np.pi)
                ])
                
                obj_id = env.ycb_manager.load_object(
                    object_name=ycb_name,
                    position=[x, y, z],
                    orientation=orientation,
                    scale=scale,
                    mass=np.random.uniform(0.05, 0.2)
                )
                
                if obj_id != -1:
                    # 为物体赋予随机颜色，覆盖纹理
                    color = np.random.uniform(0.2, 0.8, 3).tolist() + [1.0]  # RGBA
                    p.changeVisualShape(obj_id, -1, rgbaColor=color)
                    aabb_min, aabb_max = p.getAABB(obj_id)
                    size = max(aabb_max[0] - aabb_min[0],
                              aabb_max[1] - aabb_min[1],
                              aabb_max[2] - aabb_min[2]) / 2.0
                    
                    env.objects[obj_id] = {
                        'name': f"obj_{i}",
                        'ycb_name': ycb_name,
                        'color': [0.8, 0.8, 0.8],
                        'shape': 'ycb',
                        'size': size
                    }
                    
                    objects_placed.append({
                        'id': obj_id,
                        'name': f"obj_{i}",
                        'position': [x, y, z]
                    })
            
            # 等待物理稳定
            for _ in range(200):
                p.stepSimulation()
            
            return objects_placed
    
    # 如果不使用YCB，使用基本形状创建堆叠
    shapes = ["box", "cylinder", "sphere"]
    sizes = [0.04, 0.05, 0.06]
    
    base_x, base_y = 0.15, 0.0  # 稍微靠前，在机器人可达范围内
    for i in range(num_objects):
        if i == 0:
            z = table_height + sizes[0] + 0.05
            x, y = base_x, base_y
        else:
            prev_obj = objects_placed[-1]
            pos, _ = p.getBasePositionAndOrientation(prev_obj['id'])
            current_size = sizes[i % len(sizes)]
            z = pos[2] + current_size + 0.03
            x = pos[0] + np.random.uniform(-0.01, 0.01)
            y = pos[1] + np.random.uniform(-0.01, 0.01)
        
        shape = np.random.choice(shapes)
        size = sizes[i % len(sizes)]
        color = np.random.uniform(0.3, 1.0, 3).tolist()
        
        obj_id = env.add_object(
            name=f"obj_{i}",
            shape=shape,
            position=[x, y, z],
            color=color,
            size=size
        )
        
        objects_placed.append({
            'id': obj_id,
            'name': f"obj_{i}",
            'position': [x, y, z]
        })
    
    # 等待物理稳定
    for _ in range(200):
        p.stepSimulation()
    
    return objects_placed


def capture_screenshot(env, robot_id, output_path, width=1920, height=1080):
    """从合适的角度捕获截图"""
    # 相机参数：从侧面和上方观察，展示机器人和桌面
    camera_pos = [0.8, -0.8, 1.5]  # 相机位置：右侧前方，稍高
    target_pos = [0, 0, 0.6]  # 看向桌面中心
    up_vector = [0, 0, 1]
    
    # 计算视图矩阵
    view_matrix = p.computeViewMatrix(
        cameraEyePosition=camera_pos,
        cameraTargetPosition=target_pos,
        cameraUpVector=up_vector
    )
    
    # 投影矩阵
    projection_matrix = p.computeProjectionMatrixFOV(
        fov=60,
        aspect=width/height,
        nearVal=0.01,
        farVal=10.0
    )
    
    # 获取图像
    _, _, rgb_img, depth_img, seg_img = p.getCameraImage(
        width=width,
        height=height,
        viewMatrix=view_matrix,
        projectionMatrix=projection_matrix,
        renderer=p.ER_BULLET_HARDWARE_OPENGL
    )
    
    # 转换RGB图像
    rgb_array = np.array(rgb_img)[:, :, :3].astype(np.uint8)
    
    # 保存图像（不添加标题，保持原始视角）
    plt.figure(figsize=(16, 9))
    plt.imshow(rgb_array)
    plt.axis('off')
    plt.tight_layout(pad=0)
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white', pad_inches=0)
    print(f"✓ 截图已保存: {output_path}")
    plt.close()
    
    return rgb_array


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='生成机器人仿真截图')
    parser.add_argument('--use_ycb', action='store_true', help='使用YCB对象')
    parser.add_argument('--num_objects', type=int, default=10, help='物体数量')
    parser.add_argument('--robot', type=str, default='panda', choices=['panda', 'ur5'], help='机器人类型')
    parser.add_argument('--output', type=str, default='paper/figures/robot_simulation.png', help='输出路径')
    parser.add_argument('--gui', action='store_true', help='显示GUI（可选）')
    
    args = parser.parse_args()
    
    print("=" * 60)
    print(f"生成{args.robot.upper()}机器人仿真截图")
    print("=" * 60)
    
    # 创建环境（不使用GUI以避免显示问题，除非用户指定）
    env = TabletopEnvironment(gui=args.gui, use_ycb=args.use_ycb)
    
    # 加载机器人
    print(f"\n正在加载{args.robot.upper()}机器人...")
    if args.robot == 'panda':
        robot_id = load_panda_robot()
    else:
        robot_id = load_ur5_robot()
    print(f"✓ 机器人已加载 (ID: {robot_id})")
    
    # 创建堆叠物体
    print(f"\n正在创建 {args.num_objects} 个堆叠物体...")
    objects_placed = create_stacked_objects(env, num_objects=args.num_objects)
    print(f"✓ 已放置 {len(objects_placed)} 个物体")
    
    # 捕获截图
    print("\n正在捕获截图...")
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    rgb_array = capture_screenshot(env, robot_id, args.output)
    
    print("\n" + "=" * 60)
    print("✓ 截图生成完成！")
    print("=" * 60)
    print(f"\n输出文件: {args.output}")
    print(f"图像尺寸: {rgb_array.shape[1]}x{rgb_array.shape[0]}")
    
    # 如果使用GUI，保持窗口打开
    if args.gui:
        print("\nGUI窗口已打开，按任意键关闭...")
        input()
    
    # 断开连接
    p.disconnect()


if __name__ == '__main__':
    main()

