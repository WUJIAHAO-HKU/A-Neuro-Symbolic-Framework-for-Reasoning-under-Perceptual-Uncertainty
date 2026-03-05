# 训练指南

## 数据集状态

✅ **数据集已成功生成**
- 文件：`data/raw/dataset_10000.pkl`
- 大小：1.5 GB
- 样本数：10,000
- 图像尺寸：224×224×3
- 符号数量：65个/样本

## 开始训练

### 方式1：完整训练（推荐用于最终模型）

```bash
python3 scripts/train_translator.py --config configs/train_config.yaml
```

**预计时间**：2-4小时（取决于GPU性能）
- 100个epochs
- 批次大小：32
- 学习率：1e-4

### 方式2：快速测试训练流程（推荐先做）

如果你想先测试训练流程是否正常，可以：

1. **修改配置文件**，将epochs改为较小值：
   ```bash
   # 编辑 configs/train_config.yaml
   # 将 num_epochs: 100 改为 num_epochs: 5
   ```

2. **运行快速测试**：
   ```bash
   python3 scripts/train_translator.py --config configs/train_config.yaml
   ```

**预计时间**：5-10分钟

## 训练过程监控

### TensorBoard（如果启用）

训练过程中可以使用TensorBoard查看训练曲线：

```bash
# 在另一个终端运行
tensorboard --logdir logs/
```

然后在浏览器打开：http://localhost:6006

### 训练输出

训练脚本会显示：
- 每个epoch的训练损失
- 验证损失
- 最佳模型保存提示

## 训练输出

训练完成后会生成：

1. **最佳模型**：`checkpoints/best_model.pth`
2. **定期检查点**：`checkpoints/checkpoint_epoch_*.pth`
3. **训练日志**：`logs/run_YYYYMMDD_HHMMSS/`

## 训练参数说明

当前配置（`configs/train_config.yaml`）：

- **模型架构**：
  - 主干网络：ResNet-18
  - 物体数：5
  - 关系数：5
  - 隐藏层维度：256

- **训练参数**：
  - 批次大小：32
  - 学习率：1e-4
  - Epochs：100
  - 优化器：Adam
  - 学习率调度：Cosine

- **数据划分**：
  - 训练集：80%
  - 验证集：10%
  - 测试集：10%

## 常见问题

### 1. 内存不足（OOM）

如果遇到GPU内存不足：
- 减小 `batch_size`（如改为16或8）
- 减小 `hidden_dim`（如改为128）

### 2. 训练速度慢

- 确保使用GPU：检查输出中是否显示 "使用设备: cuda"
- 如果使用CPU，训练会非常慢（可能需要数天）

### 3. 损失不下降

- 检查学习率是否合适
- 检查数据是否正确加载
- 尝试调整学习率（如改为5e-5或2e-4）

## 下一步

训练完成后：

1. **验证模型**：
   ```bash
   python3 -c "import torch; model = torch.load('checkpoints/best_model.pth'); print('模型加载成功')"
   ```

2. **运行实验**：
   ```bash
   python3 experiments/run_experiments.py --scenario simple_stack
   ```

3. **分析结果**：
   - 查看 `experiments/results/` 目录下的结果文件
   - 使用TensorBoard查看训练曲线

---

**提示**：首次训练建议先用少量epochs（如5-10个）测试流程，确认无误后再进行完整训练。

