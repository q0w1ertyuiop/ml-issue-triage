# 03-建模实验（实践指南三）

在阶段二最终数据集（`../02-数据集构建/processed/final/{train,val,test}.csv`）上完成模型训练、比较、改进与最终测试。

## 目录内容
- `代码/06_modeling.py` —— 建模主脚本（9 个步骤一次跑完：特征工程、基线、6 种方法比较、调参、稳定性检验、最终测试）。
- `模型/final_model.joblib` —— **入选模型**（TF-IDF(1~2) + LogisticRegression(C=0.3, class_weight=balanced)），被阶段四的桌面应用直接调用。
- `报告/all_results.csv` —— 全部实验结果汇总。
- `报告/predictions_val.csv` —— 验证集逐样本预测。
- `报告/step5_case_analysis.csv` —— 代表性案例。
- `报告/step7_stability.csv` —— 稳定性检验。
- `报告/step8_class_report.csv` —— 最终测试逐类报告。
- `报告/建模实验报告_开源Issue智能分诊.docx` —— 阶段报告。

## 复现
```powershell
pip install -r ../requirements.txt
python 代码\06_modeling.py
```

## 最终结果
- 任务：issue 五分类（bug / feature / docs / performance / maintenance）。
- 输入：issue 标题 → TF-IDF(1~2)。
- 参照：多数类基线 Acc=0.3182 / Macro-F1=0.0966。
- **入选模型：LogisticRegression(C=0.3, class_weight=balanced)**。
- 预留 test 集最终测试：**Accuracy = 0.2131，Macro-F1 = 0.1964**。

## 局限与说明
本数据集正文为模板化占位文本，模型主要依赖标题，绝对准确率仅略高于随机猜测（20%）。后续改进方向：恢复完整正文、引入结构化特征（实验证明可把 Macro-F1 提升至 0.23）、在真实 issue 上重训。详见阶段报告。
