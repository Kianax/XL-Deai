# XL-Deai

XL-Deai 检查中文文章和小说的 AI 味，并给出可核查的修改位置。Python 负责统计句长、标点、词频和复读，模型负责判断语义、人物声线和信息功能。

项目仓库位于 [GitHub](https://github.com/Kianax/XL-Deai)。

结果是一份证据清单，不是作者身份判定。工具不保证文本通过任何 AI 检测器。

## 功能

规则共42条，覆盖套话、伪对比、节奏过匀、人物同腔、空泛升华、信息密度、生成复读和意象堆砌。扫描按 `fiction`、`webnovel`、`nonfiction`、`academic`、`general` 五类题材加载基线。

规则分三组。14条由程序直接判定，14条需要定量结果加语义复核，14条由模型主判。`scan.json` 保留原文位置、命中文本、次数和计算值。定性阶段还要检查全部28条含定性判据的规则。

改写分 `local`、`sentence`、`structural` 三级，按证据范围控制修改。改完检查数字、链接、代码和引文，再复扫规则，最后由模型核对语义。整个工具只使用 Python 标准库。

## 环境要求

需要 Python 3.10或更高版本，当前测试环境为 Python 3.13.12。支持 Agent Skills 的宿主可以直接加载 `SKILL.md`。

## 安装

把仓库放到宿主的 skills 目录。下面用 WorkBuddy 的默认路径举例。

macOS 或 Linux

```bash
mkdir -p ~/.workbuddy/skills
git clone https://github.com/Kianax/XL-Deai.git ~/.workbuddy/skills/XL-Deai
```

Windows PowerShell

```powershell
New-Item -ItemType Directory -Force "$env:USERPROFILE\.workbuddy\skills"
git clone https://github.com/Kianax/XL-Deai.git "$env:USERPROFILE\.workbuddy\skills\XL-Deai"
```

也可以下载 ZIP，解压后把 `XL-Deai` 文件夹放进宿主的 skills 目录。

安装后可直接对 Agent 说。

```text
用 XL-Deai 检查 article.md 的 AI 味，指出需要修改的位置。
```

## 快速开始

在仓库根目录扫描一篇文稿。

```bash
python scripts/ai_flavor.py scan article.txt --genre nonfiction -o scan.json
```

`scan.json` 包含程序确认的证据和等待语义复核的候选。用下面的命令生成复核提示词。

```bash
python scripts/ai_flavor.py prompt scan.json --mode review -o review_prompt.md
```

把 `review_prompt.md` 交给模型。模型返回 `decisions.json`，写入候选判定和全部定性规则检查结论，然后定稿。

```bash
python scripts/ai_flavor.py finalize scan.json \
  --review decisions.json \
  --require-semantic-review \
  -o final.json
```

只做审查时到这里结束。需要改写时再生成改写提示词。

```bash
python scripts/ai_flavor.py prompt final.json --mode rewrite --scope structural -o rewrite_prompt.md
```

改写后执行复检。

```bash
python scripts/ai_flavor.py invariants article.txt article.revised.txt -o invariants.json
python scripts/ai_flavor.py scan article.revised.txt --genre nonfiction -o revised_scan.json
python scripts/ai_flavor.py compare final.json revised_scan.json -o compare.json
python scripts/ai_flavor.py prompt final.json --mode verify --revised article.revised.txt -o verify_prompt.md
```

`compare.json` 里的 `introduced` 和 `worsened` 不为空时，回退对应修改。

## 命令

| 命令             | 作用                             |
| -------------- | ------------------------------ |
| `genre-prompt` | 生成题材判定提示词                      |
| `scan`         | 执行28条可量化规则，生成证据和语义候选           |
| `finalize`     | 合入复核，计算分数、等级和覆盖度               |
| `prompt`       | 生成 review、rewrite 或 verify 提示词 |
| `invariants`   | 比对数字、链接、代码和引文                  |
| `compare`      | 比较改前改后的规则残留与新增                 |

查看完整参数。

```bash
python scripts/ai_flavor.py --help
python scripts/ai_flavor.py scan --help
python scripts/ai_flavor.py finalize --help
```

## 审查流程

1. 模型读取 `genre_prompt.md`，输出 `genre.json`。
2. Python 执行题材对应的定量规则，输出 `scan.json`。
3. 模型复核候选，并逐条检查28条含定性判据的规则。
4. `finalize` 生成最终分数、等级和证据清单。
5. 按权限改写，再跑不变量、复扫和语义核对。

## 规则与分数

分数只用来区分问题数量和改写范围，不评价作者。0–8分没有明显问题。9–20分算轻度，21–36分算中度。超过36分就是重度。

轻度问题只改命中句及必要承接。重度问题才允许处理受损段或局部结构。同一处文字只归入主规则计分，Humanizer 映射来的重叠模式不重复计分。

## 目录结构

```text
XL-Deai/
├── SKILL.md                  # Skill 入口与执行流程
├── README.md                 # 项目说明
├── LICENSE                   # MIT 许可证
├── THIRD_PARTY_NOTICES.md    # 上游项目与方法来源
├── RELEASE_CHECKLIST.md      # 发布检查清单
├── .gitignore
├── references/
│   ├── criteria.md           # 计量、阈值、流程和验证门禁
│   └── rules.json            # 42条规则的机器可读定义
├── scripts/
│   └── ai_flavor.py          # 零第三方依赖的扫描与提示词工具
└── tests/
    └── test_ai_flavor.py     # 42项单元测试
```

本地开发产生的 `*.bak`、`__pycache__`、扫描 JSON 和提示词不进入版本库。

## 已知边界

规则主要面向中文写作。英文文本只覆盖少量格式和弱证据规则。定量阈值依赖文本长度和题材，长文必须按章拆分后汇总。

`scan.json` 里的候选不等于最终问题，必须完成语义复核。分数只控制审查和改写范围，不能当作 AI 检测概率。

改写只允许使用原文和用户提供的信息，不补造事实、来源、数据或人物心理。纯 Markdown 版本是另一个独立 Skill，不在本仓库内。

## 方法来源

规则中的26条模式来自 [blader/humanizer](https://github.com/blader/humanizer)，映射写在 `references/rules.json` 的 `fusion_source.mapping`。Humanizer 的模式清单以 Wikipedia 的 [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) 为观察来源。

中文检查项、方法校验和单项判据还参考了以下项目。

- [op7418/Humanizer-zh](https://github.com/op7418/Humanizer-zh)
- [petergyang/no-ai-slop](https://github.com/petergyang/no-ai-slop)
- [zenstory-ai/oh-story-claudecode](https://github.com/zenstory-ai/oh-story-claudecode)
- [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer)
- [textlint-ja/textlint-rule-preset-ai-writing](https://github.com/textlint-ja/textlint-rule-preset-ai-writing)
- [Nanako0129/sepia](https://github.com/Nanako0129/sepia)
- [hardikpandya/stop-slop](https://github.com/hardikpandya/stop-slop)

具体借鉴方式见 `THIRD_PARTY_NOTICES.md`。本项目没有打包上述仓库的源代码。

## 开发与测试

```bash
python -m unittest discover -s tests -v
```

测试覆盖规则正则、程序确认、候选状态、题材豁免、定性覆盖、最终定稿和项目标识。

## 许可证

本项目使用 MIT License，详见 [LICENSE](LICENSE)。第三方项目归各自作者所有，许可证和链接见 [THIRD\_PARTY\_NOTICES.md](THIRD_PARTY_NOTICES.md)。
