# TESOLLO DG-5F 텔레오퍼레이션

[English](README.md)

TESOLLO DG-5F 다관절 로봇핸드, Rainbow Robotics RB5 협동로봇, MANUS 데이터 글러브 및 VIVE Tracker를 연동하는 Python 기반 텔레오퍼레이션 예제입니다. 손가락 움직임을 DG-5F 관절 명령으로 변환하고 손목의 상대 움직임을 RB5 TCP 목표 위치 및 자세로 변환합니다. 좌측, 우측 및 양측 제어를 지원합니다.

## 주요 기능

- 좌우 보정 행렬 및 관절 제한을 이용한 손가락 모션 리타게팅
- `move_servo_l` 명령을 이용한 RB5 TCP 제어
- Tracker와 로봇 좌표계 보정 및 초기화
- 좌우 손과 로봇암 제어의 개별 활성화
- TCP 작업 공간 제한 및 입력·피드백 갱신 상태 확인
- 관절 위치·전류, 로봇 TCP, Tracker 및 목표 TCP를 표시하는 콘솔 대시보드

## 요구 환경

| 항목 | 요구 사항 |
|---|---|
| 로봇핸드 | TESOLLO DG-5F-M (좌/우) |
| 협동로봇 | Rainbow Robotics RB5 |
| 데이터 글러브 | MANUS Metagloves Pro 또는 Pro Haptic |
| 트래킹 | VIVE Tracker 3.0, Base Station 2.0 |
| PC | Windows x64 |
| Python | 3.12 64비트 권장 |
| MANUS | Core 및 SDK 3.2.1 |
| 트래킹 소프트웨어 | SteamVR (튜토리얼 기준 2.17.9) |

Linux 및 다른 버전의 통합 동작은 검증되지 않았습니다.

## 프로젝트 구조

```text
.
├── README.md
├── README.ko.md
├── LICENSE
├── THIRD_PARTY_NOTICES.md
├── Third-party notices/
└── Python/
    ├── examples/sdk_client.py
    ├── dg_sdk/                 # DG SDK, 리타게팅, 보정 파일
    │   ├── LICENSE
    │   ├── left/
    │   └── right/
    ├── rb_sdk/                 # RB 통신 및 Tracker 좌표 변환
    └── manus_sdk/              # 별도 복사 (미포함)
```

## 설치

1. Python 3.12 x64, MANUS Core 및 SteamVR을 설치합니다.
2. 글러브와 Tracker를 연결하고 보정한 뒤 MANUS Core에서 좌우 Tracker를 지정합니다.
3. DG-5F와 RB5를 PC에 Ethernet으로 연결하고 DG-5F를 Developer Mode로 설정합니다.
4. 프로젝트 최상위 폴더에서 PowerShell을 실행합니다.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install cffi numpy scipy
```

### MANUS SDK 별도 설치

본 Repository에는 **MANUS SDK가 포함되어 있지 않습니다.**

1. [MANUS 공식 SDK 다운로드 안내](https://docs.manus-meta.com/3.2.0/Plugins/SDK/getting%20started/)에서 MANUS Downloads 링크로 이동합니다.
2. `MANUS_Core_3.2.1_SDK_Windows.zip`을 다운로드하고 프로젝트 외부에 압축을 해제합니다.
3. 압축 해제한 SDK의 `Python/manus_sdk/` 폴더 전체를 본 프로젝트의 `Python/` 폴더 아래에 복사합니다. MANUS 원본 예제로 본 프로젝트의 `Python/examples/sdk_client.py`를 덮어쓰지 마십시오.
4. 아래 경로에 주요 파일이 있는지 확인합니다. 복사한 SDK 폴더의 모든 파일과 다운로드한 원본의 라이선스 및 고지문을 유지하십시오.

```text
Python/
├── examples/sdk_client.py
├── dg_sdk/
├── rb_sdk/
└── manus_sdk/                   # 공식 SDK에서 복사
    ├── __init__.py
    ├── manus_wrapper.py
    ├── generated/
    └── windows/x64/
        ├── ManusSDK.dll
        └── _manus_sdk.cp312-win_amd64.pyd
