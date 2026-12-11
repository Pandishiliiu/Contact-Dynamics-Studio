# Contact Dynamics Studio

双 FR3 / Wave 手的接触动力学分析与历史实验回放界面。同步展示真实关节轨迹、接触力、插入几何、数据有效性与下游诊断门控。

**Recorded Simulation — Replay**：本软件播放已有实验记录，不会运行物理仿真、训练策略或生成新的传感器读数。

![Mixed Instrument Mode](screenshots/15_Mixed_Instrument_Mode.png)

## 功能

- **Live Scope（F2）**：默认 5 秒 Strip Chart；支持 Sweep / Full History 和 1、2、5、10、20 秒窗口。
- **Analog Gauge（F3）**：SVG 270°工业指针表，真实当前值、Peak Hold、可调整量程与阈值标记。
- **Full Trace（F4）**：保留完整实验分析、图例、缩放、PNG / CSV 导出。
- **Mixed Instruments（F5）**：三接触力表和深度、位移、Torque / CV 曲线；Presentation 默认布局。
- 每通道独立选择显示方式、替换测量通道或展开历史。
- 左右手独立五指 **Distal Channels**；近端碰撞通过独立全手通道展示。
- 零接触、INVALID、STALE、N/A 分开表示；无效时灰针保留过去最后有效位置。
- 曲线与零线之间采用半透明填充：正值蓝色、负值红色，缺测处断开。
- 阶段条与进度滑块共用时间横轴；阶段边界对齐滑块中心的实际移动范围。

所有动态面板共享 `playbackTime`。接触数据保持 120 Hz，控制记录保持 60 Hz。只有三维姿态允许视觉插值，力传感器读数不插值。

## 本地运行

本仓库提供软件源码、前端依赖、实际运行截图、演示视频和验收记录。**原始 E1/E2/E3 数据、团队视频和机器人模型不随公开仓库分发**。需要使用你有权限访问的实验数据与模型资产，或已经构建好的本地 `datasets/`、`models/` 缓存。

运行环境：Python 3.11+、支持 WebGL 的现代浏览器。运行服务使用 Python 标准库；离线数据导入和模型导出需要 `requirements.txt` 中的 NumPy、SciPy、trimesh。Three.js 和 ECharts 已随仓库本地提供。

1. 克隆仓库并创建配置。

   ```powershell
   git clone https://github.com/Pandishiliiu/Contact-Dynamics-Studio.git
   cd Contact-Dynamics-Studio
   Copy-Item app_config.example.json app_config.json
   ```

2. 编辑 `app_config.json`，填写本机 Python 解释器、授权 DexManip 源目录、Week 6 runs 和 GPT_REVIEW 分析目录的绝对路径。目录结构见 [数据约定](docs/DATA_CONTRACT.md)。现有导入器对应 `E1_nominal_attempt2`、`E2_upward_failure`、`E3_missing_stale`，以及可选的已有团队参考分析流程；构建完整 catalog 需要这些来源。

3. 若已有构建缓存，将其放入本仓库的 `datasets/`、`models/`，并准备对应 `reports/analysis_parameters.json` 和 `reports/documentation.json`。否则使用原实验源构建。

   ```powershell
   # 使用 app_config.json 中配置的同一 Python 环境
   python -m pip install -r requirements.txt
   .\Build_ContactStudio.ps1
   ```

4. 双击 `Start_ContactStudio.bat` 或运行 `Start_ContactStudio.ps1`。默认地址为 `http://127.0.0.1:7866`；端口被其他应用占用时，启动器选择相邻可用端口。`Stop_ContactStudio.ps1` 只停止身份核验通过的本软件进程。

macOS / Linux 可在准备相同配置及缓存后运行 `python backend/server.py --port 7866`；附带的一键启动器面向 Windows。

## 实际验收

以下是已有数据环境中的实际浏览器验收结果，并不代表不带数据的全新克隆可以直接执行这些实验测试：

| 检查 | 通过数量 | 记录 |
| --- | ---: | --- |
| 原有分析、播放、对比与导出 | 38 | [browser_acceptance.json](reports/browser_acceptance.json) |
| 仪表与真实 E1/E2/E3 回放 | 39 | [instrumentation_acceptance.json](reports/instrumentation_acceptance.json) |
| 仪表布局与滚动 | 74 | [instrumentation_layout.json](reports/instrumentation_layout.json) |
| 正负区域填充 | 11 | [signed_area_acceptance.json](reports/signed_area_acceptance.json) |
| 阶段与进度条对齐、实际拖动 | 24 | [timeline_alignment.json](reports/timeline_alignment.json) |

阶段对齐覆盖 E1/E2/E3、1920×1080 / 1600×900 / 1366×768 / 1024×768，以及普通和 Presentation 两种布局。拖动测试允许原生鼠标像素取整及 120 Hz 采样步长误差。

在准备好本地实验数据并启动服务后，可使用开发环境 Playwright 复测：

```powershell
npm install
npx playwright install chromium
npm run test:timeline
npm run test:instruments
npm run test:layout
npm run test:browser
```

也可设置 `BROWSER_EXECUTABLE_PATH` 使用本机已安装的 Chromium / Edge。

## 运行截图与演示

- [Analog Gauge](screenshots/13_Analog_Gauge.png)
- [Live Scope](screenshots/14_Live_Scope.png)
- [Mixed Instrument Mode](screenshots/15_Mixed_Instrument_Mode.png)
- [STALE 状态](screenshots/16_Stale_Gauge.png)
- [正负填充](screenshots/19_Signed_Area_Live_Scope.png)
- [阶段 / 进度对齐](screenshots/20_Aligned_Playback_Stages.png)
- [实际软件回放录像](presentation/Week6_Demo_Backup.mp4)

## 科学解释边界

正式 FR3 Actor 与实时 Harness 技能后端仍为 Pending Integration；原工程集成状态保持 PARTIAL。团队参考若没有完整关节轨迹，仅使用同源录像，不借用其他实验运动。E2 的接触阶段假阳性与几何失败真值分别展示。显示量程与颜色不改变实验判据。

第三方依赖及来源说明见 [NOTICE.md](NOTICE.md)。原始数据、模型及其许可由各来源独立管理。
