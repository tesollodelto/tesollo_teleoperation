"""Relative MANUS tracker motion -> RB TCP target using a unified SE(3) transform.

Tracker position in metres, quaternion xyzw; RB TCP mm and Euler Rx,Ry,Rz degrees.
The relative motion is expressed in the MANUS world/tracking frame, not the
tracker's instantaneous local frame. C maps MANUS-world axes to RB-base axes.
"""
import math
import warnings
import numpy as np
from scipy.spatial.transform import Rotation


def _vector(values, length, name):
    a = np.asarray(values, dtype=float)
    if a.shape != (length,) or not np.isfinite(a).all():
        raise ValueError(f"{name} must contain {length} finite values")
    return a.copy()


def _rotation(quat_xyzw):
    q = _vector(quat_xyzw, 4, "tracker quaternion xyzw")
    norm = np.linalg.norm(q)
    if norm < 1e-8:
        raise ValueError("Invalid zero-length tracker quaternion")
    return Rotation.from_quat(q / norm).as_matrix()


class TrackerCalibration:
    def __init__(self, calibration_rpy=(0., 0., -90.), position_scale=1.):
        self.calibration_rpy = tuple(_vector(calibration_rpy, 3, "calibration_rpy"))
        if not math.isfinite(position_scale) or position_scale <= 0:
            raise ValueError("position_scale must be finite and positive")
        self.position_scale = float(position_scale)
        rx, ry, rz = self.calibration_rpy
        self.C = Rotation.from_euler("ZYX", [rz, ry, rx], degrees=True).as_matrix()
        self.H = np.eye(4)
        self.H[:3, :3] = self.C
        self.H_inv = np.eye(4)
        self.H_inv[:3, :3] = self.C.T
        self.initialized = False

    def reset(self):
        self.initialized = False

    def initialize(self, tracker_position, tracker_quat_xyzw, robot_tcp):
        self.pos0 = _vector(tracker_position, 3, "tracker_position")
        self.R0 = _rotation(tracker_quat_xyzw)
        tcp0 = _vector(robot_tcp, 6, "robot_tcp")
        rx, ry, rz = tcp0[3:]
        self.robot_pos0 = tcp0[:3].copy()
        self.robot_rot0 = Rotation.from_euler("ZYX", [rz, ry, rx], degrees=True).as_matrix()
        self.T_robot0 = np.eye(4)
        self.T_robot0[:3, :3] = self.robot_rot0
        self.T_robot0[:3, 3] = self.robot_pos0
        self.initialized = True


    def calculate_matrix(self, tracker_position, tracker_quat_xyzw):
        if not self.initialized:
            raise RuntimeError("Tracker calibration is not initialized")

        pos = _vector(tracker_position, 3, "tracker_position")
        Rt = _rotation(tracker_quat_xyzw)

        # 1. Calculate relative translation from the initial tracker position.
        delta_pos = (
            (pos - self.pos0)
            * (1000.0 * self.position_scale)
        )

        # 2. Calculate relative rotation from the initial tracker orientation.
        delta_rot = Rt @ self.R0.T

        # 3. Transform relative motion from the tracker frame to the RB base frame.
        robot_delta_pos = self.C @ delta_pos
        robot_delta_rot = self.C @ delta_rot @ self.C.T

        # 4. Calculate the target TCP position and orientation.
        target_pos = self.robot_pos0 + robot_delta_pos
        target_rot = robot_delta_rot @ self.robot_rot0

        # 5. Construct the final 4x4 homogeneous transformation matrix.
        target = np.eye(4)
        target[:3, :3] = target_rot
        target[:3, 3] = target_pos

        return target


    def calculate(self, tracker_position, tracker_quat_xyzw):
        target = self.calculate_matrix(tracker_position, tracker_quat_xyzw)
        with warnings.catch_warnings():
            warnings.simplefilter("error", UserWarning)
            try:
                rz, ry, rx = Rotation.from_matrix(target[:3, :3]).as_euler("ZYX", degrees=True)
            except UserWarning as exc:
                raise ValueError("Euler ZYX gimbal lock: target pose not reliable") from exc
        return tuple(float(v) for v in (*target[:3, 3], rx, ry, rz))
