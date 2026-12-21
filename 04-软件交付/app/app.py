# -*- coding: utf-8 -*-
"""开源社区 Issue 智能分诊系统 —— Windows 桌面应用主程序（Tkinter 版）。

功能：
1. 数据获取与导入：手动录入 issue 标题 / 导入本地 CSV 文件 / 从 GitHub API 在线读取 issue
2. 模型运行与结果展示：调用 TF-IDF + LogisticRegression 五分类模型，展示预测类别与含义
3. 数据可视化：类别分布柱状图、置信度对比图（matplotlib 内嵌 Tkinter）
4. 扩展功能：批量导出预测结果 CSV、从 GitHub API 在线获取 issue
"""
import os
import sys
import csv
import json
import urllib.request
import urllib.parse
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from predictor import get_classifier, LABEL_INFO

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

CLASS_ORDER = ["bug", "feature", "docs", "performance", "maintenance"]
CLASS_COLORS = {
    "bug": "#d62728", "feature": "#1f77b4", "docs": "#2ca02c",
    "performance": "#ff7f0e", "maintenance": "#9467bd",
}
VERSION = "1.0"


def resource_dir():
    """返回资源根目录：打包后为 exe 所在目录，开发时为脚本目录。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


class TriageApp(tk.Tk):
    def __init__(self):
        tk.Tk.__init__(self)
        self.title("开源社区 Issue 智能分诊系统 v%s" % VERSION)
        self.geometry("1100x720")
        self.results = []
        self._build_ui()

    # ---------------- UI ----------------
    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True)
        tab1 = ttk.Frame(nb)
        tab2 = ttk.Frame(nb)
        tab3 = ttk.Frame(nb)
        nb.add(tab1, text="① 智能分诊")
        nb.add(tab2, text="② 批量导入")
        nb.add(tab3, text="③ 数据可视化")
        self.nb = nb

        # ---- Tab1：手动录入单条 ----
        ttk.Label(tab1, text="请输入一条 issue 标题（例如：\"Crash in concat when passing None\"）：").pack(anchor="w", padx=10, pady=(10, 4))
        row = ttk.Frame(tab1)
        row.pack(fill="x", padx=10)
        self.title_var = tk.StringVar()
        entry = ttk.Entry(row, textvariable=self.title_var, font=("Microsoft YaHei", 11))
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<Return>", lambda e: self.on_predict_single())
        ttk.Button(row, text="开始分诊", command=self.on_predict_single).pack(side="left", padx=6)

        ttk.Label(tab1, text="预测结果：").pack(anchor="w", padx=10, pady=(10, 2))
        self.result_text = tk.Text(tab1, height=12, font=("Consolas", 10))
        self.result_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        ttk.Label(tab1, foreground="gray",
                  text="提示：也可使用「② 批量导入」一次预测多条；支持本地 CSV 与 GitHub 在线读取。").pack(anchor="w", padx=10)

        # ---- Tab2：批量导入 ----
        f1 = ttk.LabelFrame(tab2, text="① 本地 CSV 文件")
        f1.pack(fill="x", padx=10, pady=8)
        self.csv_var = tk.StringVar()
        ttk.Entry(f1, textvariable=self.csv_var).pack(side="left", fill="x", expand=True, padx=5, pady=5)
        ttk.Button(f1, text="浏览…", command=self.on_browse_csv).pack(side="left", padx=3)
        ttk.Button(f1, text="导入并预测", command=self.on_import_csv).pack(side="left", padx=3)

        f2 = ttk.LabelFrame(tab2, text="② GitHub 在线读取（公开 API，无需密钥）")
        f2.pack(fill="x", padx=10, pady=4)
        self.repo_var = tk.StringVar(value="pandas-dev/pandas")
        ttk.Entry(f2, textvariable=self.repo_var).pack(side="left", fill="x", expand=True, padx=5, pady=5)
        ttk.Button(f2, text="获取最新 open issues 并预测", command=self.on_fetch_github).pack(side="left", padx=3)

        cols = ("idx", "repo", "number", "title", "label", "conf")
        self.table = ttk.Treeview(tab2, columns=cols, show="headings")
        for c, w, t in zip(cols, [40, 160, 70, 420, 150, 80],
                           ["#", "仓库", "编号", "issue 标题", "预测类别", "置信度"]):
            self.table.heading(c, text=t)
            self.table.column(c, width=w, anchor="w")
        self.table.pack(fill="both", expand=True, padx=10, pady=6)

        bar = ttk.Frame(tab2)
        bar.pack(fill="x", padx=10, pady=(0, 8))
        ttk.Label(bar, text="导出结果（扩展功能）：").pack(side="left")
        ttk.Button(bar, text="将当前预测结果导出为 CSV…", command=self.on_export).pack(side="left", padx=6)

        # ---- Tab3：可视化 ----
        self.fig = matplotlib.figure.Figure(figsize=(9, 4))
        self.chart = FigureCanvasTkAgg(self.fig, master=tab3)
        self.chart.get_tk_widget().pack(fill="both", expand=True)
        toolbar = NavigationToolbar2Tk(self.chart, tab3)
        toolbar.update()
        ttk.Label(tab3, foreground="gray",
                  text="图1：本次批量预测各类别的数量分布（纵轴=issue 条数）；"
                       "图2：每条样本预测置信度（横轴=样本序号，纵轴=概率 0~1）。").pack(anchor="w", padx=10, pady=4)

        self.status_var = tk.StringVar(value="就绪。模型：TF-IDF(1~2) + LogisticRegression（来源：03-建模实验）")
        ttk.Label(self, textvariable=self.status_var, relief="sunken").pack(fill="x", side="bottom")

    # ---------------- 数据导入 ----------------
    def on_browse_csv(self):
        path = filedialog.askopenfilename(title="选择 CSV 文件", initialdir=resource_dir(),
                                          filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")])
        if path:
            self.csv_var.set(path)

    def on_import_csv(self):
        path = self.csv_var.get().strip()
        if not path:
            messagebox.showwarning("缺少文件", "请先选择一个 CSV 文件。")
            return
        if not os.path.isfile(path):
            messagebox.showerror("读取失败", "文件不存在或无法访问：\n%s" % path)
            return
        try:
            rows = []
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if reader.fieldnames is None or "title" not in reader.fieldnames:
                    messagebox.showerror("缺少必要信息",
                                         "CSV 中缺少必要的 title 列（issue 标题），无法进行分诊。\n"
                                         "实际检测到的列：%s" % ", ".join(reader.fieldnames or []))
                    return
                for r in reader:
                    if (r.get("title") or "").strip():
                        rows.append(r)
        except Exception as exc:
            messagebox.showerror("文件格式有误",
                                 "CSV 读取失败：%s\n请检查文件编码（建议 UTF-8）与分隔符。" % exc)
            return
        titles = [(r.get("title") or "").strip() for r in rows]
        repos = [r.get("repo", "") or "" for r in rows]
        numbers = [r.get("number", "") or "" for r in rows]
        if not titles:
            messagebox.showinfo("无数据", "CSV 中没有可用的 issue 标题。")
            return
        self._run_predict(titles, repos, numbers)

    def on_fetch_github(self):
        repo = self.repo_var.get().strip()
        if not repo or "/" not in repo:
            messagebox.showwarning("输入有误", "请输入形如 owner/repo 的仓库名，例如 pandas-dev/pandas。")
            return
        try:
            url = "https://api.github.com/repos/%s/issues?state=open&per_page=20" % urllib.parse.quote(repo)
            req = urllib.request.Request(url, headers={
                "User-Agent": "issue-triage-app", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            messagebox.showerror("在线获取失败",
                                 "无法从 GitHub 获取 issue：%s\n"
                                 "可能是仓库名错误、网络不通或触发接口限流（未认证 60 次/小时）。" % exc)
            return
        titles, repos, numbers = [], [], []
        for item in data:
            if "pull_request" in item:
                continue  # 只取 issue，跳过 PR
            titles.append(item.get("title", "") or "")
            repos.append(repo)
            numbers.append(item.get("number", ""))
        if not titles:
            messagebox.showinfo("无数据", "该仓库当前没有可读取的 open issue。")
            return
        self._run_predict(titles, repos, numbers)

    # ---------------- 预测 ----------------
    def on_predict_single(self):
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning("缺少输入", "请先输入 issue 标题。")
            return
        try:
            rows = get_classifier().predict([title])
        except Exception as exc:
            messagebox.showerror("模型运行失败", str(exc))
            return
        r = rows[0]
        info = (
            "输入标题：%s\n"
            "────────────────────────────\n"
            "预测类别：【%s %s】\n"
            "含义：%s\n"
            "置信度：%.1f%%\n"
            "────────────────────────────\n"
            "各类别得分（概率）：\n" % (title, r["label"], r["label_cn"], r["meaning"], r["confidence"] * 100)
        )
        for cls in CLASS_ORDER:
            info += "  %-12s %.2f\n" % (cls, r["probs"].get(cls, 0.0))
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", info)
        self.results = rows
        self.nb.select(2)
        self._draw_charts()

    def _run_predict(self, titles, repos, numbers):
        try:
            rows = get_classifier().predict(titles)
        except Exception as exc:
            messagebox.showerror("模型运行失败", str(exc))
            return
        self.results = []
        for i, r in enumerate(rows):
            r["repo"] = repos[i] if i < len(repos) else ""
            r["number"] = numbers[i] if i < len(numbers) else ""
            self.results.append(r)
        # 填表格
        for item in self.table.get_children():
            self.table.delete(item)
        for i, r in enumerate(rows):
            self.table.insert("", "end", values=(
                i + 1, r.get("repo", ""), r.get("number", ""), r["title"],
                "%s %s" % (r["label"], r["label_cn"]), "%.1f%%" % (r["confidence"] * 100)))
        self.status_var.set("完成 %d 条预测。" % len(rows))
        self.nb.select(2)
        self._draw_charts()

    # ---------------- 可视化 ----------------
    def _draw_charts(self):
        self.fig.clear()
        if not self.results:
            self.chart.draw()
            return
        ax1 = self.fig.add_subplot(121)
        counts = {cls: 0 for cls in CLASS_ORDER}
        for r in self.results:
            counts[r["label"]] += 1
        labels = ["%s\n%s" % (cls, LABEL_INFO[cls][0]) for cls in CLASS_ORDER]
        values = [counts[cls] for cls in CLASS_ORDER]
        colors = [CLASS_COLORS[cls] for cls in CLASS_ORDER]
        bars = ax1.bar(labels, values, color=colors)
        ax1.set_title("图1 预测类别分布（n=%d）" % len(self.results))
        ax1.set_ylabel("issue 条数")
        ax1.set_ylim(0, max(values) + 2)
        for b, v in zip(bars, values):
            ax1.text(b.get_x() + b.get_width() / 2, v + 0.05, str(v), ha="center")

        ax2 = self.fig.add_subplot(122)
        confs = [r["confidence"] for r in self.results]
        xs = list(range(1, len(confs) + 1))
        ax2.plot(xs, confs, marker="o", color="#1f77b4")
        ax2.set_title("图2 各样本预测置信度")
        ax2.set_xlabel("样本序号")
        ax2.set_ylabel("置信度（概率，0~1）")
        ax2.set_ylim(0, 1.05)
        ax2.grid(alpha=0.3)
        self.fig.tight_layout()
        self.chart.draw()

    # ---------------- 扩展功能：导出 ----------------
    def on_export(self):
        if not self.results:
            messagebox.showinfo("暂无结果", "请先进行一次分诊或批量导入预测。")
            return
        path = filedialog.asksaveasfilename(title="导出预测结果", defaultextension=".csv",
                                            initialfile="triage_results.csv", filetypes=[("CSV 文件", "*.csv")])
        if not path:
            return
        try:
            fields = ["repo", "number", "title", "predicted", "predicted_cn", "confidence",
                      "bug", "feature", "docs", "performance", "maintenance"]
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                for r in self.results:
                    writer.writerow({
                        "repo": r.get("repo", ""),
                        "number": r.get("number", ""),
                        "title": r["title"],
                        "predicted": r["label"],
                        "predicted_cn": r["label_cn"],
                        "confidence": round(r["confidence"], 4),
                        "bug": round(r["probs"]["bug"], 4),
                        "feature": round(r["probs"]["feature"], 4),
                        "docs": round(r["probs"]["docs"], 4),
                        "performance": round(r["probs"]["performance"], 4),
                        "maintenance": round(r["probs"]["maintenance"], 4),
                    })
        except Exception as exc:
            messagebox.showerror("导出失败", str(exc))
            return
        messagebox.showinfo("导出成功", "已保存到：\n%s" % path)


def main():
    app = TriageApp()
    app.mainloop()


if __name__ == "__main__":
    main()
