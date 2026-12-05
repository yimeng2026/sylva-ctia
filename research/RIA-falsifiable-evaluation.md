# A Confound-Controlled, Falsifiable, Multi-Model Evaluation of LLM-Based Research-Integrity Assessment (RIA) of Randomized Controlled Trials

## 大语言模型辅助研究诚信评估（RIA）的混杂控制、可证伪与多模型评价

**作者**：（按作者要求留空）
**单位**：（按作者要求留空）
**状态**：研究原型配套方法学报告。含多项负结果与连续自我证伪—纠正（年份、期刊、基率、全文 CARMA、外部源、编排校准、跨方法融合）。
**日期**：2026-12-03
**可复现性**：仅用 PubMed 公开题录/摘要，无个体患者数据；脚本与数据见 `pilot/`。

---

## 结构化摘要

**背景**：研究诚信评估（Research Integrity Assessment, RIA）用于在证据综合中筛除“问题研究”。现有 RIA/INSPECT-SR 工具以人工为主、验证不足，领域综述呼吁“自动化工具与常规验证”。LLM 能否仅凭题录+摘要做出**可证伪、跨模型稳健、且非数据集假象**的诚信判定，尚无定论。

**方法**：构建两版 PubMed 金标集：(i) 池化集（300 撤稿 + 300 未撤稿 RCT）；(ii) **年份匹配集**（2022–2023 内正负同年配对，n=427）。两臂零样本判定器（六域 RIA rubric vs 朴素直判），输入**剥离一切撤稿泄漏**。评价采用：匹配随机零模型、配对 bootstrap、Benjamini–Hochberg、整数 KILL；并加入**非-LLM 元数据基线**（作者数、摘要长度、词数、年份）。关键：用**分层（同年内）AUC** 剔除年份混淆。

**结果**：(1) **池化集被年份与期刊双重混淆**：元数据基线（含年份）AUC 高达 0.95–0.98；且撤稿阳性高度集中于少数大规模撤稿期刊（Comput Math Methods Med、Biomed Res Int、Contrast Media Mol Imaging、Dis Markers 等），与阴性期刊几乎不相交（仅 1 个重叠）。(2) **年份匹配 + 同年内分层 AUC**：元数据特征塌至 0.44–0.475（p>0.8），LLM RIA 仍 0.863。(3) **进一步期刊内分层**（同一撤稿高发期刊内比较被撤 vs 未被撤，n=464）：元数据特征全塌（0.38–0.53，p>0.15），**LLM RIA 降至 0.697（95%CI 0.649–0.746，vs 期刊内随机 p=0.0003）但依然稳健**；朴素直判 0.587。(4) **跨模型**：期刊内 RIA 真信号在 gpt-5.4（0.697）、gemini-3-pro（0.718）、claude-sonnet-4-6（0.688）、qwen3.8-flash（0.674）四模型均显著（p≤0.001），元数据无信号；在**独立新选的 6 刊**上重跑四模型，RQ1 仍全部显著（0.599–0.680，p<0.05），但“结构优于裸判”仅 gpt-5.4/gemini 显著，claude/qwen 不显著——RQ2 跨模型与跨数据子集皆不稳。(5) **真实基率下的精确率**：在召回 0.8 时 FPR≈0.37，按 ROC 换算 PPV——撤稿率 π=0.5%/1%/5%/10%/25% 时 PPV 仅约 1.1%/2.1%/10%/19%/42%；π=1% 下每检出 1 个真问题研究约伴随 ~46 个假阳性。(6) **预筛为均匀 2× 弱富集、PPV 对阈值不敏感**，仅在**高先验子群**（如撤稿高发期刊，π≈25%→PPV≈42%）实用；11 刊 n=781 扩样复现主结果（期刊内 RIA 0.674，CI 0.634–0.714；RQ2 +0.108）。(7) **连续自证伪**：全文级 CARMA 统计 flag 无判别力（撤稿 38% vs 正常 50%）；CrossRef 对历史批量撤稿 agreement=0%（仅宜监控新撤稿）；多模型在线编排绝对分校准偏（正常试验亦判 82–87），判别力只在相对排序。(8) **跨方法融合**：与确定性法证（GRIM，经 877 行 100% 人工核对）置于同一可证伪框架——GRIM 期刊内分层 AUC 0.649 与 LLM-RIA 0.607 相当且两者几乎独立（Spearman ρ=0.18）；融合显著优于 RIA 单独（置换 p=0.013），但相对最佳单信号 ΔAUC=+0.001，95%CI [−0.064,+0.060]，残差覆盖 62.9% 低于基率 71.3% ⇒ **互补不成立（NO-ADDITIONAL-SIGNAL）**。

