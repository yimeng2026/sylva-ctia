# 高值医疗技术营销主张审计（MCIA）— 对外技术报告

**Marketing-Claim Integrity Audit for High-Value Medical Technologies (MCIA): Method + Five Audited Cases**

版本 v1.0 ｜ 日期 2026-12-06 ｜ 作者 乔瀚 (yimeng2026)；方法学与实现 QwenWork
许可证 Apache-2.0（本审计代码/文档）；第三方产品/论文归属见各条引用
状态 **Under Suspicion**（每条附"必然失败句"，可被一手证据翻案）
落位：evidence-schema `registry/device109-skeleton.json`（PR #12/#13/#14/#15/#16 已合 main）+ `docs/16–20`

---

## 摘要
本报告提出并演示 **MCIA**：把本生态的可证伪审计纪律（匹配随机零模型 / 强制基线 / 基率感知 PPV / 预注册 KILL / 证据分级 / 自我否证）专门化到**高值医疗技术与临床主张**。核心方法是一条二分判据：**把"疗法/产品本身"与"围绕它的营销宣称"分开裁**——
- **分支 A｜真产品 + 营销越界**：技术真实、已获批，但宣传丢基率、越适应证范围、把"生存/局部控制/筛查"偷换成"治愈/替代医生"。
- **分支 B｜产品未获批 + 涉嫌违规**：连产品本身都缺锚点（无注册证、无 RCT、监管明令不得收费临床应用）。

我们对 5 条**最贵、最热、真实存在**的主张逐条审计，全部用**一手监管/文献锚点**（NMPA 批准文号、ClinicalTrials.gov 试验号、监管生存报告、荟萃分析、监管定性文件），不采信厂商营销数字本身。结果：4 条判 OVERCLAIM（分支 A）、1 条判 FABRICATED_OR_UNSUBSTANTIATED（分支 B）。审计代码与数据可复算，结论 Under Suspicion。

**关键词**：医疗技术评估；可证伪；基率感知；营销越界；监管锚点；细胞治疗；脑机接口；AI 诊断

---

## 1 方法
**四查（结构锚点，离线可判）**
- C1 试验注册：声称临床 → 有效 NCT。
- C2 伦理：人体数据 → IRB/伦理批号。
- C3 注册证：声称"获批/申报" → 械字号 / 国药准字 / FDA 510(k)/PMA/De Novo。
- C4 外部数据锚点：声称大样本/前瞻 → 可核数据/库 ID。
**两分判据**：产品层（技术是否真实/获批）与宣称层（营销是否越界）分别裁定。
**判据词**：产品层 `STRUCTURALLY_CLEAN / NOT_APPROVED`；宣称层 `OVERCLAIM / FABRICATED_OR_UNSUBSTANTIATED`。
**证据阶梯（禁跳级）**：generated → machine_checked → numerically_reproduced → externally_validated。

## 2 五条审计结果（一览）
| # | 主张 | 产品层 | 宣称层 | 关键一手锚点 |
|---|---|---|---|---|
| 1 | 质子重离子"治愈率 90%+" | STRUCTURALLY_CLEAN（甲类设备配置许可） | OVERCLAIM | 上海质子重离子 2026 生存报告：**全人群 5 年总生存率 70.4%**（0–Ⅰ期 83.8%、胰腺癌 3 年 33.1%）；27.8 万/疗程、不纳医保 |
| 2 | Neuralink"恢复全身功能/行走" | STRUCTURALLY_CLEAN（FDA IDE） | OVERCLAIM | PRIME `NCT06429735` 等；**厂商自述"不能恢复身体运动/感觉/语言"**；实际=意念操控数字设备(光标~10-11 BPS) |
| 3 | 医疗 AI 诊断">99% 替代医生" | STRUCTURALLY_CLEAN（FDA/NMPA 三类证） | OVERCLAIM | IDx-DR FDA De Novo DEN180001(2018)；监管获批 DR-AI 荟萃：**合并敏感度 0.93/特异度 0.90**，明确"辅助非替代" |
| 4 | CAR-T"120 万一针治愈" | STRUCTURALLY_CLEAN（国药准字 S20210019） | OVERCLAIM | NMPA 首个 CAR-T；真实世界 **bORR 83.1%/bCR 67.2%**；ZUMA-7 HR 0.73；仅 r/r LBCL；奕凯达未进基本医保 |
| 5 | NK/CIK/GP96 回输"防癌·消结节·治愈" | **NOT_APPROVED** | **FABRICATED_OR_UNSUBSTANTIATED** | 国家仅批准 CAR-T；NK/NKT/CIK/GP96/DC **均未获批临床**；2015 起不得收费临床应用；818 号令(2026-05-01) |

