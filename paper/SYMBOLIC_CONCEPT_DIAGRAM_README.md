# 符号主义概念解释图

## 📊 图表说明

这个TikZ图展示了神经符号框架如何识别样本中的物件信息并进行规划。

## 🎯 图表内容

### 主要组件

1. **视觉观察输入** (Visual Observation $I$)
   - 输入：RGB图像
   - 颜色：蓝色背景

2. **神经符号转换器** (Neural-Symbolic Translator $f_\theta$)
   - 处理：将视觉输入转换为符号表示
   - 颜色：绿色背景

3. **概率符号状态** (Probabilistic Symbolic State $\tilde{s}$)
   - 输出：带置信度的符号表示
   - 颜色：黄色背景

### 详细识别过程

4. **物件识别** (Object Detection)
   - 展示：obj_0: 0.85, obj_1: 0.92, obj_2: 0.78
   - 说明：每个物件都有置信度分数
   - 颜色：橙色背景

5. **关系提取** (Relation Extraction)
   - 展示：On(obj_0, obj_1): 0.88, Clear(obj_2): 0.91, LeftOf(obj_1, obj_2): 0.65
   - 说明：空间关系作为概率谓词
   - 颜色：紫色背景

6. **符号规划器** (Symbolic Planner)
   - 展示：目标、计划步骤
   - 说明：使用符号进行PDDL规划
   - 颜色：红色背景

## 📝 使用方法

### 在论文中引用

图表已添加到 `complete_paper.tex` 的 Method 章节：

```latex
\begin{figure*}[t]
\centering
\input{figures/symbolic_concept_diagram}
\caption{...}
\label{fig:symbolic_concept}
\end{figure*}
```

### 编译

在编译论文时，TikZ会自动渲染这个图：

```bash
cd paper
pdflatex complete_paper.tex
```

## 🎨 设计特点

1. **清晰的流程**：从左到右展示主流程
2. **详细的识别**：垂直展示物件和关系识别细节
3. **规划连接**：展示所有信息如何汇聚到规划器
4. **颜色编码**：不同颜色区分不同组件
5. **紧凑布局**：适合IEEE双栏格式

## 🔧 自定义

如需修改图表：

1. **调整位置**：修改 `at (x, y)` 坐标
2. **修改颜色**：更改 `fill=color!intensity`
3. **添加组件**：复制现有节点样式
4. **调整箭头**：修改 `\draw[arrow]` 路径

## 📍 文件位置

- **TikZ源文件**: `paper/figures/symbolic_concept_diagram.tex`
- **论文引用**: `paper/complete_paper.tex` (第150-155行)