**结论**：控制年份与期刊后，LLM 仅凭题录+摘要仍能**稳健地高于随机预测撤稿（期刊内 AUC≈0.70）**，且该信号**不可被元数据/年份/期刊解释**——即检测的是试验级文本诚信信号；但真实幅度约 0.70，而非池化高估的 0.86–0.88。“结构化 rubric 优于朴素直判”单模型成立但**跨模型不稳**。本文贡献：把**可证伪协议 + 年份/期刊双重混杂控制**引入 RIA 自动化，并示范多次“被自己协议抓出的高估—纠正”（年份、期刊、基率、全文 CARMA、外部源、编排校准、跨方法融合）。

**关键词**：研究诚信评估；循证医学；大语言模型；可证伪；混杂控制；分层 AUC；撤稿

---

## 1. 引言
（同前版，略作压缩）系统综述/荟萃分析是临床指南与创新药、器械审评的证据基础；纳入“问题研究”会污染结论。Weibel 等提出 RIA 工具（六域），但为人工、未经充分验证；Bordewijk 等范围综述指出方法“原始、耗人力，需自动化与常规验证”。INSPECT-AI（Markovic 等，ISWC 2026）以人在环 LLM + 溯源知识图谱（RIPE-O/RIPE-KG）辅助 INSPECT-SR 评估，但其评估为**可用性试点**，未报告判别力指标。TrialMind（*npj Digital Medicine* 2025）自动化检索/筛选/抽取。总体缺口：**缺少可证伪统计验证与混杂控制**。

本研究回答：
- **RQ1（真信号）**：LLM 的 RIA 判定能否在**控制年份混淆后**仍以高于随机的判别力预测撤稿？
- **RQ2（结构增量）**：六域结构化 rubric 是否优于朴素直判？是否跨模型稳健？
- **RQ3（非假象）**：LLM 信号是否可被简单元数据（含年份）替代？

---

## 2. 方法

### 2.1 两版金标
- **池化集**：`retracted publication[pt] AND randomized controlled trial[pt]`（300）与 `randomized controlled trial[pt] NOT retracted publication[pt]`（300）。
- **年份匹配集**：将正负都限定 `2022[dp]`/`2023[dp]` 分别抓取，得到同年可配对样本（n=427）。
- **期刊内匹配集**：对 5 个撤稿高发期刊（Comput Math Methods Med、Biomed Res Int、Contrast Media Mol Imaging、Dis Markers、Int Wound J），在**同一期刊内**分别抓取 `retracted publication[pt] AND randomized controlled trial[pt]` 与未撤稿 RCT，得期刊内可配对样本（n=464）。
- 元数据经 esummary/efetch 获取；**作者数正则修正**为 `<Author[ >]`（早期 `<Author>` 漏配致全 0）。

### 2.2 防泄漏
判官输入仅标题、摘要、期刊、年份、作者数、清洗后出版类型；显式移除 `Retracted Publication` 与标题 `RETRACTED:`。

### 2.3 判定器与基线
- **A｜RIA 结构化**（六域分 + 总分 + 决策）；**B｜裸直判**（仅总分）。gpt-5.4，temp 0，JSON。
- **C｜非-LLM 元数据基线**：逻辑回归（作者数、摘要长度、词数、年份），5 折 out-of-fold。

### 2.4 可证伪 + 混杂控制协议
- **分层（同年内）AUC**：仅在同一年份层内比较正负，合并 concordant/discordant 对，剔除层间（年份）贡献。
- **分层（同刊内）AUC**：以期刊为层，仅在同一期刊内比较被撤 vs 未撤，剔除期刊身份贡献（比年份更强的混淆）。
- 匹配随机零模型（层内置换标签）、配对 bootstrap、BH、整数 KILL（PASS 当且仅当分层 AUC 的 bootstrap 下界 >0.5 且 p<0.05）。
- 跨模型复现：gemini-3-pro、claude-sonnet-4-6（各 n=200 分层）；qwen3.5-plus 因网络未完成。

