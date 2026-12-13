---
name: XL-Deai
description: "XL-Deai（去 AI 味）：先由模型判题材，再由 Python 定量检测、模型全文定性审查，按权限改写并复扫验证。"
agent_created: true
license: MIT
metadata:
  version: "0.2"
  display_name: "XL-Deai"
---

# XL-Deai · AI 味量化审查与授权改写

**理念纲领：程序判定可以定量判别的 AI 问题，模型判定难以量化、但可定性分析确认的 AI 味特征。**

- 可定量（标点密度、句长波动与标准差、词表密度、“的/了”密度比、数字空格、退化复读、连接词密度、万能声线、推导链）→ 由 Python 程序判定，不做语义猜测。
- 可定性（伪对比、人物同腔、信息密度、视角越界、证据强度、空泛升华、无信息收束）→ 由大模型按规则逐条确认；混合规则的定量与定性两部分都要执行。
- 纯语义规则没有程序候选时也必须检查；候选复核不等于全文定性审查。
- 二者分层：程序不越界判语义，模型不越界算统计。分歧二选一时取更严格一侧（宁可误报不可漏报），由「定基线」排除体裁误报。
- **程序优先**：程序报出的位置先当有效证据。模型只判「这一处有没有 AI 味」，不判「它该归哪条规则」；规则归属错了就改记正确规则，分数不减。只有「命中不在正文」「整句完全无此现象」「基线明确豁免」三种情形可以驳回。

改写是基于命中证据的重写，不是只删句子：允许改句式、语序、段序、连接词与实义词，但事实、因果和归属信息必须保留。

## 规则入口

- 读取 `references/criteria.md` 获取计量、阈值、42 条规则的定量/定性分工、总闸、分级、三阶段审查流程和验证门禁。
- 使用 `references/rules.json` 的 42 条规则（正则、确认条件、排除条件、改写指令）；不得绕过其中的语义复核。
- `rules.json` 的 `genre_policy` 定义第一阶段题材分类；`detection_policy` 定义 14 条程序直判、14 条混合、14 条模型主判及 28 条必须全文定性检查的规则；`baselines` 定义各文体豁免与加严项。
- `rewrite_policy` 是改写权限、保留项和禁止项的唯一机器可读定义；`strictness_policy.program_precedence` 定义程序与语义冲突时的裁决；`fusion_source.mapping` 记录 Humanizer 26 条模式的并入位置。
- 运行 `scripts/ai_flavor.py`；仅使用 Python 标准库。

## 流程总览（三阶段审查 + 可选改后复检）

```
阶段1 题材判定       →  阶段2 定量识别       →  阶段3 定性识别       →  阶段4 改后复检
（模型选 genre/基线）   （Python scan）       （模型候选复核+全文检查）  （需要改写时执行）
```

## 阶段 1：题材判定（模型）

```bash
python scripts/ai_flavor.py genre-prompt INPUT.txt -o genre_prompt.md
```

- 把 `genre_prompt.md` 交给模型，输出 `genre.json`：`genre`、`confidence`、`evidence`、`cautions`。Python 不用关键词代替模型猜题材。
- 五类题材：`fiction`（普通小说/虚构叙事）、`webnovel`（明确网文连载或竖屏短段）、`nonfiction`（观点/说明/技术/公文）、`academic`（论文/标书/研究报告）、`general`（无法可靠判断）。
- 先判主要功能和结构，再看个别词句；`academic` 优先于 `nonfiction`，只有明确网文平台或竖屏节奏时才把虚构文本归为 `webnovel`。用户明确指定题材时以用户为准。
- 按 `rules.json` 的 `baselines` 加载豁免与加严项：webnovel 豁免 R19、放宽 R03/R06；nonfiction/academic 启用 R39。题材判断本身不打 AI 味分数。

## 阶段 2：定量识别（Python）

```bash
python scripts/ai_flavor.py scan INPUT.txt --genre fiction -o scan.json
```

- 程序执行 `detection_policy.quantitative_rule_ids` 的 28 条规则：其中 14 条 `auto` 可直接确认，14 条 `mixed` 的定量部分可直接确认或生成候选。
- 另外 14 条 `review` 规则可由程序辅助定位，但**程序命中只是候选，不是最终判定**；不得把 R37/R38/R39 等当成程序直判规则。
- `scan.json` 中 `automatic=true` 为程序已确认，`automatic=false` 为待定性复核。保留规则号、原文位置、次数和计算值；程序不输出最终等级。
- 用户明确说明原文写于 2022-11-30 之前时传入 `--written-before-2022-11-30`；有反向校验信息时传入 `--caution`。
- 长文本按章节拆分扫描再汇总；不得为减少复核量截断正文。pending 候选不计分。