## 3 逐条要点
### 分支 A（真产品 + 营销越界）
- **共同越界模式**：① 丢基率（把选定亚组数字说成普适）；② 越适应证（把窄适应证说成泛用）；③ 偷换概念（生存率/局部控制/筛查 → 治愈/替代医生）。
- **质子重离子**：真实有效的粒子放疗，但"90% 治愈"是 cherry-pick 亚组；远处转移/血液肿瘤/空腔脏器不适用。
- **Neuralink**：真设备真试验，但"恢复全身功能"**被厂商自己否认**；行走属脑-脊髓接口另一范式；无同行评审临床论文。
- **AI 诊断**：真获批（DR 筛查等），但">99% 替代医生"与一手荟萃(0.93/0.90)不符，且为单一病种筛查、厂商定位为"辅助"。
- **CAR-T**：真获批真救命，但"120 万治愈癌症"丢基率(bCR 67.2%)、越适应证(仅 r/r LBCL)、混淆医保(首个进医保的是瑞基奥仑赛 28.86 万)。

### 分支 B（产品未获批 + 涉嫌违规）
- **NK/CIK/GP96 回输**：不是"营销夸大真产品"，而是**产品本身无锚点**——除 CAR-T 外无任何免疫细胞产品获批常规收费临床；2015 起自体免疫细胞治疗只能按临床研究、不得收费；818 号令要求三甲+伦理+不得向受试者收费。真实危害：重庆康赛 79.8 万案、济南天桥 NKT/CIK(成本<3000/针收费>10 万)、张煜/陆巍事件。

## 4 局限与诚实边界
- 具体数字（价格、精确率、生存率）取自公开监管报告/权威媒体/荟萃，**逐队列分母与一手出处仍需原文核对**；标 machine_checked 处不假装已复算。
- MCIA 判的是**结构锚点 + 概念越界**，不替代对产品安全有效性的临床评价，也不替代同行评审/前瞻验证。
- 分支 B 的"违规"定性以监管文件为准；个案司法/行政结论以官方通报为准。

## 5 复现链
```
registry/device109-skeleton.json   # 5 条 claims 挂对应 project_id(PR #12–#16 已合 main)
docs/16-mcia-cart-case.md          # CAR-T
docs/17-mcia-proton-case.md        # 质子重离子
docs/18-mcia-bci-case.md           # Neuralink
docs/19-mcia-aidx-case.md          # AI 诊断
docs/20-mcia-nk-cell-case.md       # NK 回输
tools/mcia_check.py                # 四查 + 锚点判定(零依赖, selftest 通过)
```
每条 claim 含 `product_layer / marketing_layer / must_fail_sentence / evidence_tier / sources`，可逐条复核、可被翻案。

## 6 结论
高值医疗技术的真风险不在"技术不行"，而在**"真技术 + 假宣传"与"无锚点产品 + 焦虑营销"**两类。MCIA 把二者分开、用一手锚点裁，给循证/器械/创新药审评与公众科普提供一个可复算的第三方核查范式。**放行该放行的（真获批真救命），精确抓该抓的（营销越界/无锚点违规）。**

## 参考（一手，逐条可核）
1. 上海市质子重离子医院《2026 版质子重离子放射治疗患者生存报告》。
2. Neuralink PRIME `NCT06429735` 等；上观新闻 2026-11-26（厂商自述不恢复身体运动）。
3. IDx-DR FDA De Novo DEN180001；监管获批 DR-AI 系统综述/荟萃(82 研究/887,244 例)。
4. 阿基仑赛注射液 国药准字 S20210019；复星医药临2021-096；真实世界 bORR 83.1%/bCR 67.2%。
5. 国家药监局/卫健委：仅 CAR-T 获批；2015-06-29 取消第三类医疗技术准入；国务院 818 号令(2026-05-01)。
6. 本生态方法学底座：SID v2(R1–R8)、evidence-schema 五级、CTIA、SFRA、VCIA。
