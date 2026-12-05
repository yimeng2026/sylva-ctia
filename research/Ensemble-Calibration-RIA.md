# Ensembling Does Not Beat the Best Single Model: Multi-Model Integration and Calibration for LLM-Based Research-Integrity Assessment (RIA) of RCTs

# 集成不敌最佳单模型：LLM 研究诚信评估（RIA）的多模型集成与校准

**作者**：（按作者要求留空）
**单位**：（按作者要求留空）
**状态**：**已收口/定稿**（集成线结论钉死，不再扩模型/变体）。研究原型配套方法学报告；主论文《混杂控制、可证伪、多模型评价 LLM-RIA》的**姊妹篇**（聚焦"集成/校准"这一被主论文遗留问题引出的新结果）。
**日期**：2026-12-04
**可复现性**：仅用 PubMed 公开题录/摘要与已缓存的多模型判定分数；纯本地计算，无新 API 调用、无个体患者数据。脚本 `ensemble.py`/`ensemble_weighted.py`，结果 `data/ensemble_result.json`。

---

## 结构化摘要

**背景**：多模型集成（ensembling）通常被认为能提升稳定性与判别力，是 LLM 应用的常见直觉。研究诚信评估（RIA）用于在证据综合中筛除"问题研究"；主论文已证：控制年份与期刊后，LLM 仅凭题录+摘要预测撤稿存在**期刊内 AUC≈0.70 的真信号**，但"结构化优于朴素直判"跨模型不稳。本文回答主论文遗留的两个问题：**(RQ-E1)** 把多个 LLM 的 RIA 判定**集成**，能否超过最强单模型的判别力？**(RQ-E2)** LLM 的绝对风险分是否可作概率使用（校准）？

**方法**：在**年份+期刊双重匹配集**的交集上（3 模型 gpt-5.4/claude-sonnet-4-6/gemini-3-pro-preview，n=225，正例 106；4 模型再加 qwen3.8-flash，n=67，正例 42），比较：(i) 各单模型；(ii) 集成策略 median / mean / **rank-average** / majority-vote；(iii) **判别力加权 rank**（权重 = 单模型 AUC^k，k=1,2,3,5）。指标为**期刊内分层 AUC**（剔除期刊身份混淆）；集成 vs 最佳单模型用**配对 bootstrap**（1000 次，按期刊重采样）给 Δ 的 95%CI 与 p。校准 = 各模型平均绝对分 vs 真实 prevalence。

**结果**：
- **(RQ-E1) 集成一律不敌最佳单模型。** 3 模型集内：gpt **0.778** > gemini 0.731 > claude 0.698；而 median 0.747、mean 0.753、rank 0.730、vote 0.677 **全部 ≤ gpt**。配对 bootstrap：rank 集成 −0.048（95%CI −0.068~−0.006，**p=0.022**）、median −0.031（**p=0.012**），即**等权集成显著劣于最强单模型**。判别力加权 rank 随权重集中单调逼近（k=1→5：0.729→0.738）但**始终 < 0.778**；置信加权 raw 0.761 亦 < gpt；**stacking（5 折 CV logistic）0.729，Δ −0.049（p=0.154）仍未超越，且学习系数把弱模型 claude 判为负权（−0.62）**——模型自身"学到"了少信弱模型。4 模型集（n=67）方向一致（集成 ≤ gpt）。
- **(RQ-E2) 绝对分系统性 overconfident。** 真实 prevalence=0.47，但各模型平均绝对分/100 为 gpt 0.68、claude 0.745、gemini 0.742（4 模型集 prevalence 0.63，平均 0.63–0.78）——**普遍高于真实比例**，故 `score>阈值` 不可当概率/独立判假。

**结论**：在 RIA 这类"模型质量参差、最强模型已近该特征集上限"的任务上，**朴素集成稀释了最强信号**；rank/vote 因变换损失信息更差；判别力加权只能逼近不能超越。可辩护的策略是**模型选择 + 百分位化 + 高先验子群预筛**，而非等权集成。本文以可证伪协议给出一个**反直觉但稳健的方法学边界结果**，并纠正"ensemble 总是更好"的默认假设。

