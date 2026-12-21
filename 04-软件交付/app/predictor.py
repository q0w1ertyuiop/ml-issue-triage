# -*- coding: utf-8 -*-
"""模型加载与预测封装。

加载 03-建模实验 阶段训练好的 final_model.joblib，
对外提供单条/批量 issue 标题分类预测（bug / feature / docs / performance / maintenance）。
"""
import os
import joblib

# 五类标签的中文含义与通俗解释，用于结果展示
LABEL_INFO = {
    "bug":         ("缺陷故障", "程序行为不符合预期，存在报错、崩溃、结果错误等问题"),
    "feature":     ("功能需求", "希望新增、改进或支持某种能力的请求（RFC / support / add）"),
    "docs":        ("文档问题", "文档、教程、注释、示例本身的缺失、错误或过时"),
    "performance": ("性能问题", "速度慢、内存占用高、资源泄漏等性能类反馈"),
    "maintenance": ("维护事务", "重构、CI/测试、代码清理、依赖升级等工程维护类工作"),
}


def _candidate_paths():
    """按优先级给出模型文件的候选位置，兼容开发目录与打包后的目录结构。"""
    here = os.path.dirname(os.path.abspath(__file__))
    return [
        # 开发环境：app/ -> 04-软件交付/ -> 03-建模实验/模型/final_model.joblib
        os.path.normpath(os.path.join(here, "..", "..", "03-建模实验", "模型", "final_model.joblib")),
        # 打包后：exe 同目录 model/final_model.joblib（PyInstaller --add-data 指定的位置）
        os.path.normpath(os.path.join(here, "model", "final_model.joblib")),
        os.path.normpath(os.path.join(os.getcwd(), "model", "final_model.joblib")),
    ]


class IssueClassifier(object):
    """issue 五分类器。懒加载模型，首次调用 predict 时才读盘。"""

    def __init__(self):
        self._bundle = None
        self.pipeline = None
        self.classes = None

    def _load(self):
        if self._bundle is not None:
            return
        last_err = None
        for path in _candidate_paths():
            if os.path.isfile(path):
                try:
                    self._bundle = joblib.load(path)
                    self.pipeline = self._bundle["pipeline"]
                    self.classes = list(self._bundle["classes"])
                    return
                except Exception as exc:  # noqa: BLE001
                    last_err = exc
        raise RuntimeError(
            "未能找到或加载模型文件 final_model.joblib。请确认模型文件位于程序目录的 model/ 下。"
            "原始错误：%s" % last_err
        )

    def predict(self, titles):
        """批量预测。

        参数: titles - 字符串列表（issue 标题）
        返回: list[dict]，每条包含
              label / label_cn / meaning / probs(各类型概率 dict) / confidence
        """
        self._load()
        titles = [t if isinstance(t, str) else str(t) for t in titles]
        proba_matrix = self.pipeline.predict_proba(titles)
        rows = []
        for i, title in enumerate(titles):
            probs = {cls: float(proba_matrix[i][j]) for j, cls in enumerate(self.pipeline.classes_)}
            label = max(probs, key=probs.get)
            cn, meaning = LABEL_INFO.get(label, (label, ""))
            rows.append({
                "title": title,
                "label": label,
                "label_cn": cn,
                "meaning": meaning,
                "confidence": probs[label],
                "probs": probs,
            })
        return rows


# 模块级单例，避免每次预测重复读盘
_CLASSIFIER = None


def get_classifier():
    global _CLASSIFIER
    if _CLASSIFIER is None:
        _CLASSIFIER = IssueClassifier()
    return _CLASSIFIER
