# Quick Start Guide: Comprehensive Experiments

## 🚀 Quick Start

### 1. Run All Comprehensive Experiments (Recommended)

```bash
# Run all scenarios with 50 trials each + generate theory report
python3 scripts/run_all_experiments.py --num_trials 50 --generate_theory
```

**Expected Time**: 2-4 hours  
**Output**: 
- Results in `experiments/results/comprehensive_*.json`
- Summary report in `experiments/results/experiment_summary_*.md`
- Theory report in `theory/theoretical_analysis_report.md`

### 2. Run Single Scenario Comprehensive Experiment

```bash
# Test one scenario first
python3 experiments/enhanced_experiments.py --scenario simple_stack --num_trials 30
```

### 3. Generate Challenging Dataset

```bash
# Generate dataset with occlusion and lighting variations
python3 data/enhanced_data_generator.py
```

### 4. Generate Visualizations

```bash
# After experiments, generate all visualizations
python3 scripts/visualize_results.py --all
```

---

## 📊 What You Get

### Comprehensive Results Include:

1. **Our Method** (Standard Configuration)
   - Success rate with 95% CI
   - Average steps with std dev
   - Statistical analysis

2. **Ablation Studies**
   - Without information gathering
   - Different confidence thresholds (0.5-0.9)
   - Model architecture comparison

3. **Baseline Comparisons**
   - Perfect Perception
   - Neural End-to-End
   - Traditional Planner
   - NS-CL
   - Neural-Symbolic VQA

4. **Statistical Tests**
   - t-tests for all comparisons
   - p-values and significance
   - Effect sizes (Cohen's d)

5. **Theoretical Analysis**
   - Convergence guarantees
   - Optimality analysis
   - Uncertainty propagation
   - Complexity analysis

---

## 📁 Output Files

After running experiments, you'll find:

```
experiments/results/
├── comprehensive_simple_stack_*.json      # Detailed results
├── comprehensive_complex_stack_*.json
├── comprehensive_summary_*.json           # All results
└── experiment_summary_*.md                # Human-readable report

theory/
└── theoretical_analysis_report.md         # Theory report

visualizations/
├── model_predictions.png                  # Updated with tables
├── training_curves.png
├── experiment_results.png
├── confidence_distribution.png
└── comprehensive_experiment_results.png
```

---

## 🔍 Understanding Results

### Success Rate with CI
```
Success Rate: 95.2% (95% CI: [92.1%, 98.3%])
```
- Mean success rate: 95.2%
- 95% confidence interval: 92.1% to 98.3%
- True success rate is likely within this range

### Statistical Significance
```
p-value: 0.023
Significant: True
Effect Size: 0.65
```
- p < 0.05: Statistically significant difference
- Effect size: Moderate to large practical significance

### Ablation Results
Shows impact of removing/modifying components:
- Without info gathering: Shows importance of active uncertainty reduction
- Different thresholds: Shows optimal confidence threshold
- Model architecture: Shows performance vs. efficiency trade-off

---

## ⚙️ Configuration Options

### Experiment Configuration

```bash
# Custom number of trials
python3 scripts/run_all_experiments.py --num_trials 100

# Specific scenarios only
python3 scripts/run_all_experiments.py --scenarios simple_stack complex_stack --num_trials 50

# Custom model
python3 scripts/run_all_experiments.py --model_path checkpoints/custom_model.pth --num_trials 50
```

### Data Generation Configuration

Edit `data/enhanced_data_generator.py`:
- `enable_occlusion`: Enable/disable occlusion
- `enable_lighting`: Enable/disable lighting variations
- `use_ycb_objects`: Use YCB objects (requires dataset)

---

## 📝 Paper Integration

### Using Results in LaTeX

1. **Copy results from JSON files**:
   ```python
   import json
   with open('experiments/results/comprehensive_simple_stack_*.json') as f:
       results = json.load(f)
   ```

2. **Use LaTeX sections**:
   - `paper/related_work.tex` - Related work
   - `paper/experiments_analysis.tex` - Experiment analysis
   - `paper/limitations_discussion.tex` - Limitations

3. **Update tables** with actual results from JSON files

---

## 🐛 Troubleshooting

### Issue: Experiments take too long
**Solution**: Reduce number of trials for testing
```bash
python3 scripts/run_all_experiments.py --num_trials 10  # Quick test
```

### Issue: Memory errors
**Solution**: Run scenarios one at a time
```bash
python3 experiments/enhanced_experiments.py --scenario simple_stack --num_trials 30
```

### Issue: Import errors
**Solution**: Ensure you're in project root
```bash
cd "/home/wujiahao/Neuro-Symbolic Task Planning for Tabletop Manipulation under Perceptual Uncertainty"
```

---

## 📚 Additional Resources

- **Theory Report**: `theory/theoretical_analysis_report.md`
- **Status Report**: `FINAL_STATUS_REPORT.md`
- **Improvements Summary**: `COMPREHENSIVE_IMPROVEMENTS.md`
- **Paper Readiness**: `PAPER_READINESS_ASSESSMENT.md`

---

## ✅ Verification Checklist

Before submission, verify:

- [ ] All scenarios run successfully
- [ ] Statistical tests show significance (p < 0.05)
- [ ] Confidence intervals are reasonable
- [ ] Ablation studies show expected trends
- [ ] Baseline comparisons are fair
- [ ] Theory report is complete
- [ ] Visualizations are updated
- [ ] Paper sections are integrated
- [ ] Results are consistent

---

**Ready to publish!** 🎉

