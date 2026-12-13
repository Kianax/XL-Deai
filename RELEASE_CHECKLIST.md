# 发布检查清单

发布前逐项确认。任何一项未完成都不要打标签或公开仓库。

## 1. 命名

- [ ] 目录名为 `XL-Deai`，大小写一致。
- [ ] `SKILL.md` 的 `name` 为 `XL-Deai`。
- [ ] `references/rules.json` 的 `name` 为 `XL-Deai`。
- [ ] `scripts/ai_flavor.py` 的 `TOOL_NAME` 为 `XL-Deai`。
- [ ] README、LICENSE、发布包文件名不再出现旧名。
- [ ] 纯 Markdown 版未被打包进本仓库。

## 2. 文件

- [ ] `SKILL.md`、`README.md`、`LICENSE`、`THIRD_PARTY_NOTICES.md` 存在。
- [ ] `references/rules.json` 和 `references/criteria.md` 存在。
- [ ] `scripts/ai_flavor.py`、`tests/test_ai_flavor.py` 存在。
- [ ] `.gitignore` 已排除 `*.bak`、`__pycache__`、生成 JSON、提示词和 ZIP。
- [x] `LICENSE` 的版权人为 `Kianax`。
- [ ] 第三方来源和许可证已核对。MIT 声明已保留。

## 3. 功能

```bash
python -m unittest discover -s tests -v
```

- [ ] 42项测试全部通过。
- [ ] `python scripts/ai_flavor.py --help` 可运行。
- [ ] `scan`、`finalize`、`prompt`、`invariants`、`compare` 均能显示帮助。
- [ ] `scan` 输出的 `tool_name` 为 `XL-Deai`。
- [ ] `rules.json` 中42条规则编号连续，无重复。
- [ ] `detection_policy` 的14+14+14分类覆盖全部规则。

## 4. 文档

- [ ] README 的命令与当前 CLI 参数一致。
- [ ] README 的目录结构与实际仓库一致。
- [x] 安装示例已使用 GitHub 账号 `Kianax` 和仓库名 `XL-Deai`。
- [ ] 文档明确说明“不判断作者身份，不保证通过检测器”。
- [ ] 文档没有承诺尚未实现的功能。
- [ ] 新增或修改的说明文字已用 XL-Deai 复查，确认没有明显模板腔或空泛套话。

## 5. 安全与隐私

- [ ] 仓库不包含 API Key、Token、Cookie、私钥。
- [ ] 仓库不包含本机绝对路径、用户名、内部项目路径。
- [ ] 仓库不包含未获授权的原文、客户资料或个人数据。
- [ ] 测试数据不含真实个人信息。
- [ ] `.env`、日志、临时文件均未进入 Git 索引。

## 6. Git 与发布

```bash
git init
git add .
git status --short
git commit -m "Release XL-Deai 0.2"
git tag v0.2
```

- [ ] `git status` 中没有备份文件、缓存、扫描结果或 ZIP。
- [ ] 提交内容和 README 一致。
- [ ] 版本号 `0.2` 与 `SKILL.md`、`rules.json`、脚本输出一致。
- [ ] 发布包解压后可直接运行，目录层级没有多套一层。
- [ ] GitHub 仓库描述、Topics 和默认分支已填写。
- [ ] 发布说明写明规则数量、Python 版本和已知限制。
- [ ] 如需发布 Release，附 `XL-Deai-0.2.zip` 和 SHA-256校验值。

## 7. 发布后

- [ ] 从全新目录克隆仓库，重新安装并跑一次 `scan`。
- [ ] 确认 Skill 宿主能识别 `XL-Deai`。
- [ ] 记录首个版本的已知问题和下一版计划。
