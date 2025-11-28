#!/usr/bin/env python3
"""
检查真实机器人实验环境是否就绪
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def check_ros():
    """检查ROS环境"""
    print("=" * 70)
    print("检查 ROS 环境...")
    print("=" * 70)
    
    ros_distro = os.environ.get('ROS_DISTRO', None)
    if ros_distro:
        print(f"✓ ROS_DISTRO: {ros_distro}")
    else:
        print("✗ ROS_DISTRO 未设置")
        print("  请运行: source /opt/ros/<distro>/setup.bash")
        return False
    
    ros_package_path = os.environ.get('ROS_PACKAGE_PATH', '')
    if 'moveit' in ros_package_path.lower():
        print("✓ MoveIt 在 ROS_PACKAGE_PATH 中")
    else:
        print("⚠ MoveIt 可能未安装或未在 ROS_PACKAGE_PATH 中")
    
    return True

def check_moveit():
    """检查MoveIt"""
    print("\n检查 MoveIt...")
    try:
        import moveit_commander
        print("✓ moveit_commander 已安装")
        return True
    except ImportError:
        print("✗ moveit_commander 未安装")
        print("  请运行: pip install moveit-commander")
        return False

def check_camera():
    """检查相机驱动"""
    print("\n检查相机驱动...")
    
    # 检查 RealSense
    try:
        import pyrealsense2 as rs
        print("✓ pyrealsense2 已安装")
        
        # 尝试检测设备
        ctx = rs.context()
        devices = ctx.query_devices()
        if len(devices) > 0:
            print(f"✓ 检测到 {len(devices)} 个 RealSense 设备:")
            for dev in devices:
                print(f"    - {dev.get_info(rs.camera_info.name)} (SN: {dev.get_info(rs.camera_info.serial_number)})")
        else:
            print("⚠ 未检测到 RealSense 设备（可能未连接）")
    except ImportError:
        print("✗ pyrealsense2 未安装")
        print("  请运行: pip install pyrealsense2")
        return False
    except Exception as e:
        print(f"⚠ RealSense 检测出错: {e}")
    
    # 检查 Azure Kinect (可选)
    try:
        import pyk4a
        print("✓ pyk4a (Azure Kinect) 已安装")
    except ImportError:
        print("⚠ pyk4a 未安装（如果使用 Azure Kinect，请安装）")
    
    return True

def check_model():
    """检查模型文件"""
    print("\n检查模型文件...")
    checkpoint_path = "checkpoints/best_model.pth"
    if os.path.exists(checkpoint_path):
        print(f"✓ 模型文件存在: {checkpoint_path}")
        file_size = os.path.getsize(checkpoint_path) / (1024 * 1024)
        print(f"  文件大小: {file_size:.2f} MB")
        return True
    else:
        print(f"✗ 模型文件不存在: {checkpoint_path}")
        print("  请先训练模型或指定正确的 checkpoint 路径")
        return False

def check_calibration():
    """检查标定文件"""
    print("\n检查相机标定文件...")
    calib_path = "calibrations/realsense_panda.json"
    if os.path.exists(calib_path):
        print(f"✓ 标定文件存在: {calib_path}")
        try:
            import json
            with open(calib_path, 'r') as f:
                calib = json.load(f)
            if 'intrinsics' in calib and 'extrinsics' in calib:
                print("  ✓ 标定文件格式正确")
                return True
            else:
                print("  ✗ 标定文件格式不正确（缺少 intrinsics 或 extrinsics）")
                return False
        except Exception as e:
            print(f"  ✗ 无法读取标定文件: {e}")
            return False
    else:
        print(f"⚠ 标定文件不存在: {calib_path}")
        print("  如果使用默认标定，实验可能失败")
        print("  请先运行相机标定程序生成标定文件")
        return False

def check_config():
    """检查配置文件"""
    print("\n检查配置文件...")
    config_path = "configs/real_world_eval.yaml"
    if os.path.exists(config_path):
        print(f"✓ 配置文件存在: {config_path}")
        try:
            import yaml
            with open(config_path, 'r') as f:
                cfg = yaml.safe_load(f)
            
            # 检查关键配置
            if 'model' in cfg and 'checkpoint' in cfg['model']:
                print(f"  模型路径: {cfg['model']['checkpoint']}")
            if 'robot' in cfg:
                print(f"  机器人类型: {cfg['robot'].get('type', 'unknown')}")
            if 'camera' in cfg:
                print(f"  相机类型: {cfg['camera'].get('camera_type', 'unknown')}")
            if 'tasks' in cfg:
                print(f"  任务数量: {len(cfg['tasks'])}")
                for task in cfg['tasks']:
                    print(f"    - {task.get('name', 'unknown')}: {task.get('trials', 0)} trials")
            
            return True
        except Exception as e:
            print(f"  ✗ 配置文件格式错误: {e}")
            return False
    else:
        print(f"✗ 配置文件不存在: {config_path}")
        return False

def main():
    print("\n" + "=" * 70)
    print("真实机器人实验环境检查")
    print("=" * 70 + "\n")
    
    checks = [
        ("ROS环境", check_ros),
        ("MoveIt", check_moveit),
        ("相机驱动", check_camera),
        ("模型文件", check_model),
        ("标定文件", check_calibration),
        ("配置文件", check_config),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"  ✗ 检查 {name} 时出错: {e}")
            results.append((name, False))
    
    print("\n" + "=" * 70)
    print("检查总结")
    print("=" * 70)
    
    all_passed = True
    for name, result in results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{name}: {status}")
        if not result:
            all_passed = False
    
    print("\n" + "=" * 70)
    if all_passed:
        print("✓ 所有检查通过！可以运行真实实验。")
        print("\n运行命令:")
        print("  python3 scripts/run_real_world_eval.py --config configs/real_world_eval.yaml")
    else:
        print("✗ 部分检查未通过，请先解决上述问题。")
        print("\n常见问题解决:")
        print("  1. ROS环境: source /opt/ros/<distro>/setup.bash")
        print("  2. MoveIt: pip install moveit-commander")
        print("  3. RealSense: pip install pyrealsense2")
        print("  4. 模型训练: python3 scripts/train_translator.py")
        print("  5. 相机标定: 使用 RealSense SDK 或 OpenCV 进行手眼标定")
    print("=" * 70 + "\n")
    
    return 0 if all_passed else 1

if __name__ == "__main__":
    sys.exit(main())

