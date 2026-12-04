# CTIA — 本轮四项工程深化的真实结果（实测，含负结果）

> 原则：可证伪优先于好看。每一项都跑了真实数据，做不到/被证伪的如实写下。

## ① EuropePMC 全文抽取 → CARMA（深水区，工程成功 / 信号存疑）
把 CARMA 从**摘要级**（几乎抽不到 mean±SD）升级到**全文级**：PMID/DOI → EuropePMC PMCID → `fullTextXML` → 解析 mean±SD 配对 + 分组 n → 确定性 CARMA 规则。

撤稿组 n=30 实测漏斗：
| 阶段 | 命中 |
|---|---|
| EuropePMC 找到 PMCID | 30/30 (100%) |
| 拉到全文 XML | 29/30 |
| 抽出 ≥1 个 mean±SD（共 643 对）| 26/30 (~87%) |
| CARMA 出现任一 flag | 10/30 (33%) |

**对照自证伪（关键）**：clean 组 flagged 率 3/6 = **50%**，**高于**撤稿组按可算子集的 38%。
→ **结论：全文抽取工程成立（覆盖率 8%→87% 大幅提升），但我设计的统计 flag 不具判别力**，只能作为证据卡片上"可复算的线索"，**不进风险分**。诚实降级。

## ② CrossRef 撤稿交叉核对 + 增量监控（跑通 / 数据源不匹配）
Retraction Watch 主机在本环境被代理挡（超时/404），改用可达的 **CrossRef publisher-declared**（`is-retracted`/`update-to`）。

实测一致性：
- 撤稿组 n=25：CrossRef 命中 20，**agree=0，agreement=0%**（这些 Hindawi 批量撤稿 PubMed 有 `Retracted[pt]`，CrossRef 未回填 retraction）。
- clean 组 n=15：命中 14，**agree=14，agreement=100%**。

→ **结论：CrossRef 不适合验证历史/批量撤稿（回填差）；适合监控新近的 publisher-declared 撤稿。** 增量监控 `monitor()` 已实现（快照 DOI→retracted 状态，diff 出新撤稿）。权威撤稿标签仍是 PubMed。

## ③ RBAC + 防篡改审计日志（全部通过）
标准库实现 4 角色（viewer/reviewer/auditor/admin）最小权限 + **hash 链式 append-only 审计日志**（复用 FLORA lineage 完整性思想）。
单元测试 + API 冒烟全绿：viewer 越权复核 → 403；reviewer 复核 → 200 并落审计；篡改中间记录 → `verify()` 报 `tampered_content`；写操作后链仍 intact 且 seq 单调。

## ④ 多模型在线编排（机制可用 / 绝对分校准偏）
4 provider（gpt-5.4 / claude-sonnet-4-6 / gemini-3.1-pro-preview / qwen3.8-flash）并发、逐模型延迟/缺席记录、median 集成、spread 分歧检测、缺模型降级。
经 server 端点端到端真跑：`present=4 absent=0 median=76 spread=23`。

**对照自证伪**：n=4 抽样中两条 **clean** 记录编排器也给了 82.5 / 87 高分（`clean<50: 0/2`）。
→ **结论：在线编排（集成降方差、分歧触发人工复核）可用；但绝对分数普遍偏高、校准不可靠，判别力只在相对排序（期刊内百分位），严禁 `score>50` 当独立判假。**

## ⑤ 集成深化 → 工程自洽（自我修正，续）
补做 stacking（5 折 CV logistic）、置信加权、判别力加权：within-journal AUC 全部 **< 最佳单模型 gpt(0.778)**——stacking 0.729（Δ−0.049, p=0.154）、置信加权 0.761、加权 rank 0.729–0.738；且 **stacking 把弱模型 claude 学成负权 −0.62**（模型自身"学到"少信弱模型，退化为模型选择）。
据此把 CTIA 编排默认从"等权 median"**改为模型选择（最强模型 gpt 优先）**，median 降为对照，输出附 `strategy`/`guidance` 字段。工程与最新科学结论一致——这是"防误伤/不夸大"纪律对**我们自己代码**的一次纠正。

## 环境诚实边界
- 全部走本机标准库 / relay，无付费 GPU；Retraction Watch、PubMed 摘要外的全文 PDF（非 OA）不可达。
- EuropePMC 对 Hindawi/Wiley 撤稿 OA 命中率意外地高（撤稿组 100% 有 PMCID），是本轮可用全文抽取的根本原因。
- 数据为离线缓存演示；online 编排需 `RELAY_API_KEYS`，无 key 时返回 `NO_KEYS` 不臆造。
