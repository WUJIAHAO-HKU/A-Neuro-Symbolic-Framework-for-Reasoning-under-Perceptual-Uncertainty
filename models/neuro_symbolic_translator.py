"""
神经符号转换器
将视觉输入转换为带置信度的符号状态
"""

import torch
import torch.nn as nn
import torchvision.models as models
from typing import Dict, Tuple, List, Optional
import numpy as np


class GraphRelationReasoner(nn.Module):
    """
    基于图神经网络的关系推理模块
    - 节点：物体特征
    - 边：物体对的几何/上下文特征
    通过多轮消息传递显式建模物体间关系，然后对每一对物体输出关系概率。
    """

    def __init__(
        self,
        node_dim: int,
        edge_dim: int,
        hidden_dim: int,
        num_relations: int,
        num_message_passing: int = 2,
    ):
        super().__init__()
        self.num_relations = num_relations
        self.num_message_passing = num_message_passing

        # 将原始边特征映射到隐藏维度
        self.edge_encoder = nn.Sequential(
            nn.Linear(edge_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )

        # 消息函数 φ(h_i, h_j, e_ij)
        self.message_mlp = nn.Sequential(
            nn.Linear(node_dim * 2 + hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )

        # 节点更新函数 ψ(h_i, m_i)
        self.update_mlp = nn.Sequential(
            nn.Linear(node_dim + hidden_dim, node_dim),
            nn.ReLU(),
        )

        # 边分类器 g(h_i, h_j, e_ij)
        self.edge_classifier = nn.Sequential(
            nn.Linear(node_dim * 2 + hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, num_relations),
        )

    def forward(
        self,
        node_feats: torch.Tensor,          # [B, N, D_node]
        edge_feats: torch.Tensor,          # [B, N, N, D_edge]
    ) -> torch.Tensor:
        """
        Args:
            node_feats: 物体节点特征 [B, N, D_node]
            edge_feats: 物体对边特征（几何等）[B, N, N, D_edge]

        Returns:
            relations: 关系概率 [B, num_relations, N, N]
        """
        B, N, D_node = node_feats.shape

        # 编码边特征
        edge_h = self.edge_encoder(edge_feats)  # [B, N, N, H]

        h = node_feats

        for _ in range(self.num_message_passing):
            # 为构造消息准备 i/j 维度展开
            h_i = h.unsqueeze(2).expand(-1, -1, N, -1)  # [B, N, N, D_node]
            h_j = h.unsqueeze(1).expand(-1, N, -1, -1)  # [B, N, N, D_node]

            msg_input = torch.cat([h_i, h_j, edge_h], dim=-1)  # [B, N, N, 2D_node+H]
            messages = self.message_mlp(msg_input)             # [B, N, N, H]

            # 对来自所有 j 的消息求和得到 m_i
            m_i = messages.sum(dim=2)  # [B, N, H]

            # 更新节点特征
            update_input = torch.cat([h, m_i], dim=-1)  # [B, N, D_node+H]
            h = self.update_mlp(update_input)           # [B, N, D_node]

        # 最终使用更新后的节点特征和边特征进行关系分类
        h_i = h.unsqueeze(2).expand(-1, -1, N, -1)  # [B, N, N, D_node]
        h_j = h.unsqueeze(1).expand(-1, N, -1, -1)  # [B, N, N, D_node]
        edge_input = torch.cat([h_i, h_j, edge_h], dim=-1)  # [B, N, N, 2D_node+H]
        logits = self.edge_classifier(edge_input)           # [B, N, N, R]

        # 调整维度为 [B, R, N, N]
        logits = logits.permute(0, 3, 1, 2).contiguous()
        relations = torch.sigmoid(logits)
        return relations


class NeuroSymbolicTranslator(nn.Module):
    """
    神经符号转换器（支持可变数量的物体）
    输入：RGB图像
    输出：物体检测结果和关系预测（带置信度）
    使用注意力机制支持可变数量的物体
    """
    
    def __init__(
        self,
        max_objects: int = 10,
        num_objects: int = None,
                 num_relations: int = 5, 
        hidden_dim: int = 256,
        backbone: str = "resnet18",
        use_attention: bool = True,
    ):
        """
        初始化模型
        
        Args:
            max_objects: 最大物体数量（用于训练时的固定大小，推理时可变）
            num_objects: 物体数量（向后兼容，如果提供则设置max_objects）
            num_relations: 关系类型数量
            hidden_dim: 隐藏层维度
            backbone: 主干网络类型
            use_attention: 是否使用注意力机制（支持可变数量物体）
        """
        super().__init__()
        
        # 向后兼容：如果提供了num_objects，使用它作为max_objects
        if num_objects is not None:
            max_objects = num_objects
        
        self.max_objects = max_objects
        self.num_objects = max_objects  # 保持向后兼容
        self.num_relations = num_relations
        self.use_attention = use_attention
        
        # 主干网络
        if backbone == "resnet18":
            self.backbone = models.resnet18(pretrained=True)
            self.backbone.fc = nn.Identity()
            backbone_dim = 512
        elif backbone == "resnet34":
            self.backbone = models.resnet34(pretrained=True)
            self.backbone.fc = nn.Identity()
            backbone_dim = 512
        elif backbone == "resnet50":
            self.backbone = models.resnet50(pretrained=True)
            self.backbone.fc = nn.Identity()
            backbone_dim = 2048
        else:
            raise ValueError(f"Unknown backbone: {backbone}")
        
        # 物体特征编码器（将图像特征转换为物体特征）
        self.obj_feature_encoder = nn.Sequential(
            nn.Linear(backbone_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim)
        )
        
        if use_attention:
            # 使用注意力机制处理物体间关系
            # 自注意力层用于物体特征交互
            self.self_attention = nn.MultiheadAttention(
                embed_dim=hidden_dim,
                num_heads=8,
                dropout=0.1,
                batch_first=True,
            )
            
            # 可学习的物体查询（用于生成物体特征）
            self.register_parameter(
                "object_queries",
                nn.Parameter(torch.randn(1, max_objects, backbone_dim)),
            )
            
            # 物体检测头（基于注意力后的特征）
            self.obj_detector = nn.Sequential(
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
                nn.Dropout(0.3),
                nn.Linear(hidden_dim // 2, 5),  # (x, y, w, h, confidence)
            )
            
            # 图神经网络式关系推理器
            # 几何边特征维度：我们使用2D检测框构造相对几何约束
            # 对每对(i,j)使用如下特征：
            # [dx, dy, |dx|, |dy|, dist, w_i, h_i, w_j, h_j, ratio_w, ratio_h]
            edge_dim = 18
            self.graph_reasoner = GraphRelationReasoner(
                node_dim=hidden_dim,
                edge_dim=edge_dim,
                hidden_dim=hidden_dim,
                num_relations=num_relations,
                num_message_passing=2,
            )
        else:
            # 传统方法：固定大小输出（保留以向后兼容，仍然加入几何特征）
            self.obj_detector = nn.Sequential(
                nn.Linear(backbone_dim, hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.3),
                nn.Linear(hidden_dim, hidden_dim // 2),
                nn.ReLU(),
                nn.Linear(hidden_dim // 2, max_objects * 5),
        )
        
            # 简化版图推理器：使用全局图而非注意力节点特征
            edge_dim = 18
            self.graph_reasoner = GraphRelationReasoner(
                node_dim=backbone_dim,
                edge_dim=edge_dim,
                hidden_dim=hidden_dim,
                num_relations=num_relations,
                num_message_passing=2,
            )

    def _build_edge_geometry(
        self,
        boxes: torch.Tensor,
        positions_3d: Optional[torch.Tensor] = None,
    ) -> torch.Tensor:
        """
        根据2D检测框构造物体对几何特征，作为GNN边特征。
        Args:
            boxes: [B, N, 4]，分别为 (x, y, w, h)，假定已在[0,1]范围
        Returns:
            edge_feats: [B, N, N, 11]
        """
        B, N, _ = boxes.shape
        x, y, w, h = (
            boxes[..., 0],
            boxes[..., 1],
            boxes[..., 2],
            boxes[..., 3],
        )  # [B, N]

        # 计算中心点
        cx = x + 0.5 * w  # [B, N]
        cy = y + 0.5 * h  # [B, N]

        # 构造两两差分
        cx_i = cx.unsqueeze(2).expand(-1, -1, N)  # [B, N, N]
        cy_i = cy.unsqueeze(2).expand(-1, -1, N)
        cx_j = cx.unsqueeze(1).expand(-1, N, -1)  # [B, N, N]
        cy_j = cy.unsqueeze(1).expand(-1, N, -1)

        dx = cx_j - cx_i
        dy = cy_j - cy_i
        dist = torch.sqrt(dx**2 + dy**2 + 1e-6)

        w_i = w.unsqueeze(2).expand(-1, -1, N)
        h_i = h.unsqueeze(2).expand(-1, -1, N)
        w_j = w.unsqueeze(1).expand(-1, N, -1)
        h_j = h.unsqueeze(1).expand(-1, N, -1)

        ratio_w = w_i / (w_j + 1e-6)
        ratio_h = h_i / (h_j + 1e-6)

        base_features = [
            dx,
            dy,
            dx.abs(),
            dy.abs(),
            dist,
            w_i,
            h_i,
            w_j,
            h_j,
            ratio_w,
            ratio_h,
        ]
        feature_tensors = base_features

        if positions_3d is not None:
            px = positions_3d[..., 0]
            py = positions_3d[..., 1]
            pz = positions_3d[..., 2]

            px_i = px.unsqueeze(2).expand(-1, -1, N)
            py_i = py.unsqueeze(2).expand(-1, -1, N)
            pz_i = pz.unsqueeze(2).expand(-1, -1, N)
            px_j = px.unsqueeze(1).expand(-1, N, -1)
            py_j = py.unsqueeze(1).expand(-1, N, -1)
            pz_j = pz.unsqueeze(1).expand(-1, N, -1)

            dx3d = px_j - px_i
            dy3d = py_j - py_i
            dz3d = pz_j - pz_i
            dist3d = torch.sqrt(dx3d**2 + dy3d**2 + dz3d**2 + 1e-6)

            feature_tensors.extend([dx3d, dy3d, dz3d, dx3d.abs(), dy3d.abs(), dz3d.abs(), dist3d])
        else:
            zeros = boxes.new_zeros((B, N, N))
            feature_tensors.extend([zeros, zeros, zeros, zeros, zeros, zeros, zeros])

        edge_feats = torch.stack(feature_tensors, dim=-1)

        return edge_feats

    def forward(
        self,
        x: torch.Tensor,
        num_objects: Optional[int] = None,
        obj_positions_3d: Optional[torch.Tensor] = None,
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        前向传播
        
        Args:
            x: 输入图像 [B, 3, H, W]
            num_objects: 实际物体数量（如果为None，使用max_objects）
            
        Returns:
            obj_pred: 物体检测结果 [B, num_objects, 5]
            relations: 关系预测 [B, num_relations, num_objects, num_objects]
        """
        batch_size = x.size(0)
        if num_objects is None:
            num_objects = self.max_objects
        
        # 提取图像全局特征
        features = self.backbone(x)  # [B, backbone_dim]
        
        if self.use_attention:
            # 使用注意力机制处理可变数量的物体
            queries = self.object_queries.expand(batch_size, -1, -1)  # [B, max_objects, backbone_dim]
            
            # 图像特征广播并与查询相加
            img_features_expanded = features.unsqueeze(1).expand(-1, num_objects, -1)  # [B, num_objects, backbone_dim]
            combined_features = queries[:, :num_objects] + img_features_expanded      # [B, num_objects, backbone_dim]
            obj_features = self.obj_feature_encoder(combined_features)                # [B, num_objects, hidden_dim]
            
            # 自注意力进行多物体交互
            obj_features_attended, _ = self.self_attention(
                obj_features[:, :num_objects],
                obj_features[:, :num_objects],
                obj_features[:, :num_objects],
            )  # [B, num_objects, hidden_dim]
            
            # 物体检测（每个物体独立预测）
            obj_pred_list = []
            for i in range(num_objects):
                obj_pred_i = self.obj_detector(obj_features_attended[:, i])  # [B, 5]
                obj_pred_list.append(obj_pred_i)
            obj_pred = torch.stack(obj_pred_list, dim=1)  # [B, num_objects, 5]
            obj_pred = torch.sigmoid(obj_pred)
            
            # 使用检测框构造几何边特征
            boxes = obj_pred[:, :, :4]  # [B, N, 4]
            edge_feats = self._build_edge_geometry(boxes, positions_3d=obj_positions_3d)  # [B, N, N, D_edge]

            # 图神经网络式关系推理
            relations = self.graph_reasoner(
                node_feats=obj_features_attended[:, :num_objects],
                edge_feats=edge_feats,
            )  # [B, R, N, N]
        else:
            # 传统方法：使用全局特征作为节点特征，配合检测框几何信息进行关系推理
            obj_raw = self.obj_detector(features)  # [B, max_objects * 5]
            obj_pred = obj_raw.view(batch_size, self.max_objects, 5)
            obj_pred = torch.sigmoid(obj_pred)
            obj_pred = obj_pred[:, :num_objects]

            boxes = obj_pred[:, :, :4]  # [B, N, 4]
            edge_feats = self._build_edge_geometry(boxes, positions_3d=obj_positions_3d)  # [B, N, N, D_edge]
        
            # 将全局特征复制为每个物体的初始节点表示
            node_feats = features.unsqueeze(1).expand(-1, num_objects, -1)  # [B, N, D_backbone]
            relations = self.graph_reasoner(node_feats=node_feats, edge_feats=edge_feats)
        
        return obj_pred, relations
    
    def predict_symbols(self, image: np.ndarray, 
                       object_names: List[str],
                       relation_names: List[str]) -> Dict[str, float]:
        """
        预测符号状态（带置信度）
        支持可变数量的物体
        
        Args:
            image: RGB图像 [H, W, 3]
            object_names: 物体名称列表（可以是任意长度，最多max_objects）
            relation_names: 关系名称列表
            
        Returns:
            符号谓词及其置信度字典
        """
        self.eval()
        
        # 获取实际物体数量
        num_objects = len(object_names)
        if num_objects > self.max_objects:
            print(f"警告：物体数量 {num_objects} 超过最大数量 {self.max_objects}，只使用前 {self.max_objects} 个")
            num_objects = self.max_objects
            object_names = object_names[:self.max_objects]
        
        # 获取模型所在的设备
        device = next(self.parameters()).device
        
        # 预处理图像
        if isinstance(image, np.ndarray):
            # 转换为torch tensor
            image_tensor = torch.from_numpy(image).float()
            if image_tensor.dim() == 3:
                image_tensor = image_tensor.unsqueeze(0)
            # 调整维度顺序 [H, W, C] -> [B, C, H, W]
            if image_tensor.shape[-1] == 3:
                image_tensor = image_tensor.permute(0, 3, 1, 2)
            # 归一化到[0, 1]
            image_tensor = image_tensor / 255.0
            # 移动到正确的设备
            image_tensor = image_tensor.to(device)
        else:
            image_tensor = image.to(device) if hasattr(image, 'to') else image
        
        with torch.no_grad():
            obj_pred, relations = self.forward(image_tensor, num_objects=num_objects)
        
        # 转换为numpy
        obj_pred = obj_pred.cpu().numpy()[0]
        relations = relations.cpu().numpy()[0]
        
        # 构建符号字典
        symbols = {}
        
        # 对于每个关系类型和物体对
        for rel_idx, rel_name in enumerate(relation_names):
            if rel_name == "Clear":
                # Clear是一元关系，单独处理
                continue
            for i, obj1 in enumerate(object_names):
                for j, obj2 in enumerate(object_names):
                    if i == j:
                        continue
                    # 获取关系置信度
                    if i < relations.shape[1] and j < relations.shape[2]:
                        confidence = float(relations[rel_idx, i, j])
                        predicate = f"{rel_name}({obj1},{obj2})"
                        symbols[predicate] = confidence
        
        # 对于Clear关系（一元谓词），引入与On关系的层次依赖：
        # 如果存在On(A, obj)概率较高，则Clear(obj)概率应被抑制。
        if "Clear" in relation_names:
            # 找到On关系在 relation_names 中的索引（如果存在）
            on_index = None
            for idx, name in enumerate(relation_names):
                if name == "On":
                    on_index = idx
                    break

            for j, obj in enumerate(object_names):
                if j >= len(obj_pred):
                    continue

                base_conf = float(obj_pred[j, 4])  # 物体检测置信度作为基础可见性

                if on_index is not None and on_index < relations.shape[0]:
                    # 任何物体在其上方的最大On置信度
                    on_above = float(relations[on_index, :, j].max())
                    clear_conf = base_conf * (1.0 - on_above)
                else:
                    clear_conf = base_conf

                predicate = f"Clear({obj})"
                symbols[predicate] = clear_conf
        
        return symbols


# 关系定义
RELATION_PREDICATES = {
    0: 'On',      # A在B上面
    1: 'LeftOf',  # A在B左边
    2: 'CloseTo', # A靠近B
    3: 'Clear',   # 物体顶部空闲（一元谓词）
    4: 'Touching' # 与机器人夹爪接触
}

RELATION_NAMES = list(RELATION_PREDICATES.values())

