# TESOLLO DG-5F Teleoperation

[한국어](README.ko.md)

A Python-based teleoperation example integrating the TESOLLO DG-5F dexterous robotic hand, Rainbow Robotics RB5 collaborative robot, MANUS data gloves, and VIVE trackers.

The application maps human finger motion to DG-5F joint commands and converts relative wrist motion into RB5 Cartesian TCP targets. It supports left-hand, right-hand, and dual-side configurations.

## Features

- DG-5F hand motion retargeting using side-specific calibration matrices and joint limits.
- RB5 Cartesian control using the `move_servo_l` external command.
- Tracker-to-robot coordinate calibration and repeatable initialization.
- Independent hand and arm control enable settings for each side.
- Configurable TCP workspace limits and input/feedback freshness checks.
- Side-by-side console dashboard showing DG-5F joint position and current, RB5 joint and TCP feedback, tracker pose, target TCP, and connection status.

## Hardware and software requirements

| Component | Requirement |
| --- | --- |
| Robotic hand | TESOLLO DG-5F-M (left and/or right) |
| Collaborative robot | Rainbow Robotics RB5 |
| Data glove | MANUS Metagloves Pro or Metagloves Pro Haptic |
| Tracking | VIVE Tracker 3.0 and Base Station 2.0 |
| Host PC | Windows x64 |
| Python | Python 3.12 (64-bit recommended) |
| MANUS software | MANUS Core and SDK 3.2.1 |
| Tracking software | SteamVR (tutorial reference: 2.17.9) |

Linux operation and other software versions have not been validated for this integrated example.

## Project structure

```text
.
├── README.md
├── README.ko.md
├── THIRD_PARTY_NOTICES.md
├── Python/
│   ├── examples/
│   │   └── sdk_client.py
│   ├── dg_sdk/
│   │   ├── wrapper.py
│   │   ├── types.py
│   │   ├── hand_retargeting.py
│   │   ├── calibration_matrix_L.json
│   │   ├── calibration_matrix_R.json
│   │   ├── left/
│   │   └── right/
│   ├── rb_sdk/
│   │   ├── rb_client.py
│   │   └── tracker_calibration.py
│   └── manus_sdk/  # add separately; not included
├── LICENSE
└── Third-party notices/
```

The MANUS SDK directory shown above is added locally by the user; it is not shipped in this repository.

## Installation

1. Install Python 3.12 x64, MANUS Core, and SteamVR.
2. Pair and calibrate the gloves and trackers. Assign the correct trackers to the left and right hands in MANUS Core.
3. Connect the DG-5F and RB5 controllers to the host PC via Ethernet. Configure the DG-5F for Developer Mode according to its hardware manual.
4. From the repository root, install the Python dependencies in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install cffi numpy scipy
```

### Install the MANUS SDK separately

The MANUS SDK is **not included** in this repository.

1. Open the [official MANUS SDK download instructions](https://docs.manus-meta.com/3.2.0/Plugins/SDK/getting%20started/) and follow the MANUS Downloads link.
2. Download `MANUS_Core_3.2.1_SDK_Windows.zip` and extract it outside this repository.
3. Copy the entire `Python/manus_sdk/` directory from the extracted SDK into this project's `Python/` directory. Do not overwrite `Python/examples/sdk_client.py` with the original MANUS example.
4. Confirm the following layout (key files only). Keep all files in the copied SDK directory and retain the original SDK license and notices from the downloaded package.

```text
Python/
├── examples/sdk_client.py
├── dg_sdk/
├── rb_sdk/
└── manus_sdk/                   # copied from official SDK
    ├── __init__.py
    ├── manus_wrapper.py
    ├── generated/
    └── windows/x64/
        ├── ManusSDK.dll
        └── _manus_sdk.cp312-win_amd64.pyd
