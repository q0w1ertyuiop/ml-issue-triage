# 04-软件交付

本目录是《机器学习实战》实践指南四的交付物：把前三阶段训练好的模型封装成 **Windows 桌面应用 + Windows 安装程序**。

## 一、交付物清单

| 文件 / 目录 | 说明 |
| --- | --- |
| `app/app.py` | 桌面应用主程序（Tkinter GUI，无需安装 Python 即可运行） |
| `app/predictor.py` | 模型加载与预测封装 |
| `样例/sample_issues.csv` | 用户手册用的输入样例（20 条 issue 标题） |
| `dist/IssueTriage/` | 从源码构建出的**可执行程序目录（非单文件）** |
| `dist/IssueTriage/IssueTriage.exe` | 应用主程序入口 |
| `installer.iss` | Inno Setup 安装程序脚本 |
| `IssueTriageSetup.exe` | **最终 Windows 安装程序（20.9 MB，<100MB）** |

## 二、软件功能（对照指南四验收要求）

1. **数据获取与导入（≥2 种）**
   - 手动录入：在「① 智能分诊」页输入单条 issue 标题。
   - 导入本地 CSV：在「② 批量导入」页选择含 `title` 列的 CSV 文件（缺列/格式错/文件不存在均有明确弹窗提示）。
   - 在线获取：调用 GitHub 公开 API（`api.github.com/repos/{owner}/{repo}/issues`）拉取指定仓库最新 open issues 并分诊。
2. **模型运行与结果展示**
   - 调用 `03-建模实验/模型/final_model.joblib`（TF-IDF(1~2) + LogisticRegression）。
   - 展示预测类别（bug / feature / docs / performance / maintenance）、中文含义、置信度与各类别概率。
3. **数据可视化（≥2 项）**
   - 图1：本次预测**类别分布柱状图**（纵轴=issue 条数）。
   - 图2：**各样本预测置信度折线图**（横轴=样本序号，纵轴=概率 0~1）。
4. **扩展功能**
   - 一键导出批量预测结果为 CSV（含每条各类别概率）。
   - GitHub 在线实时分诊。

## 三、从源代码到安装程序的完整打包流程

> 环境：Windows 10/11 x64，Python 3.7.4（与建模阶段一致）。为避免 Anaconda 自带 MKL 导致产物体积超过 100MB，打包使用独立 venv（PyPI 版 numpy，OpenBLAS）。

### 步骤 1：准备独立打包环境（无 MKL）

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install numpy==1.16.5 pandas==0.25.1 scikit-learn==0.21.3 matplotlib==3.1.1 joblib==0.13.2 pyinstaller
```

### 步骤 2：从源代码构建可执行程序（PyInstaller，目录模式 = 非单文件）

```powershell
cd 04-软件交付
..\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name "IssueTriage" `
  --add-data "..\03-建模实验\模型\final_model.joblib;model" `
  --exclude-module scipy --exclude-module pandas --exclude-module IPython --exclude-module sphinx `
  app\app.py
```

参数说明：
- `--windowed`：GUI 程序，不弹控制台黑窗。
- `--name IssueTriage`：产物目录名。
- `--add-data "...final_model.joblib;model"`：把训练好的模型随程序一起打包（分号是 Windows 的目录分隔符）。
- `--exclude-module scipy/pandas/...`：本应用只用 Tkinter + matplotlib + sklearn，排除这些无关重包，把产物体积从 1GB+ 压到 **72.7MB**。
- **目录模式（默认）**：生成 `dist/IssueTriage/` 文件夹 + `IssueTriage.exe` + 依赖 DLL，**不是单文件 exe**，符合指南「不能打包成单文件」的要求。

构建产物：`04-软件交付/dist/IssueTriage/`（约 72.7MB，含 `IssueTriage.exe`、`model/final_model.joblib`、各运行库 DLL）。

### 步骤 3：把样例文件放进运行目录

```powershell
copy /Y "样例\sample_issues.csv" "dist\IssueTriage\sample_issues.csv"
```

### 步骤 4：用 Inno Setup 制作安装向导

安装 [Inno Setup 6](https://jrsoftware.org/isinfo.php) 后，编写 `installer.iss`（已随仓库提供），关键配置：

- `DisableDirPage=no` → **允许用户选择安装位置**。
- `[Tasks] Name: "desktopicon"` + `Flags: checkedonce` → **安装向导中允许用户决定是否创建桌面快捷方式**（默认勾选，可取消）。
- `PrivilegesRequired=lowest` → 普通用户权限即可安装。
- `Compression=lzma2/ultra` + `SolidCompression=yes` → 极限压缩，控制安装包体积。

编译命令：

```powershell
"C:\Program Files (x86)\Inno Setup 6\iscc.exe" installer.iss
```

或在开始菜单打开 **Compiled (ISCC)** 图形界面打开 `installer.iss` 点 Build。

产物：`04-软件交付/installer_output/IssueTriageSetup.exe`（**20.9 MB < 100MB**，满足要求）。

### 步骤 5：验证

1. 双击 `IssueTriageSetup.exe` → 应弹出安装向导。
2. 向导中「Select Destination Location」步骤可改安装路径。
3. 「Select Additional Tasks」步骤可勾选/取消「Create a desktop icon」。
4. 安装完成后从开始菜单或桌面快捷方式启动应用，验证「手动录入 / CSV 导入 / GitHub 在线」三种方式都能出结果、两张图能正常绘制。

## 四、复现/二次开发

```powershell
# 不打包，直接用源码运行（需 Python 3.7 + scikit-learn/matplotlib）
cd 04-软件交付\app
python app.py
```
