#!/usr/bin/env python3
"""
不确定性校准验证
验证预测的置信度是否与实际准确率一致
"""

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple
import sys
import os
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, log_loss

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class UncertaintyCalibration:
    """不确定性校准分析器"""
    
    def __init__(self):
        self.predictions = []
        self.ground_truths = []
        self.predicates = []
    
    def add_prediction(self, predicate: str, predicted_prob: float, ground_truth: bool):
        """
        添加一个预测结果
        
        Args:
            predicate: 谓词名称
            predicted_prob: 预测的概率 [0, 1]
            ground_truth: 真实标签 (True/False)
        """
        self.predictions.append(predicted_prob)
        self.ground_truths.append(1.0 if ground_truth else 0.0)
        self.predicates.append(predicate)
    
    def compute_calibration_curve(self, n_bins: int = 10) -> Tuple[np.ndarray, np.ndarray]:
        """
        计算可靠性曲线 (Reliability Diagram)
        
        Args:
            n_bins: 分箱数量
            
        Returns:
            (bin_accuracies, bin_confidences): 每个bin的实际准确率和平均置信度
        """
        if len(self.predictions) == 0:
            return np.array([]), np.array([])
        
        predictions = np.array(self.predictions)
        ground_truths = np.array(self.ground_truths)
        
        # 使用sklearn的calibration_curve
        fraction_of_positives, mean_predicted_value = calibration_curve(
            ground_truths, predictions, n_bins=n_bins, strategy='uniform'
        )
        
        return fraction_of_positives, mean_predicted_value
    
    def compute_ece(self, n_bins: int = 10) -> float:
        """
        计算期望校准误差 (Expected Calibration Error)
        ECE = Σ_m (|B_m|/n) * |acc(B_m) - conf(B_m)|
        
        Args:
            n_bins: 分箱数量
            
        Returns:
            ECE值
        """
        if len(self.predictions) == 0:
            return 0.0
        
        predictions = np.array(self.predictions)
        ground_truths = np.array(self.ground_truths)
        
        # 分箱
        bin_boundaries = np.linspace(0, 1, n_bins + 1)
        bin_lowers = bin_boundaries[:-1]
        bin_uppers = bin_boundaries[1:]
        
        ece = 0.0
        for bin_lower, bin_upper in zip(bin_lowers, bin_uppers):
            # 找到在当前bin中的样本
            in_bin = (predictions > bin_lower) & (predictions <= bin_upper)
            prop_in_bin = np.mean(in_bin)
            
            if prop_in_bin > 0:
                accuracy_in_bin = np.mean(ground_truths[in_bin])
                avg_confidence_in_bin = np.mean(predictions[in_bin])
                ece += np.abs(avg_confidence_in_bin - accuracy_in_bin) * prop_in_bin
        
        return ece
    
    def compute_mce(self, n_bins: int = 10) -> float:
        """
        计算最大校准误差 (Maximum Calibration Error)
        MCE = max_m |acc(B_m) - conf(B_m)|
        
        Args:
            n_bins: 分箱数量
            
        Returns:
            MCE值
        """
        if len(self.predictions) == 0:
            return 0.0
        
        predictions = np.array(self.predictions)
        ground_truths = np.array(self.ground_truths)
        
        bin_boundaries = np.linspace(0, 1, n_bins + 1)
        bin_lowers = bin_boundaries[:-1]
        bin_uppers = bin_boundaries[1:]
        
        mce = 0.0
        for bin_lower, bin_upper in zip(bin_lowers, bin_uppers):
            in_bin = (predictions > bin_lower) & (predictions <= bin_upper)
            
            if np.sum(in_bin) > 0:
                accuracy_in_bin = np.mean(ground_truths[in_bin])
                avg_confidence_in_bin = np.mean(predictions[in_bin])
                calibration_error = np.abs(avg_confidence_in_bin - accuracy_in_bin)
                mce = max(mce, calibration_error)
        
        return mce
    
    def compute_brier_score(self) -> float:
        """
        计算Brier分数 (衡量概率预测的准确性)
        BS = (1/n) Σ (p_i - y_i)^2
        
        Returns:
            Brier分数 (越小越好)
        """
        if len(self.predictions) == 0:
            return 0.0
        
        return brier_score_loss(self.ground_truths, self.predictions)
    
    def compute_log_loss(self) -> float:
        """
        计算对数损失 (负对数似然)
        
        Returns:
            对数损失 (越小越好)
        """
        if len(self.predictions) == 0:
            return 0.0
        
        # 避免log(0)
        predictions = np.clip(self.predictions, 1e-7, 1 - 1e-7)
        return log_loss(self.ground_truths, predictions)
    
    def plot_reliability_diagram(self, output_path: str = 'theory/reliability_diagram.png'):
        """
        绘制可靠性曲线图
        
        Args:
            output_path: 输出路径
        """
        if len(self.predictions) == 0:
            print("没有数据可以绘制")
            return
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # 左图: 可靠性曲线
        fraction_of_positives, mean_predicted_value = self.compute_calibration_curve(n_bins=10)
        
        ax1.plot([0, 1], [0, 1], 'k--', label='完美校准', linewidth=2)
        ax1.plot(mean_predicted_value, fraction_of_positives, 'o-', 
                label='模型预测', linewidth=2, markersize=8, color='steelblue')
        
        ax1.set_xlabel('预测置信度', fontsize=12)
        ax1.set_ylabel('实际准确率', fontsize=12)
        ax1.set_title('可靠性曲线 (Reliability Diagram)', fontsize=14, fontweight='bold')
        ax1.legend(fontsize=11)
        ax1.grid(True, alpha=0.3)
        ax1.set_xlim([0, 1])
        ax1.set_ylim([0, 1])
        
        # 添加ECE和MCE信息
        ece = self.compute_ece()
        mce = self.compute_mce()
        ax1.text(0.05, 0.95, f'ECE = {ece:.4f}\nMCE = {mce:.4f}', 
                transform=ax1.transAxes, fontsize=11,
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # 右图: 置信度分布直方图
        predictions = np.array(self.predictions)
        ground_truths = np.array(self.ground_truths)
        
        # 正确预测和错误预测的置信度分布
        correct_mask = np.abs(predictions - ground_truths) < 0.5
        correct_confidences = predictions[correct_mask]
        incorrect_confidences = predictions[~correct_mask]
        
        ax2.hist(correct_confidences, bins=20, alpha=0.6, label='正确预测', 
                color='green', edgecolor='black')
        ax2.hist(incorrect_confidences, bins=20, alpha=0.6, label='错误预测', 
                color='red', edgecolor='black')
        
        ax2.set_xlabel('预测置信度', fontsize=12)
        ax2.set_ylabel('样本数量', fontsize=12)
        ax2.set_title('置信度分布', fontsize=14, fontweight='bold')
        ax2.legend(fontsize=11)
        ax2.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"可靠性曲线已保存到: {output_path}")
    
    def plot_calibration_by_predicate_type(self, 
                                          output_path: str = 'theory/calibration_by_type.png'):
        """
        按谓词类型分别绘制校准曲线
        
        Args:
            output_path: 输出路径
        """
        if len(self.predictions) == 0:
            print("没有数据可以绘制")
            return
        
        # 按谓词类型分组
        predicate_types = {}
        for i, pred in enumerate(self.predicates):
            pred_type = pred.split('(')[0] if '(' in pred else pred
            if pred_type not in predicate_types:
                predicate_types[pred_type] = {'preds': [], 'gts': []}
            predicate_types[pred_type]['preds'].append(self.predictions[i])
            predicate_types[pred_type]['gts'].append(self.ground_truths[i])
        
        # 绘制每种类型的校准曲线
        n_types = len(predicate_types)
        fig, axes = plt.subplots(1, min(n_types, 4), figsize=(16, 4))
        
        if n_types == 1:
            axes = [axes]
        
        for idx, (pred_type, data) in enumerate(list(predicate_types.items())[:4]):
            ax = axes[idx] if n_types > 1 else axes[0]
            
            preds = np.array(data['preds'])
            gts = np.array(data['gts'])
            
            # 计算校准曲线
            if len(preds) > 10:
                fraction_of_positives, mean_predicted_value = calibration_curve(
                    gts, preds, n_bins=min(10, len(preds)//2), strategy='uniform'
                )
                
                ax.plot([0, 1], [0, 1], 'k--', linewidth=1.5, alpha=0.7)
                ax.plot(mean_predicted_value, fraction_of_positives, 'o-', 
                       linewidth=2, markersize=6)
                
                # 计算ECE
                ece = np.mean(np.abs(fraction_of_positives - mean_predicted_value))
                
                ax.set_xlabel('预测置信度', fontsize=10)
                ax.set_ylabel('实际准确率', fontsize=10)
                ax.set_title(f'{pred_type}\n(ECE={ece:.3f})', fontsize=11, fontweight='bold')
                ax.grid(True, alpha=0.3)
                ax.set_xlim([0, 1])
                ax.set_ylim([0, 1])
        
        plt.tight_layout()
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"按类型的校准曲线已保存到: {output_path}")
    
    def generate_calibration_report(self) -> str:
        """
        生成校准报告
        
        Returns:
            报告文本
        """
        if len(self.predictions) == 0:
            return "没有数据"
        
        ece = self.compute_ece()
        mce = self.compute_mce()
        brier = self.compute_brier_score()
        logloss = self.compute_log_loss()
        
        report = []
        report.append("=" * 80)
        report.append("不确定性校准报告")
        report.append("=" * 80)
        report.append(f"\n样本数量: {len(self.predictions)}")
        report.append(f"平均预测置信度: {np.mean(self.predictions):.4f}")
        report.append(f"实际准确率: {np.mean(self.ground_truths):.4f}")
        report.append(f"\n校准指标:")
        report.append(f"  ECE (期望校准误差): {ece:.4f}")
        report.append(f"  MCE (最大校准误差): {mce:.4f}")
        report.append(f"  Brier分数: {brier:.4f}")
        report.append(f"  对数损失: {logloss:.4f}")
        
        # 校准质量评估
        report.append(f"\n校准质量评估:")
        if ece < 0.05:
            report.append("  ✓ 优秀 (ECE < 0.05)")
        elif ece < 0.10:
            report.append("  ○ 良好 (0.05 ≤ ECE < 0.10)")
        elif ece < 0.15:
            report.append("  △ 一般 (0.10 ≤ ECE < 0.15)")
        else:
            report.append("  ✗ 较差 (ECE ≥ 0.15)")
        
        # 按置信度区间统计
        report.append(f"\n按置信度区间统计:")
        predictions = np.array(self.predictions)
        ground_truths = np.array(self.ground_truths)
        
        bins = [(0.0, 0.5), (0.5, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.0)]
        for low, high in bins:
            mask = (predictions >= low) & (predictions < high)
            if np.sum(mask) > 0:
                avg_conf = np.mean(predictions[mask])
                accuracy = np.mean(ground_truths[mask])
                count = np.sum(mask)
                report.append(f"  [{low:.1f}, {high:.1f}): "
                            f"样本数={count:4d}, "
                            f"平均置信度={avg_conf:.3f}, "
                            f"准确率={accuracy:.3f}, "
                            f"差异={abs(avg_conf-accuracy):.3f}")
        
        report.append("\n" + "=" * 80)
        
        return "\n".join(report)


