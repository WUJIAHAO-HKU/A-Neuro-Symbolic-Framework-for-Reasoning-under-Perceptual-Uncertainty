"""
Robot controller abstractions for running real-world stacking experiments.
Supports Franka Emika Panda and UR5 via MoveIt.
"""

from __future__ import annotations

import dataclasses
from typing import Dict, Optional, Union

import numpy as np

try:
    import moveit_commander  # type: ignore
    import geometry_msgs.msg  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    moveit_commander = None
    geometry_msgs = None


@dataclasses.dataclass
class GraspPose:
    position: np.ndarray  # xyz
    orientation: np.ndarray  # quaternion xyzw
    approach_offset: float = 0.05


class MockRobotController:
    """Mock robot controller for use when moveit_commander is not available.
    Implements the same interface as BaseRobotController but does not control a real robot.
    """
    
    def __init__(
        self,
        robot_description: str = "robot_description",
        move_group: str = "manipulator",
        gripper_group: Optional[str] = None,
    ):
        self.robot_description = robot_description
        self.move_group = move_group
        self.gripper_group_name = gripper_group
        print("Warning: Using mock robot controller (moveit_commander not available)")
    
    def move_to_pose(self, pose: np.ndarray, quat: np.ndarray) -> bool:
        """Mock implementation - always returns True."""
        return True
    
    def open_gripper(self):
        """Mock implementation - does nothing."""
        pass
    
    def close_gripper(self):
        """Mock implementation - does nothing."""
        pass
    
    def pick(self, grasp: GraspPose) -> bool:
        """Mock implementation - always returns True."""
        return True
    
    def place(self, place_pose: GraspPose) -> bool:
        """Mock implementation - always returns True."""
        return True


class BaseRobotController:
    """Base class that wraps a MoveIt commander interface."""

    def __init__(
        self,
        robot_description: str = "robot_description",
        move_group: str = "manipulator",
        gripper_group: Optional[str] = None,
    ):
        if moveit_commander is None:
            raise ImportError("moveit_commander is required for real robot control")

        moveit_commander.roscpp_initialize([])
        self.robot = moveit_commander.RobotCommander(robot_description=robot_description)
        self.scene = moveit_commander.PlanningSceneInterface()
        self.group = moveit_commander.MoveGroupCommander(move_group)
        self.gripper_group = (
            moveit_commander.MoveGroupCommander(gripper_group) if gripper_group else None
        )
        self.group.set_max_velocity_scaling_factor(0.4)
        self.group.set_max_acceleration_scaling_factor(0.3)

    def move_to_pose(self, pose: np.ndarray, quat: np.ndarray) -> bool:
        target = geometry_msgs.msg.Pose()
        target.position.x, target.position.y, target.position.z = pose
        target.orientation.x, target.orientation.y, target.orientation.z, target.orientation.w = quat

        self.group.set_pose_target(target)
        success = self.group.go(wait=True)
        self.group.stop()
        self.group.clear_pose_targets()
        return bool(success)

    def open_gripper(self):
        if self.gripper_group:
            joint_positions = self.gripper_group.get_current_joint_values()
            joint_positions = [0.04 for _ in joint_positions]
            self.gripper_group.go(joint_positions, wait=True)

    def close_gripper(self):
        if self.gripper_group:
            joint_positions = self.gripper_group.get_current_joint_values()
            joint_positions = [0.0 for _ in joint_positions]
            self.gripper_group.go(joint_positions, wait=True)

    def pick(self, grasp: GraspPose) -> bool:
        approach = grasp.position.copy()
        approach[2] += grasp.approach_offset
        if not self.move_to_pose(approach, grasp.orientation):
            return False
        if not self.move_to_pose(grasp.position, grasp.orientation):
            return False
        self.close_gripper()
        return self.move_to_pose(approach, grasp.orientation)

    def place(self, place_pose: GraspPose) -> bool:
        approach = place_pose.position.copy()
        approach[2] += place_pose.approach_offset
        if not self.move_to_pose(approach, place_pose.orientation):
            return False
        if not self.move_to_pose(place_pose.position, place_pose.orientation):
            return False
        self.open_gripper()
        return self.move_to_pose(approach, place_pose.orientation)


class PandaController(BaseRobotController):
    def __init__(self):
        super().__init__(
            robot_description="panda_robot_description",
            move_group="panda_arm",
            gripper_group="hand",
        )


class UR5Controller(BaseRobotController):
    def __init__(self):
        super().__init__(
            robot_description="robot_description",
            move_group="manipulator",
            gripper_group="robotiq_85",
        )


class MockPandaController(MockRobotController):
    """Mock Panda controller."""
    def __init__(self):
        super().__init__(
            robot_description="panda_robot_description",
            move_group="panda_arm",
            gripper_group="hand",
        )


class MockUR5Controller(MockRobotController):
    """Mock UR5 controller."""
    def __init__(self):
        super().__init__(
            robot_description="robot_description",
            move_group="manipulator",
            gripper_group="robotiq_85",
        )


def build_robot_controller(robot_cfg: Dict, use_mock: bool = False) -> Union[BaseRobotController, MockRobotController]:
    """
    Build a robot controller.
    
    Args:
        robot_cfg: Configuration dictionary with 'type' key
        use_mock: If True, use mock controller even if moveit_commander is available.
                  If False and moveit_commander is not available, automatically use mock.
    
    Returns:
        Robot controller instance
    """
    robot_type = robot_cfg.get("type", "").lower()
    
    # If moveit_commander is not available, automatically use mock
    if moveit_commander is None:
        use_mock = True
    
    if robot_type == "panda":
        if use_mock:
            return MockPandaController()
        return PandaController()
    if robot_type == "ur5":
        if use_mock:
            return MockUR5Controller()
        return UR5Controller()
    raise ValueError(f"Unsupported robot type: {robot_type}")