---

## 3. 结果

### 3.1 池化集：年份与期刊双重混淆（自我证伪）
元数据逻辑回归（含年份）AUC=0.95–0.98；“年份单独”即可近乎完全分开两类（撤稿组均值 2022.8，未撤组 2026.0）。进一步发现：撤稿阳性**高度集中于少数大规模撤稿期刊**（Comput Math Methods Med 43、Contrast Media Mol Imaging 25、Biomed Res Int 23、Dis Markers 12），与阴性期刊**几乎不相交（仅 1 个重叠）**。→ 池化集正负存在**年份+期刊双重错位混淆**，单看池化 AUC 严重高估。

### 3.2 年份匹配集：同年内分层 AUC（主结果）
| 判据 | within-year AUC | 95%CI | vs 年内随机 p |
|---|---|---|---|
| **LLM RIA** | **0.863** | 0.822–0.902 | 0.0003 |
| LLM 裸直判 | 0.795 | — | 0.0003 |
| 元数据·作者数 | 0.450 | — | 0.94 |
| 元数据·摘要长度 | 0.475 | — | 0.86 |
| 元数据·词数 | 0.440 | — | 0.97 |

同年内 RIA−裸判 = **+0.068（CI 0.038–0.100，p=0.0003）**。

### 3.3 期刊内匹配集：同刊内分层 AUC（决定性主结果）
| 判据 | within-journal AUC | 95%CI | vs 期刊内随机 p |
|---|---|---|---|
| **LLM RIA** | **0.697** | 0.649–0.746 | 0.0003 |
| LLM 裸直判 | 0.587 | — | 0.0027 |
| 元数据·作者数 | 0.376 | — | 1.00 |
| 元数据·摘要长度 | 0.465 | — | 0.96 |
| 元数据·词数 | 0.531 | — | 0.15 |

期刊内 RIA−裸判 = **+0.110（CI 0.057–0.164，p=0.00033）**。→ 即便在同一撤稿高发期刊内比较，LLM 仍显著高于随机（0.697），而元数据全塌至机会水平——**信号是试验级、非期刊身份**。

### 3.4 跨模型复现
| 模型 | 真信号(RQ1) | 结构增量(RQ2) |
|---|---|---|
| gpt-5.4 | 显著（池化 0.825；年内 0.863；**期刊内 0.697**） | 期刊内 +0.110 显著 |
| gemini-3-pro | 显著（年内 0.835；**期刊内 0.718**） | 期刊内 RIA≈Bare（不显著） |
| claude-sonnet-4-6 | 显著（年内 0.805；**期刊内 0.688**） | 期刊内 −0.043（不显著） |
| qwen3.8-flash | 显著（**期刊内 RIA 0.674**，p=0.001） | 期刊内 −0.037（不显著，Bare 0.712） |

**RQ1（真信号）在 gpt/gemini/claude/qwen 四模型、跨年份与跨期刊均稳健，期刊内 AUC 稳定在 0.674–0.718；RQ2（结构增量）仅 gpt-5.4 成立。**

### 3.4b 全新期刊层的跨模型复现（防"挑刊"稳健性）
为排除"期刊内复现是否依赖最初挑选的 5 刊"，在一组**完全新选**的高撤稿期刊（J Healthc Eng、Comput Intell Neurosci、Sci Rep、PLoS One、J Int Med Res、Scanning，每刊 12 正/12 负子样，n≈139）上重跑四模型（gemini 用当前 relay 有效名 `gemini-3.1-pro-preview`）：

| 模型 | 新 6 刊 期刊内 RIA | p | RQ2 结构增量 |
|---|---|---|---|
| gpt-5.4 | 0.617 | 0.009 | +0.098（显著） |
| gemini-3.1-pro-preview | 0.680 | 0.0003 | +0.126（显著） |
| claude-sonnet-4-6 | 0.637 | 0.0033 | +0.004（不显著） |
| qwen3.8-flash | 0.599 | 0.040 | −0.034（不显著） |