## 阶段 3：定性识别（模型：候选复核 + 全文检查）

```bash
python scripts/ai_flavor.py prompt scan.json --mode review -o review_prompt.md
```

- **任务 A：候选复核**。每条程序候选输出 `confirmed` 或 `rejected` 及具体理由；automatic=true 不重审。驳回只限「命中不在正文 / 整句完全无此现象 / 基线明确豁免」，程度偏轻或规则归错不算驳回理由。
- **任务 B：全文定性检查**。对 `detection_policy.qualitative_rule_ids` 的 28 条规则逐条输出 `confirmed`、`not_detected` 或 `not_applicable`，即使程序没有候选也不能跳过。
- 发现程序未定位的定性问题时，在对应规则的 `findings` 中补 `match`、`excerpt`、`chapter`、`reason`；已被候选覆盖的问题不得重复补报。纯定性阶段允许新增语义证据，但不允许新增或遗漏程序候选 ID。
- 按三层检查：**表达层**（套词、句式、声线、翻译腔）、**用笔层**（详略、叠加描写、主题句埋位、短句收尾）、**故事/论证层**（因果、视角、人物同腔、信息密度、证据强度）。
- 典型口径：R38 在说明文/报告/教程中驳回；R39 只在非虚构/学术启用；R42 只确认不带来距离、方位、强度、时刻等新信息的意象复现。

```bash
python scripts/ai_flavor.py finalize scan.json --review decisions.json --require-semantic-review -o final.json
```

- `decisions.json` 必须同时包含 `decisions` 和 `semantic_reviews`；`--require-semantic-review` 会拒绝缺少任何定性规则的“候选复核冒充全文审查”。
- 报告题材、最终分、等级、确认规则数、核心四项状态及 `qualitative_rules_reviewed / qualitative_rules_total`；不得只报词频。
- 用户只要求审查时在此停止，不主动改写。

## 阶段 4：改后复检（仅需要改写时执行）

```bash
python scripts/ai_flavor.py prompt final.json --mode rewrite --scope structural -o rewrite_prompt.md
```

- `--scope` 取 `local`、`sentence`、`structural`；省略时用 `rules.json` 的 `default_scope`（`structural`）。
- 等级与最低权限对应见 `criteria.md` §5.2：轻度可 `sentence`，中度建议 `structural`，重度必须 `structural`。
- 改写必须改变表达结构，不得以删句或同义词替换冒充改写；不得引入新的模板句。R34、R37 确认处必须重写受损段。

改后必跑三件套：

```bash
python scripts/ai_flavor.py invariants ORIGINAL.txt REVISED.txt -o invariants.json
python scripts/ai_flavor.py scan REVISED.txt --genre fiction -o revised_scan.json
python scripts/ai_flavor.py compare final.json revised_scan.json -o compare.json
python scripts/ai_flavor.py prompt final.json --mode verify --revised REVISED.txt -o verify_prompt.md
```

- `invariants` 只覆盖数字、链接、代码与引文；`compare` 覆盖规则残留与新增；`verify` 覆盖语义与信息归属。三者都要跑。
- `compare.introduced` 或 `compare.worsened` 非空时回退对应位置，不得保留。
- 复扫最多三轮；超过三轮仍不过即停手，交给人工重写。没有新证据时不做第二轮风格改写。
- 一轮精修后复测；改后仍需 `finalize` 比较同一规则版本下的分数与命中类别。

## 输出要求

- 审查输出：题材判定 + 最终 JSON + 按规则号排列的确认证据 + 分数/等级 + 28 条定性规则覆盖情况 + 各命中项对应改写指令。
- 改写输出：改写稿 + 改写后扫描 JSON + `invariants.json` + `compare.json`；不输出泛泛写作建议。
- 说明实际使用的改写权限；权限低于等级所需时明确写出未完成的部分。
- 证据被截断、文本未读完、复核未闭环或不变量异常时明确标记未完成，不得给出最终通过结论。