**关键词**：研究诚信评估；多模型集成；校准；分层 AUC；可证伪；大语言模型；撤稿

---

## 1. 引言
集成学习（Dietterich 2000, *Ensemble Methods in Machine Learning*, ICML）通常在弱学习器方差大、能力相近时提升性能。LLM 辅助 RIA 实践中，"多模型投票/取中位"被当作稳健默认。但 RIA 场景有其特殊性：(a) 不同 LLM 判别力**参差**（主论文：结构化增益跨模型不稳）；(b) 输入被**严格去混淆**（剥离撤稿泄漏、年份、期刊身份）后，可用信号有限；(c) 最强模型可能已接近该特征集上限。此时集成是否仍有益，是**可证伪的经验问题**，而非公理。

- **RQ-E1**：集成能否提升 within-journal 判别力，超过最佳单模型？
- **RQ-E2**：LLM 绝对风险分是否校准、可否当概率？

## 2. 方法
**数据**：主论文构建的年份匹配集与期刊内匹配集的缓存判定分数；本文取"所有参与模型都有分数"的交集，保证集成与单模型在**同一批样本**上配对比较（公平）。
**指标**：期刊内分层 AUC（每个撤稿高发期刊为一层，仅同刊内比较被撤 vs 未撤，按层样本数加权），剔除期刊身份混淆。
**集成**：median、mean、rank-average（各模型分数先在本集合转百分位再平均，消除尺度差）、majority-vote（用 decision 字段多数票）；以及**判别力加权 rank**，权重 = 单模型 within-journal AUC 的 k 次幂（k=1,2,3,5），检验"给强模型更大话语权"能否翻盘。
**统计**：配对 bootstrap 1000 次（按期刊层重采样），报告集成 − 最佳单模型 AUC 差的 95%CI 与双侧 p。
**校准**：比较各模型平均绝对分（/100）与样本真实 prevalence。

## 3. 结果

### 3.1 集成一律不敌最佳单模型（3 模型，n=225）
| 策略 | within-journal AUC | Δ vs gpt(0.778) | 配对 bootstrap p |
|---|---|---|---|
| gpt-5.4（单） | **0.778** | — | — |
| gemini-3-pro（单） | 0.731 | −0.047 | — |
| claude-sonnet-4-6（单） | 0.698 | −0.080 | — |
| median 集成 | 0.747 | −0.031 | 0.012 |
| mean 集成 | 0.753 | −0.025 | — |
| rank-average 集成 | 0.730 | −0.048 | 0.022 |
| majority-vote 集成 | 0.677 | −0.101 | — |
| 加权 rank（k=1/2/3/5） | 0.729 / 0.731 / 0.734 / 0.738 | −0.049 … −0.040 | — |
| 置信加权 raw（w∝AUC−0.5） | 0.761 | −0.017 | — |
| **stacking（5 折 CV logistic）** | **0.729** | −0.049 | 0.154 |

→ 所有集成 ≤ 最佳单模型；等权集成**显著更差**；判别力加权随 k 单调逼近但**不超越**。

### 3.2 4 模型集方向一致（n=67，样本小）
gpt 0.888（小样本偏高）、claude 0.840、gemini 0.821、qwen 0.685；median 0.885、rank 0.841、vote 0.736——集成仍 ≤ 最佳单模型。

### 3.3 校准：绝对分 overconfident
| 集合 | 真实 prevalence | gpt | claude | gemini | qwen |
|---|---|---|---|---|---|
| 3 模型 n=225 | 0.47 | 0.68 | 0.745 | 0.742 | — |
| 4 模型 n=67 | 0.63 | 0.706 | 0.76 | 0.778 | 0.633 |

→ 各模型平均绝对分普遍高于 prevalence，**不可当概率**；应百分位化或按目标场景标定。