**结论**：在独立新期刊层上，**四模型 RQ1 全部显著（AUC 0.599–0.680，p<0.05）**，期刊内真信号不依赖初始选刊；RQ2 在新层对 gpt/gemini 显著、对 claude/qwen 不显著——即结构增益**既跨模型不稳、也跨数据子集波动**，进一步支持"RQ2 应作单模型发现、不宜普适"。

### 3.5 稳健性
随机半切分稳定；年份匹配、期刊内分层后 LLM 信号方向一致但幅度更可信（0.86→0.70）。**扩期刊复现**：把期刊内分层从 5 刊扩到 11 刊（新增 J Healthc Eng、Comput Intell Neurosci、Sci Rep、PLoS One、J Int Med Res、Scanning），gpt-5.4 样本 n=781，期刊内 RIA AUC=**0.674（95%CI 0.634–0.714，p=0.0003）**、朴素直判 0.565、结构增量 **+0.108**——主结果与 RQ2 在更大、更多样的期刊层上**复现且 CI 收紧**。

### 3.6 真实基率下的精确率（可用性关键）
以期刊内 gpt-5.4 RIA 分数，召回 0.8 时 FPR≈0.37。按 PPV=π·TPR/(π·TPR+(1−π)·FPR) 换算不同撤稿率 π：

| π | PPV@召回0.8 |
|---|---|
| 0.5% | 0.011 |
| 1% | 0.021 |
| 5% | 0.101 |
| 10% | 0.192 |
| 25% | 0.416 |

→ 在真实低撤稿率（0.5–1%）下，**精确率仅约 1–2%**（π=1% 时每 1 真阳性约对应 46 假阳性）。

**预筛工作曲线**（期刊内 gpt-5.4，逐召回档，π=1% 为例）：

| 召回 | 阈值 | PPV | 每千筛查复核量 | NRR |
|---|---|---|---|---|
| 0.91 | 70 | 0.020 | 448 | 49 |
| 0.80 | 75 | 0.021 | 378 | 47 |
| 0.55 | 84 | 0.021 | 256 | 47 |
| 0.16 | 90 | 0.018 | 87 | 55 |

**关键可操作结论**：PPV 对阈值**几乎不敏感**（各召回档恒为 ~2×基础率），说明该信号是**均匀弱富集**而非锐利过滤器。故：**（a）在普通文献流上不宜作独立分诊**；**（b）仅当先验已升高时才实用**——如仅对撤稿高发期刊子群（π≈25%）预筛，PPV 升至 ~0.42；**（c）部署应作"高先验子群 + 排序预筛 + 人工复核"三段式，并按目标 PPV/复核预算标定阈值，而非追求单阈值判定。**

**结论：AUC≈0.70 是真实判别力，但不足以作独立筛查器；只能作为人工复核前的排序/预筛，且需按目标精确率反推阈值与复核预算。**

### 3.7 全文级确定性信号、外部撤稿源与编排校准（进一步连续自证伪）
把审计从摘要层推进到**全文层**与**外部源交叉**后，又得到三个诚实负结果（均由工程原型 CTIA 实测，非臆测）：

- **CARMA 统计取证 flag 不具判别力**：经 EuropePMC 全文抽取（撤稿组 30/30 命中 PMCID、29/30 拉到全文、26/30 抽出 mean±SD 共 643 对，可抽率由摘要级 ~8% 升至 ~87%），对 (mean, SD) 配对施加确定性异常规则（SD=0、mean=SD、SD 为均值整数倍、SD 跨表重复）。但撤稿组 flagged 率（按可算子集 10/26≈**38%**）与正常组（3/6=**50%**）相当甚至更低 → **全文级统计 flag 只能作可复算证据线索，不进风险分、不具判别力**。
- **CrossRef 对历史批量撤稿 agreement=0%**：Retraction Watch 主机在本环境不可达，改用 CrossRef publisher-declared 元数据交叉核对——撤稿组 20/25 被 CrossRef 收录但 `is-retracted`/`update-to` 均未标（**agreement 0%**），正常组 14/14 一致。→ **CrossRef 对 Hindawi/Wiley 大规模撤稿回填系统性滞后，适合监控新近撤稿、不适合验证历史撤稿**；本文撤稿标签的权威来源仍是 PubMed `Retracted Publication[pt]`。
- **多模型在线编排的绝对分校准偏**：gpt/claude/gemini/qwen 四路并发、median 集成、分歧与缺模型降级机制可用（端到端 present=4、median=76、spread=23），但两条**正常**试验亦被判 82–87 高分 → **绝对分普遍偏高、不可用 `score>50` 判假，判别力只在相对排序**，与 §3.6 基率结论一致。

