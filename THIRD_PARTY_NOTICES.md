# 第三方来源说明

XL-Deai 的规则和流程参考了以下公开项目。仓库不包含这些项目的源代码。规则经过改写、合并和补充，并用本地测试验证。

## 直接并入

### blader/humanizer

项目地址为 https://github.com/blader/humanizer，许可证为 MIT。它提供了26条 AI 写作模式。`references/rules.json` 的 `fusion_source.mapping` 记录了 §1–§26到本技能规则号的映射。

这些模式来自 Wikipedia 的 [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)，页面由 WikiProject AI Cleanup 维护。

MIT 版权声明如下。

```text
MIT License

Copyright (c) 2025 Siqi Chen

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## 中文检查项参考

[op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh) 使用 MIT 许可证，Copyright (c) 2026 歸藏。本项目参考了它对中文模板句、翻译腔和检查项的表述，没有复制其 Skill 文件。该项目基于 blader/humanizer 重构，并增加了中文检查点。

## 方法与单项判据参考

以下项目用于对照检查方法、验证判据或补足单项规则。相关规则已在 `references/rules.json` 和 `references/criteria.md` 中重写。

| 项目 | 用途 | 许可证 |
|---|---|---|
| [petergyang/no-ai-slop](https://github.com/petergyang/no-ai-slop) | 可移植性检查，以及“只检测、不改写”的任务边界 | MIT |
| [zenstory-ai/oh-story-claudecode](https://github.com/zenstory-ai/oh-story-claudecode) | `story-deslop` 的退化检测、过度压缩和连接词密度判据 | MIT |
| [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer) | 声称强度与证据匹配 | MIT |
| [textlint-ja/textlint-rule-preset-ai-writing](https://github.com/textlint-ja/textlint-rule-preset-ai-writing) | 约束结构而不约束表达，并检查冒号前的谓词 | MIT |
| [Nanako0129/sepia](https://github.com/Nanako0129/sepia) | 叙事架构层判据，避免用单一表层指标替代语义判断 | MIT |
| [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop) | 简洁表达和编辑检查 | MIT |

## 使用边界

上述项目归各自作者所有。本项目与上游作者没有隶属、背书或联合发布关系。

如果以后直接复制上游代码或大段规则文本，发布前需要补充对应版权声明，并逐项核对许可证。上游版本和许可证可能变化，发布前应重新打开仓库确认，不能只依赖本文件。