## 4. 讨论
1. **为何集成不敌单模型**：模型能力参差时，等权 median/mean 把最强模型的优势向"中庸"回归；rank 变换虽消除尺度差，却**抹平了最强模型在高分区的排序信息**；vote 用离散 decision 损失更多。加权 rank 随 k→∞ 趋近"只用 gpt"，故上界即最佳单模型——这解释了"逼近但不超越"。**stacking 的负权现象是同一机理的独立佐证**：当某模型相对最强模型无增量信息、仅注入噪声时，学习器最优解就是给它负权甚至弃用——即"学习集成"在内部退化为"模型选择"。
2. **可辩护策略**：与其集成，不如**模型选择**（用判别力最强的单模型）+ **rank/百分位化**（修 overconfidence、做相对排序）+ **高先验子群**（主论文：仅撤稿高发期刊 π≈25% 时预筛 PPV≈0.42）。
3. **与主论文一致**：主论文 RQ2"结构增益跨模型不稳"已暗示模型异质；本文进一步量化——异质使集成失效。两篇互证。
4. **元结论（方法学诚实）**：本文是一个**反直觉但稳健的边界结果**，纠正"ensemble 总是更好"的默认假设；它由同一套可证伪协议（配对 bootstrap + 分层 AUC）产生，非事后择优。

## 5. 局限（不粉饰）
- **不同基**：本文 within-journal AUC 在"3 模型可比交集 n=225"上算，与主论文全量 n=464 的 0.697 **不同基**（子集期刊/样本构成不同）；但集成 vs 单模型是**同一 n=225 上配对**，比较公平。
- **4 模型集 n=67 偏小**，gpt 0.888 为小样本偏高，仅作方向佐证。
- **仅 4 个模型、单一 RIA rubric 配置、单温度**；**已测 stacking（5 折 CV logistic）与置信加权**：stacking CV AUC=0.729（Δ vs gpt −0.049，p=0.154，未超越），学习系数把弱模型 claude 判为**负权 −0.62**（模型自身学到"少信弱模型"）；置信加权 raw 0.761 亦 < gpt。结论覆盖等权/加权/stacking；未测深度神经网络 stacking 与主动学习式模型路由。
- **撤稿≠全部 problematic**；prevalence 由抽样设计决定，非自然基率。
- qwen 用较快变体；gemini 缓存来自早期 id。

## 6. 结论
**在 RIA 上，多模型集成（median/mean/rank/vote/判别力加权/置信加权/stacking）均不能超过最强单模型，等权集成还显著更差；stacking 更把弱模型学成负权，退化为模型选择；且 LLM 绝对分 overconfident、不可当概率。** 正确做法是模型选择 + 百分位化 + 高先验子群预筛，而非集成。本文以可证伪协议给出一个反直觉、稳健、可复现的方法学边界结果。

## 7. 拟投 venue（仅标注目标，不含投稿计划/时间）
方法学主刊 *Research Synthesis Methods*；备选 *Systematic Reviews*、*JBI Evidence Synthesis*；ML 方法/评估方向 *PeerJ Computer Science*、*Research Integrity and Peer Review*。定位为"混杂控制 + 可证伪"系列的方法学续篇。

## 8. 声明
- **伦理**：仅公开书目元数据，无个体患者数据，按 ICMJE 无需 IRB。
- **数据可得性**：`ensemble.py`/`ensemble_weighted.py` 从缓存复现；`ensemble_result.json` 随附。
- **AI 使用披露**：LLM 为被测对象与脚本/草稿辅助；作者对结论与负结果负责。
- **利益冲突/资金**：（留待作者填写）。

## 9. 参考文献
1. Dietterich TG. Ensemble Methods in Machine Learning. *ICML*. 2000.（集成经典，待补页码/DOI 终稿核对）
2. Weibel S, et al. Identifying and managing problematic trials: a Research Integrity Assessment (RIA) tool for RCTs in evidence synthesis. *Res Synth Methods*. 2023;14(3):357–369. doi:10.1002/jrsm.1599.
3. 主论文：A Confound-Controlled, Falsifiable, Multi-Model Evaluation of LLM-Based RIA of RCTs（本生态 `paper/RIA-falsifiable-evaluation.md`，姊妹篇）。
4. Bordewijk EM, et al. Identification of problematic publications ... a scoping review. *J Clin Epidemiol*. 2021;136:189–202. doi:10.1016/j.jclinepi.2021.05.012.