### 3.8 与确定性法证（GRIM）的互补性检验：跨方法融合同样不敌最佳单信号
在 877 行 (mean, n) 配对已 **100% 人工核对**的 154 篇子集上（3 个可用期刊层、133 篇入算；Dis Markers / Int Wound J 因无对照被剔除），把本文的语义信号与确定性法证信号放在同一可证伪框架下比较：

| 信号 | 期刊内分层 AUC |
|---|---|
| LLM-RIA（gpt-5.4，题录+摘要） | 0.607 |
| GRIM 人工核对不相容率 | **0.649** |
| 融合（期刊内百分位 rank-sum） | 0.655 |

两信号几乎独立（Spearman ρ=0.178，互补前提满足）；融合显著优于 RIA 单独（期刊内置换 p=0.013），但相对**最佳单信号（GRIM）**的配对 bootstrap ΔAUC = +0.001，95%CI [−0.064, +0.060] → 按预注册判据 **F3 = NO-ADDITIONAL-SIGNAL**。残差分析同向：RIA 期刊内下半区的 35 篇撤稿论文中 GRIM 真红旗覆盖 62.9%，**低于**全体撤稿论文 71.3% 的基率，即 GRIM 不能专门捞回 RIA 漏掉的论文。

**两点含义**：(i) 与姊妹篇"多模型集成不敌最佳单模型"在**跨方法维度**同构复现——融合的前提是残差互补，本数据中不存在；(ii) 提纯输入（人工核对）后的确定性法证信号，其判别力可与 LLM 语义判官相当甚至略高，提示"语义优于算术"的直觉不应被当作默认结论。完整报告见 SFRA `F3_REPORT.md`。

---

## 4. 讨论
1. **双重混杂控制是本文核心方法学贡献**：池化集一度让“元数据 0.98 > LLM”看似推翻 LLM 信号；年份匹配后元数据塌至 ~0.45、LLM 仍 0.863；**进一步期刊内分层**（同一撤稿高发期刊内比较）后，元数据全塌至机会水平、LLM 降到 **0.697 但依然显著**。两次“先证伪自己、再纠正”说明：真实、非假象的试验级诚信信号**存在但幅度约 0.70**，远非池化高估的 0.86–0.88。这正是可证伪协议应有的样子。
2. **RQ1 稳健、RQ2 不稳**：结构化 rubric 的增益在 gpt-5.4 显著，但跨模型不复现——单模型结论不可当普适。
3. **与 INSPECT-AI 关系**：INSPECT-AI 为人在环 + 溯源 KG、以可用性评估，无判别力指标，**无法头对头**；本文以“可证伪 + 混杂控制的判别力评估”与之互补，并提供可复现的非-LLM 元数据基线作为定量参照。
4. **运维含义**：AUC 0.67–0.70 在低基础率下只换来 ~2× 富集且与阈值无关，意味着**这类 LLM 预筛不能替代期刊/机构的定向监测，只能叠加在高先验人群上做排序**。负样本与基率分析把“能不能用”量化为可复核预算（NRR），是把研究诚信自动化从"演示"推进到"可部署"的必要一步，也解释了为何迄今无独立自动判定器被主流采纳。
5. **方法学诚实的连续自证伪（本文的元贡献）**：继年份、期刊、基率之后，全文级 CARMA、外部撤稿源（CrossRef）、编排绝对分校准又给出三个“看似可用、实则需降级”的负结果。它们不是失败，而是**同一套可证伪协议在每一层都拦住了过度声称**——把“研究诚信自动化”从单点演示逼成一套贯穿数据、模型、信号、部署的可复核纪律。

---

