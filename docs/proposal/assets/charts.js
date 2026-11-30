(function () {
  var style = getComputedStyle(document.documentElement);
  var accent = style.getPropertyValue('--accent').trim();
  var accent2 = style.getPropertyValue('--accent2').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();

  var axisLabel = { color: muted, fontSize: 12, fontFamily: 'WorkSans, Microsoft YaHei, sans-serif' };
  var baseText = { color: ink, fontFamily: 'WorkSans, Microsoft YaHei, sans-serif' };

  // ---------- 图 1：各仓库五类 issue 数量（堆叠） ----------
  var el1 = document.getElementById('chart-types');
  if (el1) {
    var c1 = echarts.init(el1, null, { renderer: 'svg' });
    c1.setOption({
      animation: false,
      color: [accent, accent2, muted, accent + 'aa', accent2 + '88'],
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, appendToBody: true },
      legend: { bottom: 0, textStyle: { color: muted, fontSize: 12 }, itemGap: 18 },
      grid: { left: 8, right: 16, top: 24, bottom: 56, containLabel: true },
      xAxis: {
        type: 'category',
        data: ['pandas', 'scikit-learn', 'matplotlib'],
        axisLine: { lineStyle: { color: rule } },
        axisTick: { show: false },
        axisLabel: axisLabel
      },
      yAxis: {
        type: 'value',
        name: 'issue 条数',
        nameTextStyle: { color: muted, fontSize: 11 },
        axisLabel: axisLabel,
        splitLine: { lineStyle: { color: rule, type: 'dashed' } }
      },
      series: [
        { name: '缺陷 bug', type: 'bar', stack: 'total', barWidth: '46%', data: [486, 325, 79] },
        { name: '功能 feature', type: 'bar', stack: 'total', data: [132, 174, 126] },
        { name: '文档 docs', type: 'bar', stack: 'total', data: [148, 132, 125] },
        { name: '维护 maintenance', type: 'bar', stack: 'total', data: [67, 66, 128] },
        { name: '性能 performance', type: 'bar', stack: 'total', data: [41, 17, 9] }
      ]
    });
    window.addEventListener('resize', function () { c1.resize(); });
  }

  // ---------- 图 2：各仓库标签覆盖率 ----------
  var el2 = document.getElementById('chart-coverage');
  if (el2) {
    var c2 = echarts.init(el2, null, { renderer: 'svg' });
    c2.setOption({
      animation: false,
      tooltip: {
        trigger: 'axis', axisPointer: { type: 'shadow' }, appendToBody: true,
        formatter: function (p) { return p[0].name + '：' + p[0].value + '%'; }
      },
      grid: { left: 8, right: 48, top: 12, bottom: 8, containLabel: true },
      xAxis: {
        type: 'value', max: 100,
        axisLabel: { color: muted, fontSize: 11, formatter: '{value}%' },
        splitLine: { lineStyle: { color: rule, type: 'dashed' } }
      },
      yAxis: {
        type: 'category',
        data: ['matplotlib', 'scikit-learn', 'pandas'],
        axisLine: { lineStyle: { color: rule } },
        axisTick: { show: false },
        axisLabel: axisLabel
      },
      series: [{
        type: 'bar',
        barWidth: '48%',
        data: [
          { value: 46.7, itemStyle: { color: accent + '99' } },
          { value: 71.4, itemStyle: { color: accent + 'cc' } },
          { value: 87.4, itemStyle: { color: accent } }
        ],
        label: { show: true, position: 'right', formatter: '{c}%', color: ink, fontSize: 12 }
      }]
    });
    window.addEventListener('resize', function () { c2.resize(); });
  }

  // ---------- 图 3：预实验 macro-F1 对比 ----------
  var el3 = document.getElementById('chart-prelim');
  if (el3) {
    var c3 = echarts.init(el3, null, { renderer: 'svg' });
    c3.setOption({
      animation: false,
      color: [muted, accent2, accent],
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, appendToBody: true, valueFormatter: function (v) { return Number(v).toFixed(3); } },
      legend: { bottom: 0, textStyle: { color: muted, fontSize: 12 }, itemGap: 22 },
      grid: { left: 8, right: 16, top: 24, bottom: 62, containLabel: true },
      xAxis: {
        type: 'category',
        data: ['时间划分\n2026前→2026后', '跨仓库\n留出 matplotlib', '跨仓库\n留出 scikit-learn'],
        axisLine: { lineStyle: { color: rule } },
        axisTick: { show: false },
        axisLabel: { color: muted, fontSize: 11.5, lineHeight: 16, interval: 0 }
      },
      yAxis: {
        type: 'value', max: 0.8, name: '宏平均 F1',
        nameTextStyle: { color: muted, fontSize: 11 },
        axisLabel: { color: muted, fontSize: 11 },
        splitLine: { lineStyle: { color: rule, type: 'dashed' } }
      },
      series: [
        { name: '多数类基线', type: 'bar', barGap: '12%', data: [0.130, 0.058, 0.125] },
        { name: '词袋 + 逻辑回归', type: 'bar', data: [0.697, 0.583, 0.533] },
        { name: '词袋 + 线性 SVM', type: 'bar', data: [0.722, 0.614, 0.582] }
      ]
    });
    window.addEventListener('resize', function () { c3.resize(); });
  }
})();
