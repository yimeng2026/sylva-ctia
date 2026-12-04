# RIA 研究线（论文 + 可复现脚本）

本目录是 `sylva-ctia`（命脉 A：evidence-schema 审计脊柱的工程原型宿主）的**研究线载体**：把 CTIA 背后的方法学写成论文，并附纯本地、可复现的脚本与结果。

## 论文（两篇，互证）
1. **`RIA-falsifiable-evaluation.md`**（主论文）
   《混杂控制、可证伪、多模型评价 LLM-RIA》。核心：控制年份与期刊后，LLM 仅凭题录+摘要预测撤稿存在**期刊内 AUC≈0.70 的真信号**（元数据全塌至机会水平，gpt/gemini/claude/qwen 四模型确认）；但真实幅度约 0.70（非池化高估的 0.86–0.88），且真实低撤稿率下精确率仅 1–2% → 只能预筛、不可独立判定。三次自我证伪—纠正（年份、期刊、基率）。
2. **`Ensemble-Calibration-RIA.md`**（姊妹篇）
   《集成不敌最佳单模型》。核心：多模型集成（median/mean/rank/vote/判别力加权）**均不能超过最强单模型**，等权集成还显著更差（p≈0.01–0.02）；且 LLM 绝对分系统性 overconfident、不可当概率。策略应为模型选择 + 百分位化 + 高先验子群预筛。

## 可复现脚本（纯本地，读缓存，不烧 API）
- `ensemble.py`：within-journal 分层 AUC + median/mean/rank/vote 集成 + 配对 bootstrap + 校准。
- `ensemble_weighted.py`：判别力加权 rank（k=1,2,3,5）。
- `data/ensemble_result.json`：集成实验结果。

## 运行
```powershell
$env:PYTHONPATH="D:\sylva_tools\python_libs"   # numpy
python ensemble.py
python ensemble_weighted.py
```

## 诚实边界
- 集成比较在"3 模型可比交集 n=225"上做，与主论文全量 n=464 的 0.697 不同基；但集成 vs 单模型为同一 n=225 配对，公平。
- 4 模型集 n=67 偏小，仅作方向佐证。
- 撤稿≠全部 problematic；prevalence 由抽样设计决定，非自然基率。
- 两篇均为研究原型配套方法学报告；作者/单位/COI/资金留空待本人填。