## 5. 局限（不粉饰）
- **撤稿≠全部 problematic**；未撤问题研究为假阴性。撤稿集中于少数论文工厂高发期刊，本文已用**期刊内分层**控制，但可用期刊仅 5 个、层内对数有限（9840），外推到全期刊需谨慎。
- **50/50 平衡**：真实撤稿率极低，实际精确率远低于此；AUC 为判别力非可用性。
- **仅摘要层**；注册/伦理/个体数据级合理性无法充分判定。
- **跨模型 RQ1 已覆盖 gpt/gemini/claude/qwen 于初始 5 刊与独立新 6 刊两层**；gpt-5.4 另有 11 刊 n=781 全量复算，其余三模型为新 6 刊 12/类子样（n≈139，CI 较宽）。qwen 用较快的 qwen3.8-flash 变体（3.5-plus 经该 relay 过慢）。gemini 在新层用 `gemini-3.1-pro-preview`（relay 已迭代模型名，与旧层 `gemini-3-pro` 非同一 id，跨层 gemini 数值不完全可比）。温度/提示敏感性未系统评估。
- **真实基率下精确率极低（π=1% 时 PPV≈2%）**：本方法只宜作预筛/排序，不可当独立判定；且 π 取值本身依赖人群定义，需按目标场景标定。
- **无 INSPECT-AI 头对头（其为人在环、无判别力指标）、无前瞻性外部验证**。
- 作者数等元数据来自 PubMed，可能有缺失/误差。

---

## 6. 结论
控制年份与期刊后，LLM 辅助 RIA 仍存在**稳健、非假象**的真信号（期刊内 AUC≈0.67–0.70，11 刊 n=781 CI 0.634–0.714；元数据全塌至机会水平；gpt/gemini/claude/qwen 四模型确认）；但真实幅度约 **0.70**，远低于池化高估的 0.86–0.88，且**在真实低撤稿率下精确率仅 1–2%、对阈值不敏感，只能叠加在高先验子群上作排序预筛、不可作独立判定**。“结构化优于朴素直判”单模型成立但跨模型不稳。可证伪协议 + 双重混杂控制 + 基率校正是研究诚信自动化走向可信的关键——本文示范了多次“被自己协议抓出的高估—纠正”（年份、期刊、基率、全文级 CARMA、外部撤稿源、编排校准）。

---

## 7. 与“十五五”109 项重大工程的对接（诚实、克制）
本研究是**证据治理/数据真实性验证支撑能力**，非某工程交付本体。可服务于：
- **“健康中国建设—公共卫生能力建设/优质医疗服务提升”**：指南与循证结论依赖可信证据。
- **“前沿科技攻关—重大疾病防治与创新药研发”“高端医疗器械”**：创新药/器械循证审评、上市后证据再评价、防撤稿污染与数据造假。
> 边界：进入工程体系尚需前瞻性外部验证、真实撤稿率下的精确率评估、与 INSPECT-AI/监管流程对接、机构与伦理协作。

## 8. 拟投 venue（仅标注目标，不含投稿计划/时间）
方法学主刊 *Research Synthesis Methods*（RIA 原文即刊于此）；同级备选 *Systematic Reviews*、*JBI Evidence Synthesis*、*Cochrane Evidence Synthesis and Methods*；元科研方向 *Research Integrity and Peer Review*。定位为“混杂控制 + 可证伪 + 多模型 + 连续自证伪”的方法学报告。

## 9. 声明
- **伦理**：仅用公开书目元数据（PubMed 等），不涉及人类受试者/个体患者数据/可识别隐私；按 ICMJE 与各刊政策**无需 IRB 审批**。若接入个体数据或前瞻性验证，将另行申请伦理并遵守 GCP。
- **数据可得性**：金标由 `expand_gold.py`/`matched_gold.py`/`yearmatched.py` 复现；判定缓存与结果 CSV/JSON 随附。
- **AI 使用披露**：LLM 既是**被测对象**（判官）也用于**研究辅助**（检索/脚本/草稿）；作者对全部结论与负结果负责；“可证伪验证 + 混杂控制”旨在约束而非依赖 LLM。
- **利益冲突/资金**：（留待作者填写）。

---

