#!/usr/bin/env python3
"""
YCB对象下载脚本

从YCB官方网站下载对象模型
官方网站: http://ycbbenchmarks.org/
"""

import os
import sys
import argparse
import urllib.request
import tarfile
from typing import List
from tqdm import tqdm

# YCB对象列表（推荐用于桌面操作的对象）
RECOMMENDED_OBJECTS = {
    # 食品罐头类（适合堆叠）
    "002_master_chef_can": "厨师罐头",
    "003_cracker_box": "饼干盒",
    "004_sugar_box": "糖盒",
    "005_tomato_soup_can": "番茄汤罐",
    "006_mustard_bottle": "芥末瓶",
    "007_tuna_fish_can": "金枪鱼罐",
    "008_pudding_box": "布丁盒",
    "009_gelatin_box": "果冻盒",
    "010_potted_meat_can": "肉罐头",
    
    # 水果类（不规则形状）
    "011_banana": "香蕉",
    "012_strawberry": "草莓",
    "013_apple": "苹果",
    "014_lemon": "柠檬",
    
    # 厨房用品类
    "021_bleach_cleanser": "漂白清洁剂",
    "024_bowl": "碗",
    "025_mug": "杯子",
    "026_sponge": "海绵",
    "029_plate": "盘子",
    "030_fork": "叉子",
    "031_spoon": "勺子",
    "032_knife": "刀",
    
    # 工具类
    "035_power_drill": "电钻",
    "036_wood_block": "木块",
    "037_scissors": "剪刀",
}

# YCB下载基础URL
YCB_BASE_URL = "http://ycb-benchmarks.s3-website-us-east-1.amazonaws.com/data"

# 备用URL（Google Drive镜像）
YCB_GOOGLE_DRIVE_BASE = "https://drive.google.com/uc?export=download&id="

# Google Drive文件ID映射（部分对象）
GOOGLE_DRIVE_IDS = {
    "002_master_chef_can": "1gWR1663pl9vB0wGzOWnT04emnH6VKwjN",
    "003_cracker_box": "1W1x0k9RY1-yRb6jmjRf9FhvM0FyBCdvl",
    "004_sugar_box": "1__C6h7kqWKx2xB_qjSj_WP1_RwBhAo9Y",
    "005_tomato_soup_can": "1gmSH_0lsqBf-Vq8-1Uy5Hs5LfqCCf_Ks",
    "006_mustard_bottle": "1JkwJNn-jKhL0KqBpKKGgLJMRJQJOE1Ks",
    "009_gelatin_box": "1gKqZOTzqVVBUjEqCfKHwLfnCqrLqGqXX",
    "024_bowl": "1gKqZOTzqVVBUjEqCfKHwLfnCqrLqGqXX",
    "025_mug": "1gKqZOTzqVVBUjEqCfKHwLfnCqrLqGqXX",
}


class DownloadProgressBar(tqdm):
    """下载进度条"""
    def update_to(self, b=1, bsize=1, tsize=None):
        if tsize is not None:
            self.total = tsize
        self.update(b * bsize - self.n)


def download_file(url: str, output_path: str) -> bool:
    """
    下载文件并显示进度
    
    Args:
        url: 下载URL
        output_path: 输出路径
    
    Returns:
        是否成功
    """
    try:
        with DownloadProgressBar(unit='B', unit_scale=True, miniters=1, desc=os.path.basename(output_path)) as t:
            urllib.request.urlretrieve(url, filename=output_path, reporthook=t.update_to)
        return True
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return False


def extract_tar_gz(tar_path: str, output_dir: str) -> bool:
    """
    解压.tar.gz文件
    
    Args:
        tar_path: tar.gz文件路径
        output_dir: 输出目录
    
    Returns:
        是否成功
    """
    try:
        print(f"Extracting {os.path.basename(tar_path)}...")
        with tarfile.open(tar_path, 'r:gz') as tar:
            tar.extractall(path=output_dir)
        return True
    except Exception as e:
        print(f"Error extracting {tar_path}: {e}")
        return False


def download_ycb_object(object_name: str, output_dir: str, data_type: str = "processed") -> bool:
    """
    下载单个YCB对象
    
    Args:
        object_name: 对象名称（如 "002_master_chef_can"）
        output_dir: 输出目录
        data_type: 数据类型 ("processed", "raw_rgb", "raw_rgbd")
    
    Returns:
        是否成功
    """
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 构建下载URL
    if data_type == "processed":
        filename = f"{object_name}_google_16k.tgz"
    elif data_type == "raw_rgb":
        filename = f"{object_name}_rgb.tgz"
    elif data_type == "raw_rgbd":
        filename = f"{object_name}_rgbd.tgz"
    else:
        print(f"Unknown data type: {data_type}")
        return False
    
    url = f"{YCB_BASE_URL}/{data_type}/{filename}"
    tar_path = os.path.join(output_dir, filename)
    
    # 检查是否已下载
    object_dir = os.path.join(output_dir, object_name)
    if os.path.exists(object_dir):
        print(f"✓ {object_name} already exists, skipping...")
        return True
    
    print(f"\nDownloading {object_name} ({data_type})...")
    print(f"URL: {url}")
    
    # 下载文件
    if not download_file(url, tar_path):
        print(f"✗ Failed to download {object_name}")
        return False
    
    # 解压文件
    if not extract_tar_gz(tar_path, output_dir):
        print(f"✗ Failed to extract {object_name}")
        return False
    
    # 删除tar文件以节省空间
    try:
        os.remove(tar_path)
        print(f"✓ Cleaned up {filename}")
    except:
        pass
    
    print(f"✓ Successfully downloaded and extracted {object_name}")
    return True