```

프로젝트 최상위 폴더에서 다음 명령으로 SDK 로딩을 확인합니다.

```powershell
cd Python
..\.venv\Scripts\python.exe -c "from manus_sdk import lib, ffi; assert lib is not None and ffi is not None; print('MANUS SDK loaded')"
cd ..
```

SDK 사용 권한이 활성화된 MANUS 라이선스가 필요합니다. 복사한 SDK 폴더는 `.gitignore`를 통해 Git 추적 대상에서 제외됩니다.

## 설정

`Python/examples/sdk_client.py`의 `SDKClient.__init__()`에서 설치 환경에 맞게 변경합니다.

| 설정 | 설명 |
|---|---|
| `dg_ips` | DG-5F IP (TCP 502) |
| `rb_ips` | RB5 IP (명령 5000, 데이터 5001) |
| `rb_tracker_ids` | 좌우 Tracker ID |
| `rb_tracker_rpy` | Tracker와 RB 베이스 좌표계 보정 각도 (deg) |
| `hand_teleop_enabled` | 좌우 손가락 제어 활성화 |
| `robot_teleop_enabled` | 좌우 로봇암 제어 활성화 |
| `rb_workspace_limits` | 축별 TCP 최솟값·최댓값 (mm) |
| `rb_servo_period` | 명령 주기 (기본 0.05초) |
| `rb_servo_params` | Servo L 파라미터 (t1, t2, gain, alpha) |

초기 확인 시 손과 로봇암 제어를 모두 False로 설정하십시오. 소스의 IP, Tracker ID, 보정 각도 및 작업 공간 값은 설치 환경에 맞게 변경해야 합니다. 작업 공간은 각 축의 `(minimum_mm, maximum_mm)` 쌍으로 설정하며, 기본값을 안전 인증된 제한으로 간주하지 마십시오.

## 실행

```powershell
.\.venv\Scripts\python.exe Python\examples\sdk_client.py
```

MANUS Core가 동일 PC에서 실행 중이면 `[2] Local Mode`, 다른 PC에 있으면 `[3] Remote Mode`를 선택합니다.

1. 메인 메뉴의 `[G]`, `[T]`에서 글러브와 Tracker 데이터를 확인합니다.
2. `[V]` Teleoperation 진입 후 `[L]`, `[R]`, `[B]`로 제어 대상을 선택합니다.
3. `[C]` Connect 후 `[I]` Initialize를 실행합니다.
4. 움직임을 활성화하기 전에 Tracker 방향, 목표 TCP, 작업 공간 및 피드백을 확인합니다.
5. 안전 확인 후 필요한 제어 채널을 활성화하고 재실행·연결·초기화한 뒤 `[T]`로 제어를 시작합니다.
6. `[S]`로 정지하고 필요 시 `[I]`로 재초기화합니다. `[D]`로 연결을 해제하고 `[Q]`로 돌아갑니다.

## 제어 흐름 및 대시보드

```text
MANUS 글러브 → HandRetargeting → DGSDK.move_servo_joint()
MANUS Tracker → TrackerCalibration → 작업 공간 검사
              → RBClient.send_command() → RB5 move_servo_l
```

초기화 시 Tracker와 RB TCP 기준 자세를 저장합니다. 상대 위치와 회전을 분리하여 계산하므로 Tracker가 제자리에서 회전할 때 목표 TCP 위치가 함께 회전하지 않습니다. 대시보드는 좌우 관절 위치·전류, RB 관절 및 TCP 기준값, Tracker 자세, 목표 TCP 및 작업 공간 상태를 표시합니다. 전류 표시 단위의 환산은 사용 SDK 버전에서 확인하십시오. Windows Terminal은 142열 이상을 권장합니다.

## 안전 및 문제 해결

본 예제는 개발용이며 안전 인증된 제어기가 아닙니다. TCP 목표 좌표 검사는 충돌, 관절 제한, 정지 거리 또는 실제 정지를 보장하지 않습니다. 제조사의 안전 기능, 비상정지 및 방호 장치를 사용하고 각 측을 저속에서 독립적으로 검증하십시오.

| 증상 | 확인 사항 |
|---|---|
| 연결 실패 | IP, 네트워크, 포트, DG Developer Mode |
| 초기화 실패 | Tracker ID, 좌우 할당, 최신 피드백 |
| 작업 공간 제한 | 축별 범위 및 목표 TCP |
| 시작 불가 | 연결, 초기화, 제어 활성화 설정 |
| 화면 잘림 | 터미널 너비 및 높이 |
| SDK import 실패 | Python 버전·아키텍처, 바이너리, 의존성 |

## 참고 자료

- [TESOLLO GitHub](https://github.com/tesollodelto)
- [MANUS SDK 3.2.1](https://docs.manus-meta.com/3.2.0/Plugins/SDK/getting%20started/)
- [MANUS Metagloves Pro Haptic](https://docs.manus-meta.com/3.2.1/Products/Metagloves%20Pro%20Haptic/)
- [VIVE 트래킹 소프트웨어](https://business.vive.com/us/solutions/dms/)
- DG-5F-M 및 RB Series 제조사 매뉴얼

## 라이선스 및 저작권

This software contains source code provided by Manus Technology Group B.V.

MANUS SDK는 본 Repository에서 배포하지 않습니다. MANUS 파생 코드 및 별도로 취득한 SDK는 [MANUS 원본 라이선스](LICENSE)의 적용을 받습니다. [Third-party notices](Third-party%20notices/)에는 MANUS SDK 원본의 외부 라이브러리 고지문을 참고용으로 유지합니다(SDK 바이너리 미포함). 기존 TESOLLO DG SDK는 [BSD 3-Clause License](Python/dg_sdk/LICENSE)의 적용을 받습니다. 상세 범위는 [구성 요소별 고지](THIRD_PARTY_NOTICES.md)를 참조하십시오. 신규 통합 코드에는 별도의 라이선스를 임의로 부여하지 않았으며, 이 README는 추가 재배포 권한을 부여하지 않습니다.
