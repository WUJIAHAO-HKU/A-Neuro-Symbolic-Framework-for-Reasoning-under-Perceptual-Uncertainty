# 手动安装指南

如果自动安装脚本遇到网络问题，可以按照以下步骤手动安装：

## 方法1：使用国内镜像源（推荐，速度快）

```bash
# 使用清华镜像源
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple --timeout 300 \
    pybullet pybullet-data \
    numpy pillow tqdm pyyaml \
    pddlpy opencv-python scipy matplotlib seaborn tensorboard
```

## 方法2：分步安装（避免超时）

```bash
# 1. 先安装小包
pip install --timeout 300 numpy pillow tqdm pyyaml

# 2. 安装中等大小的包
pip install --timeout 300 opencv-python scipy matplotlib seaborn

# 3. 单独安装pybullet（可能需要较长时间）
pip install --timeout 600 pybullet
pip install --timeout 300 pybullet-data

# 4. 安装其他包
pip install --timeout 300 pddlpy tensorboard
```

## 方法3：使用conda（如果已安装conda）

```bash
conda install -c conda-forge pybullet
pip install pybullet-data
pip install pddlpy opencv-python scipy matplotlib seaborn tensorboard
```

## 方法4：离线安装

如果网络持续不稳定，可以：

1. 在有稳定网络的环境下载wheel文件：
```bash
pip download pybullet pybullet-data -d ./packages
```

2. 然后在目标机器上安装：
```bash
pip install ./packages/pybullet*.whl
```

## 验证安装

安装完成后，运行：

```bash
python3 -c "import pybullet as p; print('PyBullet版本:', p.__version__)"
python3 -c "import torch; print('PyTorch版本:', torch.__version__)"
python3 -c "import torch; print('CUDA可用:', torch.cuda.is_available())"
```

## 常见问题

### 问题1：超时错误
**解决方案**：增加超时时间
```bash
pip install --timeout 600 pybullet
```

### 问题2：网络连接重置
**解决方案**：使用镜像源或重试
```bash
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple pybullet
```

### 问题3：权限错误
**解决方案**：使用用户安装（已自动处理）或sudo
```bash
pip install --user pybullet
# 或
sudo pip install pybullet
```

