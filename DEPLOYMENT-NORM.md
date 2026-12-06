# CTIA 部署规范（RIA 排序 + 预筛护栏）

> 本规范把 SFRA/GRIM 线（§3.14）与 P1 外部留出验证的结论，**固化为代码里强制的行为**，
> 不再是文档里的愿望。对应实现见 `modules/ensemble.py`；离线验证见 `tests/test_ensemble_deployment.py`（PASS）。

## 1. 默认信号 = RIA 排序（非确定性法证）
- `final_risk` 以 **RIA 分为主**，叠加项均为**弱上下文**，不是独立定罪依据。
- 多模型：**模型选择**（最强模型在场即用它），median 仅对照——因为本仓研究已证"集成不敌最佳单模型、加权/stacking 会给弱模型负权"（见 research/、F3/F4）。
- 排序用**期刊内百分位 + tier（A/B/C/D）**，控制年份/期刊混杂；**绝不**用绝对分 >50 判定。

## 2. 法证（CARMA）权重已门控收紧
- `CARMA_RETRACTION_VALIDATED = False`（本队列未单独验证 CARMA 对"撤稿"的判别力）。
- 因此 **CARMA suspicious 不再静默给 final_risk +10**；CARMA 仍作为**独立、可解释旁证**展示（proxy、覆盖率、"需全文"），但不进入撤稿风险轴。
- 依据：确定性法证家族（GRIM/GRIMMER）已被本生态可证伪协议反复证明"更强≠更可用"、可用精确率有限（SFRA §3.14：列头层可用精确率仅 28.3%，连续变量假阳性占红旗 45%）。CARMA 属相邻法证族，未自证前不假设其能加到撤稿轴。**置 True 前须先在本队列跑 falsify 验证。**

## 3. 基率与量纲护栏（每张卡片强制附带）
`card['guardrails']` 注入真实数字（`p1_validation_verified.json` 复算）：
- `final_risk_is`：排序分，**非撤稿/造假概率**。
- `external_auc` = 0.651（留出集复算；存储 0.646，p=0.019，过 falsify KILL 门）。
- `base_rate_ppv`：π=1%→**2.7%**、5%→12.6%、10%→23.3%。
- `reviews_per_true_positive`：π=1%→**~37 篇**、5%→8、10%→4。
- `policy`：**预筛 only**——按百分位 + 高先验子群排序，命中后**必人工复核**。

## 4. 与 GRIM 线一致的"四项必报"
CTIA 对任何自动法证/风险分，展示时须并列：①有出处/可算比例 ②来源/信号的独立可靠率 ③给出时错误率 ④（涉算术）变量适用率。缺任一都会系统性高估可用性——这是本生态的核心可迁移规范。

## 5. 验证
`tests/test_ensemble_deployment.py`（离线、无需 key/网络）断言：CARMA suspicious 时 `carma_bump_applied=False`、`final_risk=77`（非旧 87）、guardrails 含 external_auc=0.651 与 base_rate_ppv。回归：`py_compile` 通过、`test_access.py` ALL PASS。

## 6. 尚未做的（诚实边界）
- CARMA 在本队列对撤稿的判别力**未验证**（故门控为 False）；若要启用需先做 falsify。
- **真 forward-time 前瞻**（对未裁决论文随访看结局）本地不可做，是原理性边界；本规范基于 held-out 留出，非时间上前向。
- 基率 PPV 是对部署期 π 的 Bayes 外推，非现场观测。