```

From the repository root, verify the SDK import before running the application:

```powershell
cd Python
..\.venv\Scripts\python.exe -c "from manus_sdk import lib, ffi; assert lib is not None and ffi is not None; print('MANUS SDK loaded')"
cd ..
```

An appropriate MANUS license with SDK access is required. The copied SDK directory is excluded from Git by `.gitignore`.

## Configuration

Edit `Python/examples/sdk_client.py`, in `SDKClient.__init__()`, before running the application.

| Setting | Description |
| --- | --- |
| `dg_ips` | IP address of each DG-5F controller (TCP port 502) |
| `rb_ips` | IP address of each RB5 controller (command port 5000, data port 5001) |
| `rb_tracker_ids` | Actual tracker ID for each side; use the main menu `[T] Trackers` to identify devices |
| `rb_tracker_rpy` | Tracker-to-RB base axis calibration in degrees; verify separately for each side |
| `hand_teleop_enabled` | Enable DG-5F finger motion per side |
| `robot_teleop_enabled` | Enable RB5 arm motion per side |
| `rb_workspace_limits` | Minimum and maximum TCP coordinates in the RB base frame, in mm |
| `rb_servo_period` | RB command period (source default: 0.05 s) |
| `rb_servo_params` | Servo L parameters `(t1, t2, gain, alpha)`; validate against the controller manual |

The source includes example network addresses, tracker IDs, calibration angles, and workspace bounds. Replace them with values appropriate to your installation. The supplied code enables hand and arm control by default; set both enable dictionaries to `False` for initial monitoring-only checks.

### Workspace limits

Each axis uses a `(minimum, maximum)` pair, not a symmetric absolute magnitude. Configure all three axes for each active robot. For example, the following deliberately unconfigured values block arm motion until installation-specific bounds are entered:

```python
self.rb_workspace_limits = {
    "left": {"x": None, "y": None, "z": None},
    "right": {"x": None, "y": None, "z": None},
}
```

Replace each `None` with a verified `(minimum_mm, maximum_mm)` tuple. Do not treat the numerical defaults in the source as validated safety limits.

## Running the application

From the repository root:

```powershell
.\.venv\Scripts\python.exe Python\examples\sdk_client.py
```

With MANUS Core running on the same PC, select `[2] Local Mode`. For Core on another PC, use `[3] Remote Mode` and select the appropriate host.

1. In the main menu, use `[G]` to inspect glove data and `[T]` to inspect trackers.
2. Press `[V]` to enter Teleoperation.
3. Select `[L]` Left, `[R]` Right, or `[B]` Both.
4. Press `[C]` Connect, then `[I]` Initialize.
5. Verify tracker directions, target TCP, workspace status and device feedback without enabling motion. Stop and restart the application after changing configuration settings.
6. Once the installation and safety checks are complete, enable the required control channels in the configuration, reconnect and initialize, then press `[T]` Teleoperation Start.
7. Press `[S]` to stop teleoperation. Use `[I]` to re-initialize before restarting as needed. Press `[D]` to disconnect when finished and `[Q]` to return or quit.

### Console dashboard

The dashboard displays LEFT and RIGHT panels side by side. Use Windows Terminal with at least 142 columns (preferably wider) and sufficient height.

| Display | Description |
| --- | --- |
| DG-5F | Five fingers, four joints per finger; position (deg) and current (displayed as mA) |
| Robot Joint | Six RB joint reference angles (deg) |
| Robot TCP | RB TCP reference position and orientation (mm/deg) |
| Tracker | Tracker position converted to mm and orientation converted from quaternion to Euler angles for display (deg) |
| Target TCP | Calculated RB Cartesian target (mm/deg) |
| Workspace | Target workspace validation status |

Confirm the DG SDK current scaling for your SDK version. Tracker Euler conversion is for display only; control uses the original quaternion.

## Control overview

```text
MANUS glove ergonomics -> HandRetargeting -> DGSDK.move_servo_joint()
MANUS tracker pose     -> TrackerCalibration -> Workspace validation
                       -> RBClient.send_command() -> RB5 move_servo_l
```

Initialization records the current tracker pose and RB TCP reference pose. Relative tracker translation is mapped to the robot base frame, and relative rotation is applied to the initial TCP orientation independently of translation. This avoids moving the target TCP position merely because the tracker rotates in place.

## Safety and troubleshooting

This example is a development tutorial, not a safety-rated robot controller. Workspace validation checks target TCP coordinates only; it does not guarantee collision avoidance, joint-limit compliance, safe stopping distance, or physical stopping. Use the robot manufacturer's safety functions, emergency stop, appropriate guarding and validated operating limits. Test each side independently at low speed before dual-side operation.

| Symptom | Check |
| --- | --- |
| Connection fails | IP addresses, network configuration, controller ports and DG Developer Mode |
| Initialization fails | Tracker ID, tracker assignment, fresh RB feedback and tracker data |
| Workspace blocked | Configured bounds and target TCP coordinates |
| Start unavailable | Connection, initialization and enabled control channels |
| Dashboard wraps or clips | Terminal width and height |
| SDK import fails | Python architecture/version, SDK binaries and installed dependencies |

## Documentation and resources

- [TESOLLO GitHub](https://github.com/tesollodelto)
- [MANUS SDK 3.2.1 resources](https://docs.manus-meta.com/3.2.0/Plugins/SDK/getting%20started/)
- [MANUS Metagloves Pro Haptic documentation](https://docs.manus-meta.com/3.2.1/Products/Metagloves%20Pro%20Haptic/)
- [VIVE Business tracking software](https://business.vive.com/us/solutions/dms/)
- Refer to the DG-5F-M hardware manual and RB Series controller manual for device-specific configuration and safety requirements.

## License and acknowledgments

This project incorporates code based on the MANUS Python SDK example and integrates TESOLLO hand control and RB5 teleoperation functionality.

This software contains source code provided by Manus Technology Group B.V.

The MANUS SDK is not distributed in this repository. MANUS-derived example code and the separately obtained SDK remain subject to the applicable MANUS Software License Agreement. See the original [MANUS license](LICENSE) and [retained third-party notices](Third-party%20notices/) (provided for reference; the SDK binaries are not included). Third-party components retain their respective license terms. No blanket open-source license or additional redistribution rights are granted by this README.

The original DG SDK is subject to the [BSD 3-Clause License](Python/dg_sdk/LICENSE). See [component license notices](THIRD_PARTY_NOTICES.md) for scope. No separate license has been assigned here to newly developed integration code.

TESOLLO, MANUS, Rainbow Robotics and VIVE product names identify the respective products used in this example.
