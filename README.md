# 开源社区 Issue 智能分诊（Open-Source Issue Triage）

* 仓库地址：<https://github.com/q0w1ertyuiop/ml-issue-triage>
* 作者：王正（2415070120）
* 课程：《机器学习实战》项目实践

## 项目简介

给定开源仓库中用户提交的 issue 标题，自动判断它属于哪一类问题：

- **bug**（缺陷故障）· **feature**（功能需求）· **docs**（文档问题）· **performance**（性能问题）· **maintenance**（维护事务）

并研究该分类器能否跨仓库、跨平台（Stack Overflow）迁移。已完成从数据采集 → 数据集构建 → 建模 → **Windows 桌面应用打包交付** 的完整闭环。

## 仓库目录（按实践指南四要求整理）

```
ml-issue-triage/
├── README.md                     本文件
├── 项目报告.docx                  最终项目报告（指南四）
├── requirements.txt
├── 01-选题与采集/                  实践指南一
│   ├── README.md
│   ├── 开题报告_开源社区Issue智能分诊.docx
│   ├── 代码/                      采集脚本（GitHub / Stack Overflow / Hacker News）
│   └── 数据/raw/                  原始 JSONL
├── 02-数据集构建/                  实践指南二
│   ├── README.md
│   ├── 代码/                      清洗、EDA、候选集、最终切分
│   └── processed/final/{train,val,test}.csv
├── 03-建模实验/                    实践指南三
│   ├── README.md
│   ├── 代码/06_modeling.py
│   ├── 模型/final_model.joblib     入选模型（被应用调用）
│   └── 报告/
└── 04-软件交付/                    实践指南四
    ├── README.md                  从源码到安装程序的完整打包流程
    ├── app/                       桌面应用源码（Tkinter）
    ├── 样例/sample_issues.csv     用户手册输入样例
    ├── dist/IssueTriage/          构建出的可执行程序目录（非单文件）
    ├── installer.iss              Inno Setup 脚本
    └── IssueTriageSetup.exe       最终 Windows 安装程序（20.9 MB）
```

## 快速使用

1. 直接运行安装程序：双击 `04-软件交付/IssueTriageSetup.exe`，按向导选择安装位置与是否创建桌面快捷方式，安装后从开始菜单启动「开源社区Issue智能分诊系统」。
2. 也可用源码运行：`cd 04-软件交付\app && python app.py`（需 Python 3.7 + scikit-learn / matplotlib）。

## 各阶段成果速览

| 阶段 | 关键产出 | 指标 |
| --- | --- | --- |
| 01 选题与采集 | 3000 issue + 1466 SO 提问 + 770 HN story | 五类覆盖率 68.5% |
| 02 数据集构建 | 时间切分 train/val/test | 正文模板化，弃用，仅用标题 |
| 03 建模实验 | TF-IDF + LogisticRegression | test Acc=0.2131，Macro-F1=0.1964 |
| 04 软件交付 | Tkinter 桌面应用 + Inno Setup 安装程序 | 安装包 20.9MB < 100MB |

详见各阶段 README 与根目录的 `项目报告.docx`。
