#!/usr/bin/env python3
"""
理论验证实验
验证理论公式与实际实验结果的一致性
"""

import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple, Optional
import sys
import os
from scipy import stats
from dataclasses import dataclass

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@dataclass
class UncertaintyMeasurement:
    """不确定性测量结果"""
    step: int
    uncertainty: float
    num_uncertain_predicates: int
    entropy: float
    timestamp: float


class TheoreticalVerification:
    """理论验证实验类"""
    
    def __init__(self):
        self.measurements = []
        self.information_actions = []
    
    def measure_uncertainty(self, beliefs: Dict[str, float], step: int) -> UncertaintyMeasurement:
        """
        测量当前的不确定性
        
        Args:
            beliefs: 信念状态 {predicate: probability}
            step: 当前步数
            
        Returns:
            不确定性测量结果
        """
        # 计算总体不确定性 (平均熵)
        entropies = []
        uncertain_count = 0
        
        for pred, prob in beliefs.items():
            if 0 < prob < 1:
                entropy = -prob * np.log2(prob) - (1-prob) * np.log2(1-prob)
                entropies.append(entropy)
                
                # 不确定谓词: 0.3 < prob < 0.7
                if 0.3 < prob < 0.7:
                    uncertain_count += 1
        
        avg_entropy = np.mean(entropies) if entropies else 0.0
        total_uncertainty = np.sum(entropies) if entropies else 0.0
        
        measurement = UncertaintyMeasurement(
            step=step,
            uncertainty=total_uncertainty,
            num_uncertain_predicates=uncertain_count,
            entropy=avg_entropy,
            timestamp=step
        )
        
        self.measurements.append(measurement)
        return measurement
    
    def verify_uncertainty_reduction(self, 
                                    alpha_theoretical: float = 0.3,
                                    plot: bool = True) -> Dict[str, float]:
        """
        验证不确定性减少公式: U_{k+1} = U_k · (1-α)
        
        Args:
            alpha_theoretical: 理论上的信息增益率
            plot: 是否绘图
            
        Returns:
            验证结果统计
        """
        if len(self.measurements) < 2:
            return {'error': 'insufficient_data'}
        
        # 提取不确定性序列
        steps = [m.step for m in self.measurements]
        uncertainties = [m.uncertainty for m in self.measurements]
        
        # 计算实际的α值
        actual_alphas = []
        for i in range(1, len(uncertainties)):
            if uncertainties[i-1] > 0:
                # U_{k+1} = U_k · (1-α)
                # α = 1 - U_{k+1}/U_k
                alpha_actual = 1 - uncertainties[i] / uncertainties[i-1]
                actual_alphas.append(alpha_actual)
        
        # 统计
        alpha_mean = np.mean(actual_alphas) if actual_alphas else 0.0
        alpha_std = np.std(actual_alphas) if actual_alphas else 0.0
        
        # 理论预测
        theoretical_uncertainties = [uncertainties[0]]
        for i in range(1, len(uncertainties)):
            u_next = theoretical_uncertainties[-1] * (1 - alpha_theoretical)
            theoretical_uncertainties.append(u_next)
        
        # 计算拟合度 (R²)
        ss_res = np.sum((np.array(uncertainties) - np.array(theoretical_uncertainties))**2)
        ss_tot = np.sum((np.array(uncertainties) - np.mean(uncertainties))**2)
        r_squared = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
        
        # 绘图
        if plot:
            self._plot_uncertainty_reduction(
                steps, uncertainties, theoretical_uncertainties,
                alpha_theoretical, alpha_mean
            )
        
        results = {
            'alpha_theoretical': alpha_theoretical,
            'alpha_actual_mean': alpha_mean,
            'alpha_actual_std': alpha_std,
            'r_squared': r_squared,
            'rmse': np.sqrt(np.mean((np.array(uncertainties) - np.array(theoretical_uncertainties))**2)),
            'alpha_deviation': abs(alpha_mean - alpha_theoretical)
        }
        
        return results
    
    def _plot_uncertainty_reduction(self, 
                                    steps: List[int],
                                    actual: List[float],
                                    theoretical: List[float],
                                    alpha_theory: float,
                                    alpha_actual: float):
        """绘制不确定性减少曲线"""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        
        # 左图: 不确定性随步数变化
        ax1.plot(steps, actual, 'o-', label='实际测量', 
                linewidth=2, markersize=6, color='steelblue')
        ax1.plot(steps, theoretical, 's--', label=f'理论预测 (α={alpha_theory:.2f})', 
                linewidth=2, markersize=5, color='coral', alpha=0.7)
        
        ax1.set_xlabel('步数', fontsize=12)
        ax1.set_ylabel('总不确定性', fontsize=12)
        ax1.set_title('不确定性减少验证', fontsize=14, fontweight='bold')
        ax1.legend(fontsize=11)
        ax1.grid(True, alpha=0.3)
        
        # 添加文本说明
        ax1.text(0.05, 0.95, 
                f'理论α = {alpha_theory:.3f}\n实际α = {alpha_actual:.3f}\n偏差 = {abs(alpha_theory-alpha_actual):.3f}',
                transform=ax1.transAxes, fontsize=10,
                verticalalignment='top',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        # 右图: 实际α值的分布
        if len(steps) > 2:
            actual_alphas = []
            for i in range(1, len(actual)):
                if actual[i-1] > 0:
                    alpha = 1 - actual[i] / actual[i-1]
                    actual_alphas.append(alpha)
            
            if actual_alphas:
                ax2.hist(actual_alphas, bins=20, alpha=0.7, color='steelblue', edgecolor='black')
                ax2.axvline(alpha_theory, color='red', linestyle='--', linewidth=2, 
                           label=f'理论值 ({alpha_theory:.2f})')
                ax2.axvline(np.mean(actual_alphas), color='green', linestyle='-', linewidth=2,
                           label=f'实际均值 ({np.mean(actual_alphas):.2f})')
                
                ax2.set_xlabel('α值', fontsize=12)
                ax2.set_ylabel('频数', fontsize=12)
                ax2.set_title('信息增益率分布', fontsize=14, fontweight='bold')
                ax2.legend(fontsize=11)
                ax2.grid(True, alpha=0.3, axis='y')
        
        plt.tight_layout()
        plt.savefig('theory/uncertainty_reduction_verification.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("不确定性减少验证图已保存")
    
    def verify_convergence_rate(self, 
                               threshold: float = 0.1,
                               alpha: float = 0.3) -> Dict[str, float]:
        """
        验证收敛速度公式: k* ≤ log(U_0/τ) / log(1/(1-α))
        
        Args:
            threshold: 不确定性阈值 τ
            alpha: 信息增益率
            
        Returns:
            验证结果
        """
        if len(self.measurements) < 2:
            return {'error': 'insufficient_data'}
        
        U_0 = self.measurements[0].uncertainty
        
        # 理论收敛步数
        if U_0 > threshold and alpha > 0 and alpha < 1:
            k_theoretical = np.log(U_0 / threshold) / np.log(1 / (1 - alpha))
        else:
            k_theoretical = float('inf')
        
        # 实际收敛步数
        k_actual = None
        for i, m in enumerate(self.measurements):
            if m.uncertainty <= threshold:
                k_actual = i
                break
        
        if k_actual is None:
            k_actual = len(self.measurements)
        
        results = {
            'U_0': U_0,
            'threshold': threshold,
            'alpha': alpha,
            'k_theoretical': k_theoretical,
            'k_actual': k_actual,
            'converged': k_actual < len(self.measurements),
            'ratio': k_actual / k_theoretical if k_theoretical < float('inf') else None
        }
        
        return results
    
    def verify_threshold_impact(self,
                               thresholds: List[float],
                               success_rates: List[float],
                               planning_times: List[float]) -> Dict:
        """
        验证阈值选择与性能的定量关系
        
        Args:
            thresholds: 测试的阈值列表
            success_rates: 对应的成功率
            planning_times: 对应的规划时间
            
        Returns:
            验证结果和拟合参数
        """
        # 拟合成功率与阈值的关系
        # 假设: success_rate = a * (1 - exp(-b * threshold))
        from scipy.optimize import curve_fit
        
        def success_model(tau, a, b):
            return a * (1 - np.exp(-b * tau))
        
        try:
            popt_success, _ = curve_fit(success_model, thresholds, success_rates,
                                       p0=[1.0, 5.0], bounds=([0, 0], [1.5, 20]))
            a_success, b_success = popt_success
        except:
            a_success, b_success = 1.0, 5.0
        
        # 拟合规划时间与阈值的关系
        # 假设: planning_time = c + d * threshold
        coeffs_time = np.polyfit(thresholds, planning_times, deg=1)
        d_time, c_time = coeffs_time
        
        # 计算R²
        success_pred = success_model(np.array(thresholds), a_success, b_success)
        r2_success = 1 - np.sum((np.array(success_rates) - success_pred)**2) / \
                        np.sum((np.array(success_rates) - np.mean(success_rates))**2)
        
        time_pred = c_time + d_time * np.array(thresholds)
        r2_time = 1 - np.sum((np.array(planning_times) - time_pred)**2) / \
                     np.sum((np.array(planning_times) - np.mean(planning_times))**2)
        
        # 找到最优阈值 (权衡成功率和时间)
        # 目标: maximize (success_rate - λ * planning_time)
        lambda_weight = 0.01  # 时间的权重
        
        tau_range = np.linspace(min(thresholds), max(thresholds), 100)
        objective = success_model(tau_range, a_success, b_success) - \
                   lambda_weight * (c_time + d_time * tau_range)
        optimal_idx = np.argmax(objective)
        optimal_threshold = tau_range[optimal_idx]
        
        # 绘图
        self._plot_threshold_impact(
            thresholds, success_rates, planning_times,
            success_model, a_success, b_success,
            c_time, d_time, optimal_threshold
        )
        
        results = {
            'success_model_params': {'a': a_success, 'b': b_success},
            'time_model_params': {'c': c_time, 'd': d_time},
            'r2_success': r2_success,
            'r2_time': r2_time,
            'optimal_threshold': optimal_threshold,
            'predicted_success_at_optimal': success_model(optimal_threshold, a_success, b_success),
            'predicted_time_at_optimal': c_time + d_time * optimal_threshold
        }
        
        return results
    
    def _plot_threshold_impact(self,
                              thresholds: List[float],
                              success_rates: List[float],
                              planning_times: List[float],
                              success_model, a, b, c, d,
                              optimal_threshold: float):
        """绘制阈值影响图"""
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 5))
        
        tau_range = np.linspace(min(thresholds), max(thresholds), 100)
        
        # 左图: 成功率 vs 阈值
        ax1.scatter(thresholds, success_rates, s=100, alpha=0.6, label='实验数据')
        ax1.plot(tau_range, success_model(tau_range, a, b), 'r-', 
                linewidth=2, label=f'拟合: {a:.2f}(1-exp(-{b:.2f}τ))')
        ax1.axvline(optimal_threshold, color='green', linestyle='--', 
                   linewidth=2, label=f'最优阈值 ({optimal_threshold:.2f})')
        
        ax1.set_xlabel('置信度阈值 τ', fontsize=12)
        ax1.set_ylabel('成功率', fontsize=12)
        ax1.set_title('成功率 vs 阈值', fontsize=14, fontweight='bold')
        ax1.legend(fontsize=10)
        ax1.grid(True, alpha=0.3)
        
        # 中图: 规划时间 vs 阈值
        ax2.scatter(thresholds, planning_times, s=100, alpha=0.6, label='实验数据', color='orange')
        ax2.plot(tau_range, c + d * tau_range, 'b-', 
                linewidth=2, label=f'拟合: {c:.2f} + {d:.2f}τ')
        ax2.axvline(optimal_threshold, color='green', linestyle='--', 
                   linewidth=2, label=f'最优阈值 ({optimal_threshold:.2f})')
        
        ax2.set_xlabel('置信度阈值 τ', fontsize=12)
        ax2.set_ylabel('规划时间 (ms)', fontsize=12)
        ax2.set_title('规划时间 vs 阈值', fontsize=14, fontweight='bold')
        ax2.legend(fontsize=10)
        ax2.grid(True, alpha=0.3)
        
        # 右图: 综合目标函数
        lambda_weight = 0.01
        objective = success_model(tau_range, a, b) - lambda_weight * (c + d * tau_range)
        
        ax3.plot(tau_range, objective, 'g-', linewidth=2)
        ax3.axvline(optimal_threshold, color='red', linestyle='--', 
                   linewidth=2, label=f'最优点 (τ={optimal_threshold:.2f})')
        ax3.scatter([optimal_threshold], [np.max(objective)], 
                   s=200, color='red', marker='*', zorder=5)
        
        ax3.set_xlabel('置信度阈值 τ', fontsize=12)
        ax3.set_ylabel('目标函数值', fontsize=12)
        ax3.set_title('综合优化目标', fontsize=14, fontweight='bold')
        ax3.legend(fontsize=10)
        ax3.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig('theory/threshold_impact_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        print("阈值影响分析图已保存")
    
    def generate_verification_report(self, 
                                    uncertainty_results: Dict,
                                    convergence_results: Dict,
                                    threshold_results: Dict) -> str:
        """生成理论验证报告"""
        report = []
        report.append("=" * 80)
        report.append("理论验证报告")
        report.append("=" * 80)
        
        # 1. 不确定性减少验证
        report.append("\n1. 不确定性减少公式验证: U_{k+1} = U_k · (1-α)")
        report.append("-" * 80)
        if 'error' not in uncertainty_results:
            report.append(f"  理论α值: {uncertainty_results['alpha_theoretical']:.4f}")
            report.append(f"  实际α均值: {uncertainty_results['alpha_actual_mean']:.4f}")
            report.append(f"  实际α标准差: {uncertainty_results['alpha_actual_std']:.4f}")
            report.append(f"  拟合优度 R²: {uncertainty_results['r_squared']:.4f}")
            report.append(f"  均方根误差: {uncertainty_results['rmse']:.4f}")
            report.append(f"  α偏差: {uncertainty_results['alpha_deviation']:.4f}")
            
            if uncertainty_results['alpha_deviation'] < 0.05:
                report.append("  ✓ 验证通过: 理论与实际高度一致")
            elif uncertainty_results['alpha_deviation'] < 0.10:
                report.append("  ○ 基本符合: 存在小偏差")
            else:
                report.append("  ✗ 偏差较大: 需要调整理论假设")
        
        # 2. 收敛速度验证
        report.append("\n2. 收敛速度公式验证: k* ≤ log(U_0/τ) / log(1/(1-α))")
        report.append("-" * 80)
        if 'error' not in convergence_results:
            report.append(f"  初始不确定性 U_0: {convergence_results['U_0']:.4f}")
            report.append(f"  阈值 τ: {convergence_results['threshold']:.4f}")
            report.append(f"  信息增益率 α: {convergence_results['alpha']:.4f}")
            report.append(f"  理论收敛步数: {convergence_results['k_theoretical']:.1f}")
            report.append(f"  实际收敛步数: {convergence_results['k_actual']}")
            
            if convergence_results['ratio'] is not None:
                report.append(f"  实际/理论比值: {convergence_results['ratio']:.2f}")
                
                if convergence_results['k_actual'] <= convergence_results['k_theoretical']:
                    report.append("  ✓ 验证通过: 实际收敛速度不慢于理论预测")
                else:
                    report.append("  ○ 实际收敛较慢,可能需要更多信息采集")
        
        # 3. 阈值选择验证
        report.append("\n3. 阈值选择与性能关系验证")
        report.append("-" * 80)
        if 'error' not in threshold_results:
            report.append(f"  成功率模型: SR(τ) = {threshold_results['success_model_params']['a']:.3f} × "
                        f"(1 - exp(-{threshold_results['success_model_params']['b']:.3f}τ))")
            report.append(f"  时间模型: T(τ) = {threshold_results['time_model_params']['c']:.2f} + "
                        f"{threshold_results['time_model_params']['d']:.2f}τ")
            report.append(f"  成功率拟合 R²: {threshold_results['r2_success']:.4f}")
            report.append(f"  时间拟合 R²: {threshold_results['r2_time']:.4f}")
            report.append(f"  最优阈值: {threshold_results['optimal_threshold']:.3f}")
            report.append(f"  预测成功率: {threshold_results['predicted_success_at_optimal']:.3f}")
            report.append(f"  预测规划时间: {threshold_results['predicted_time_at_optimal']:.2f} ms")
            
            if threshold_results['r2_success'] > 0.8 and threshold_results['r2_time'] > 0.7:
                report.append("  ✓ 模型拟合良好,阈值选择有理论依据")
            else:
                report.append("  ○ 模型拟合一般,关系可能更复杂")
        
        report.append("\n" + "=" * 80)
        
        return "\n".join(report)


def demonstrate_theoretical_verification():
    """演示理论验证"""
    print("=" * 80)
    print("理论验证演示")
    print("=" * 80)
    
    verifier = TheoreticalVerification()
    
    # 模拟不确定性减少过程
    print("\n1. 模拟不确定性减少...")
    U_0 = 10.0
    alpha_true = 0.25
    
    beliefs = {}
    for step in range(20):
        # 模拟信念状态
        U_k = U_0 * ((1 - alpha_true) ** step)
        
        # 添加噪声
        U_k_noisy = U_k * (1 + np.random.normal(0, 0.05))
        
        # 构造虚拟信念
        n_predicates = 20
        for i in range(n_predicates):
            prob = 0.5 + np.random.normal(0, U_k_noisy / n_predicates)
            prob = np.clip(prob, 0.01, 0.99)
            beliefs[f"pred_{i}"] = prob
        
        verifier.measure_uncertainty(beliefs, step)
    
    # 验证不确定性减少
    print("\n2. 验证不确定性减少公式...")
    uncertainty_results = verifier.verify_uncertainty_reduction(alpha_theoretical=0.3)
    print(f"  理论α: 0.30, 实际α: {uncertainty_results['alpha_actual_mean']:.3f}")
    print(f"  R²: {uncertainty_results['r_squared']:.3f}")
    
    # 验证收敛速度
    print("\n3. 验证收敛速度...")
    convergence_results = verifier.verify_convergence_rate(threshold=1.0, alpha=0.25)
    print(f"  理论收敛步数: {convergence_results['k_theoretical']:.1f}")
    print(f"  实际收敛步数: {convergence_results['k_actual']}")
    
    # 验证阈值影响
    print("\n4. 验证阈值选择...")
    thresholds = [0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9]
    # 模拟数据: 阈值越高,成功率越高但时间也越长
    success_rates = [0.65 + 0.3 * (1 - np.exp(-5*t)) + np.random.normal(0, 0.02) 
                    for t in thresholds]
    planning_times = [10 + 15 * t + np.random.normal(0, 1) for t in thresholds]
    
    threshold_results = verifier.verify_threshold_impact(
        thresholds, success_rates, planning_times
    )
    print(f"  最优阈值: {threshold_results['optimal_threshold']:.3f}")
    print(f"  预测成功率: {threshold_results['predicted_success_at_optimal']:.3f}")
    
    # 生成报告
    print("\n" + verifier.generate_verification_report(
        uncertainty_results, convergence_results, threshold_results
    ))


if __name__ == "__main__":
    demonstrate_theoretical_verification()


