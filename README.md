<img width="1479" height="1315" alt="Weixin Image_20251128043221_1304_44" src="https://github.com/user-attachments/assets/5cd76adc-a987-40ab-96a7-9af7ec0c18d9" /><div align="center">

# Neuro-Symbolic Task Planning under Perceptual Uncertainty

[![arXiv](https://img.shields.io/badge/arXiv-2511.14533-b31b1b.svg)](https://arxiv.org/abs/2511.14533)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PyBullet](https://img.shields.io/badge/Simulator-PyBullet-ED7F2D)

**A neuro-symbolic framework that bridges transformer-based perception with uncertainty-aware symbolic planning for tabletop manipulation.**

</div>

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Key Features](#key-features)
3. [System Architecture](#system-architecture)
4. [Dataset & Translator](#dataset--translator)
5. [Planning with Uncertainty](#planning-with-uncertainty)
6. [Benchmark Results](#benchmark-results)
7. [Getting Started](#getting-started)
8. [Repository Structure](#repository-structure)
9. [Citing](#citing)

---

## Project Overview

This repository accompanies the paper *“A Neuro-Symbolic Framework for Reasoning under Perceptual Uncertainty: Bridging Continuous Perception and Discrete Symbolic Planning”* (arXiv: [2511.14533](https://arxiv.org/abs/2511.14533)).

We combine a transformer-based perceptual front-end, graph neural network (GNN) relational reasoning, and an uncertainty-aware symbolic planner. The system reasons over probabilistic predicates derived from RGB-D observations, actively gathers information when ambiguity is high, and closes the loop in both simulation and real-world hardware.

---

## Key Features

- **Probabilistic Symbol Translator** – ResNet-18 backbone with multi-head self-attention and GNN message passing outputs calibrated predicate confidences for relations such as `On`, `LeftOf`, `CloseTo`, and `Clear`.
- **Adaptive Thresholding & Spatial Validation** – Relation-specific thresholds and geometric checks ensure high On-relation precision without expensive post-processing.
- **Uncertainty-Aware Symbolic Planner** – PDDL planning augmented with information-gathering actions (`look_closer`, `push_obstacle`) triggered by belief entropy.
- **Closed-Loop Execution** – Tight integration between perception and planning keeps uncertainty bounded while executing pick-and-place policies.
- **Sim-to-Real Transfer** – Lightweight domain adaptation plus guarded impedance control enable reproducible results on Franka Panda and UR5 platforms.

---

## System Architecture

<div align="center">
  <img width="1479" height="1315" alt="Weixin Image_20251128043221_1304_44" src="https://github.com/user-attachments/assets/edc28640-575f-4570-8e25-e32a0fed0cf2" />
  <p><em>Figure: Multi-modal perception, probabilistic symbol prediction, and uncertainty-aware planning.</em></p>
</div>

---

## Dataset & Translator

- **Synthetic Scenes:** 10,047 PyBullet-generated tabletop scenes covering 3–10 objects, stacked configurations, and varied spatial relations.
- **Translator Performance:** Overall F1 = 0.68 (Clear 0.75, LeftOf 0.68, On 0.52) with calibrated confidences (ECE 0.073).
- **Edge Features:** Relative 2D/3D geometry and size ratios injected into the GNN enable metric reasoning without hand-crafted rules.

<div align="center">
  <img width="4380" height="2220" alt="dataset_samples" src="https://github.com/user-attachments/assets/f088c36a-f898-488d-be81-dec3143a93ac" />
  <p><em>Figure: Diverse synthetic scenes with ground-truth symbolic labels.</em></p>
</div>

---

## Planning with Uncertainty

- **Belief Categories:** Predicates are classified as certain true/false or uncertain using a planning threshold $\tau_{\text{plan}} = 0.7$ (0.6 on YCB-Video).
- **Information Gain:** Theoretical guarantees bound uncertainty reduction ($U_{k+1} = U_k (1-\alpha)$, $\alpha \approx 0.3$) and ensure convergence within at most three sensing actions for typical scenes.
- **Planner Backend:** PDDL domain supports manipulation and sensing actions; policies are generated via A* with admissible heuristics, keeping plan depth to 4–6 steps on average.

---

## Benchmark Results

| Scenario (50 trials each) | Ours | DESPOT | POMCP | Symbolic+DL | SAC |
| --- | --- | --- | --- | --- | --- |
| **Simple Stack** | **94.0%** | 86.0% | 82.0% | 74.0% | 68.0% |
| **Deep Stack** | **90.0%** | 78.0% | 76.0% | 70.0% | 66.0% |
| **Clear + Stack** | **88.0%** | 76.0% | 74.0% | 68.0% | 62.0% |
| **Average** | **90.7%** | 80.0% | 77.3% | 70.7% | 65.3% |

- **Planning speed:** 10–15 ms per decision (vs. >100 ms for POMDP solvers).
- **Real Robots:** Panda (18/20 success, 2.1 actions), UR5 (16/20 success, 4.4 actions).
- **YCB-Video Complex Stack:** 88% success with optimal $\tau_{\text{plan}} = 0.6$; information gathering adds +10 percentage points when activated.

<div align="center">
  <img src="paper/figures/success_rate_comparison.png" alt="Success rate comparison" width="90%">
</div>

<div align="center">
  <img src="paper/figures/planning_time_comparison.png" alt="Planning time comparison" width="90%">
</div>

<div align="center">
  <img src="paper/figures/ycb_confidence_threshold_ablation.png" alt="YCB confidence threshold ablation" width="70%">
</div>

<div align="center">
  <img src="paper/figures/real_world_robots.png" alt="Real world executions" width="90%">
</div>

---

## Getting Started

### 1. Installation

```bash
git clone git@github.com:WUJIAHAO-HKU/A-Neuro-Symbolic-Framework-for-Reasoning-under-Perceptual-Uncertainty.git
cd A-Neuro-Symbolic-Framework-for-Reasoning-under-Perceptual-Uncertainty
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Generate Synthetic Data

```bash
# headless generation (fast)
python scripts/generate_data.py --num_samples 10000 --num_objects 5

# with PyBullet GUI preview
python scripts/generate_data.py --num_samples 1000 --gui
```

Generated files are stored under `data/raw/`.

### 3. Train the Translator

```bash
python scripts/train_translator.py --config configs/train_config.yaml
```

Checkpoints are saved to `checkpoints/best_model_*.pth`.

### 4. Run Benchmarks

```bash
# single scenario
python experiments/run_experiments.py --scenario simple_stack --num_trials 10

# sweep all canonical scenarios
python experiments/run_experiments.py --num_trials 50

# visualize execution
python experiments/run_experiments.py --scenario simple_stack --gui
```

### 5. Evaluate the Planner

```bash
python core/neuro_symbolic_planner.py --config configs/real_world_eval.yaml
```

Results and logs are written to `experiments/results/` and `logs/`.

---

## Repository Structure

```
.
├── core/               # Neuro-symbolic planner that closes the loop
├── models/             # Translator + relational reasoning modules
├── environment/        # PyBullet tabletop world, object assets, YCB helpers
├── planning/           # PDDL domain/problem files and planner wrappers
├── scripts/            # Data generation, training, and utility scripts
├── experiments/        # Experiment configs, runners, and reports
├── real_world/         # Robot controllers, calibration helpers
├── data/               # Synthetic datasets (raw + processed)
├── checkpoints/        # Pre-trained model weights
├── paper/              # LaTeX source, figures, and supplementary docs
└── README.md           # (this file)
```

See `USAGE.md` and `REAL_WORLD_EXPERIMENT_GUIDE.md` for additional details.

---

## Citing

If you use this project, please cite our arXiv preprint:

```bibtex
@article{wu2025neurosymbolic,
  title   = {A Neuro-Symbolic Framework for Reasoning under Perceptual Uncertainty: Bridging Continuous Perception and Discrete Symbolic Planning},
  author  = {Jiahao Wu and Shengwen Yu},
  journal = {arXiv preprint arXiv:2511.14533},
  year    = {2025}
}
```

---

**Questions or pull requests are welcome—feel free to open an issue or reach out via the contact information listed on the [arXiv page](https://arxiv.org/abs/2511.14533).**