## 10. 参考文献（已逐条核实）
1. Weibel S, Popp M, Reis S, Skoetz N, Garner P, Sydenham R. Identifying and managing problematic trials: a Research Integrity Assessment (RIA) tool for RCTs in evidence synthesis. *Res Synth Methods*. 2023;14(3):357–369. doi:10.1002/jrsm.1599.
2. Bordewijk EM, Li W, van Eekelen R, et al. Methods to assess research misconduct in health-related research: a scoping review. *J Clin Epidemiol*. 2021;136:189–202. doi:10.1016/j.jclinepi.2021.05.012.
3. Markovic M, Indukuri G, Sripada S, et al. Authoring and Management of Transparent Research Integrity Assessments of Randomised Clinical Trial Publications Using LLM-assisted Tools and Provenance Knowledge Graphs (INSPECT-AI / RIPE). *ISWC 2026*. arXiv:2608.07202.
4. (TrialMind) Accelerating clinical evidence synthesis with large language models. *npj Digital Medicine*. 2025;8:509. doi:10.1038/s41746-025-01840-7.
5. Au LS, et al. Using artificial intelligence to semi-automate trustworthiness assessment of randomized controlled trials: a case study. *J Clin Epidemiol*. 2025;180:111672. doi:10.1016/j.jclinepi.2025.111672.
6. Mol BW, et al. Checklist to assess trustworthiness in randomised controlled trials (TRACT): concept proposal and pilot. *Res Integrity Peer Rev*. 2023;8(1):6. doi:10.1186/s41073-023-00130-8.
7. Ioannidis JPA. Hundreds of thousands of zombie randomised trials circulate among us. *Anaesthesia*. 2021;76(4):444–447. doi:10.1111/anae.15297.
8. Page MJ, et al. The PRISMA 2020 statement. *BMJ*. 2021;372:n71. doi:10.1136/bmj.n71.
9. Guyatt GH, et al. GRADE: an emerging consensus on rating quality of evidence. *BMJ*. 2008;336:924–926. doi:10.1136/bmj.39489.470347.AD.
10. Retraction Watch Database. https://gitlab.com/crossref/retraction-watch-data.
11. Brown NJL, Heathers JAJ. The GRIM test: A simple technique detects numerous anomalies in the reporting of results in psychology. *Soc Psychol Personal Sci*. 2017;8(4):363–369. doi:10.1177/1948550616673876.（注意：网络常见的 `10.1177/1948550616683016` 经 CrossRef 解析为另一篇论文，系误引）
12. Nuijten MB, Hartgerink CHJ, van Assen MALM, Epskamp S, Wicherts JM. The prevalence of statistical reporting errors in psychology (1985–2013). *Behav Res Methods*. 2016;48(4):1205–1226. doi:10.3758/s13428-015-0664-2.
13. Anaya J. The GRIMMER test. *PeerJ Preprints*. 2016;4:e2400v1. doi:10.7287/peerj.preprints.2400v1；Heathers JA, Anaya J, van der Zee T, Brown NJL. SPRITE. *PeerJ Preprints*. 2018;6:e26968v1. doi:10.7287/peerj.preprints.26968v1.
14. 本生态姊妹篇（未正式发表）：*Ensemble-Calibration-RIA.md*（集成/stacking 不敌最佳单模型）；SFRA *paper/GRIM-human-verified-evaluation.md* 与 *F3_REPORT.md*（GRIM 全量人工核对与跨方法互补性）。

---

## 11. 数据与脚本
`pilot/`：`expand_gold.py`、`matched_gold.py`、`yearmatched.py`、`withinjournal_fetch.py`（取数/防泄漏/年份匹配/期刊内匹配）、`ria_judge.py`/`bare_gpt_judge.py`/`judge_matched.py`/`judge_wj.py`/`wj_multimodel.py`（判定）、`metadata_baseline.py`/`confound.py`/`matched_meta.py`/`journal_diag.py`（元数据与混淆诊断）、`falsify_compare.py`/`final_matched.py`/`matched_paired.py`/`wj_eval.py`/`gemini_wj_eval.py`（可证伪 + 分层 AUC）、`multi_model.py`（跨模型）。跨方法互补性分析见 SFRA 仓 `f3_complementarity.py`（结果 `data/f3_result.json`、`data/f3_papers.csv`，输入为 877 行全量人工核对表 `data/checked_checklist_final.csv` 与本文 RIA 分数缓存）。无个体患者数据。