def temperature_scaling(logits: np.ndarray, labels: np.ndarray, 
                       initial_temp: float = 1.0) -> float:
    """
    温度缩放校准
    找到最优温度T使得校准误差最小
    
    Args:
        logits: 模型输出的logits
        labels: 真实标签
        initial_temp: 初始温度
        
    Returns:
        最优温度
    """
    from scipy.optimize import minimize
    
    def nll_loss(temp):
        """负对数似然损失"""
        scaled_logits = logits / temp
        probs = 1 / (1 + np.exp(-scaled_logits))
        probs = np.clip(probs, 1e-7, 1 - 1e-7)
        loss = -np.mean(labels * np.log(probs) + (1 - labels) * np.log(1 - probs))
        return loss
    
    result = minimize(nll_loss, x0=initial_temp, bounds=[(0.1, 10.0)])
    optimal_temp = result.x[0]
    
    return optimal_temp


def demonstrate_calibration():
    """演示校准分析"""
    print("=" * 80)
    print("不确定性校准演示")
    print("=" * 80)
    
    # 模拟数据: 过度自信的模型
    np.random.seed(42)
    n_samples = 1000
    
    calibrator = UncertaintyCalibration()
    
    # 生成模拟预测
    for i in range(n_samples):
        # 真实概率
        true_prob = np.random.beta(2, 2)
        ground_truth = np.random.random() < true_prob
        
        # 模型预测 (过度自信)
        if ground_truth:
            predicted_prob = min(0.99, true_prob + np.random.normal(0.2, 0.1))
        else:
            predicted_prob = max(0.01, true_prob - np.random.normal(0.2, 0.1))
        
        predicted_prob = np.clip(predicted_prob, 0.01, 0.99)
        
        # 随机选择谓词类型
        pred_types = ['On', 'Clear', 'CloseTo', 'Touching']
        pred_type = np.random.choice(pred_types)
        predicate = f"{pred_type}(obj_0,obj_1)"
        
        calibrator.add_prediction(predicate, predicted_prob, ground_truth)
    
    # 生成报告
    print(calibrator.generate_calibration_report())
    
    # 绘制图表
    calibrator.plot_reliability_diagram()
    calibrator.plot_calibration_by_predicate_type()
    
    print("\n校准分析完成!")


if __name__ == "__main__":
    demonstrate_calibration()