def download_ycb_objects(object_names: List[str], output_dir: str, data_type: str = "processed"):
    """
    批量下载YCB对象
    
    Args:
        object_names: 对象名称列表
        output_dir: 输出目录
        data_type: 数据类型
    """
    print(f"\n{'='*60}")
    print(f"YCB Objects Download")
    print(f"{'='*60}")
    print(f"Objects to download: {len(object_names)}")
    print(f"Output directory: {output_dir}")
    print(f"Data type: {data_type}")
    print(f"{'='*60}\n")
    
    success_count = 0
    fail_count = 0
    
    for i, object_name in enumerate(object_names, 1):
        print(f"\n[{i}/{len(object_names)}] Processing {object_name}...")
        
        if download_ycb_object(object_name, output_dir, data_type):
            success_count += 1
        else:
            fail_count += 1
    
    print(f"\n{'='*60}")
    print(f"Download Summary")
    print(f"{'='*60}")
    print(f"✓ Successful: {success_count}")
    print(f"✗ Failed: {fail_count}")
    print(f"Total: {len(object_names)}")
    print(f"{'='*60}\n")


def list_recommended_objects():
    """列出推荐的YCB对象"""
    print("\n推荐的YCB对象（适合桌面操作）:\n")
    print(f"{'对象名称':<30} {'中文名称':<15}")
    print("-" * 50)
    for obj_name, cn_name in RECOMMENDED_OBJECTS.items():
        print(f"{obj_name:<30} {cn_name:<15}")
    print(f"\n总计: {len(RECOMMENDED_OBJECTS)} 个对象\n")


def get_preset_object_set(preset: str) -> List[str]:
    """
    获取预设的对象集合
    
    Args:
        preset: 预设名称
    
    Returns:
        对象名称列表
    """
    presets = {
        'basic_stack': [
            "002_master_chef_can",
            "003_cracker_box",
            "004_sugar_box",
            "005_tomato_soup_can",
            "009_gelatin_box",
            "024_bowl"
        ],
        'complex_manipulation': [
            "002_master_chef_can",
            "003_cracker_box",
            "006_mustard_bottle",
            "009_gelatin_box",
            "011_banana",
            "024_bowl",
            "025_mug",
            "037_scissors"
        ],
        'diversity_test': [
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
        ],
        'all_recommended': list(RECOMMENDED_OBJECTS.keys())
    }
    
    return presets.get(preset, [])


def main():
    parser = argparse.ArgumentParser(
        description='下载YCB对象模型',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 下载基础堆叠对象集
  python3 download_ycb_objects.py --preset basic_stack
  
  # 下载指定对象
  python3 download_ycb_objects.py --objects 002_master_chef_can 003_cracker_box
  
  # 列出推荐对象
  python3 download_ycb_objects.py --list
  
  # 下载所有推荐对象
  python3 download_ycb_objects.py --preset all_recommended
        """
    )
    
    parser.add_argument('--objects', nargs='+', help='要下载的对象名称列表')
    parser.add_argument('--preset', type=str, 
                       choices=['basic_stack', 'complex_manipulation', 'diversity_test', 'all_recommended'],
                       help='使用预设的对象集合')
    parser.add_argument('--output_dir', type=str, default='ycb_objects',
                       help='输出目录 (默认: ycb_objects)')
    parser.add_argument('--data_type', type=str, default='processed',
                       choices=['processed', 'raw_rgb', 'raw_rgbd'],
                       help='数据类型 (默认: processed)')
    parser.add_argument('--list', action='store_true',
                       help='列出推荐的YCB对象')
    
    args = parser.parse_args()
    
    # 列出推荐对象
    if args.list:
        list_recommended_objects()
        return
    
    # 确定要下载的对象
    if args.preset:
        object_names = get_preset_object_set(args.preset)
        if not object_names:
            print(f"错误: 未知的预设 '{args.preset}'")
            return
    elif args.objects:
        object_names = args.objects
    else:
        print("错误: 请指定 --objects 或 --preset")
        print("使用 --help 查看帮助信息")
        return
    
    # 验证对象名称
    invalid_objects = [obj for obj in object_names if obj not in RECOMMENDED_OBJECTS]
    if invalid_objects:
        print(f"警告: 以下对象不在推荐列表中: {invalid_objects}")
        print("使用 --list 查看推荐对象列表")
        response = input("是否继续? (y/n): ")
        if response.lower() != 'y':
            return
    
    # 下载对象
    download_ycb_objects(object_names, args.output_dir, args.data_type)


if __name__ == "__main__":
    main()

