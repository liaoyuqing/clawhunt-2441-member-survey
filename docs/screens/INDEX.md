# 预览截图索引

本目录有两类截图，来源、用途与取证方式不同，分开说明，不混用、不把渲染图标注成平台截图。

## 一、平台内真实截屏：问卷星导入（wjx-01..wjx-05）

`docs/screens/wjx/wjx-01.png` 至 `wjx-05.png` 是**在问卷星平台内真实完成文本导入后截取的界面**，拍摄于 2026-12-02 15:31–15:33，使用平台普通账号。取证路径：

问卷星站点 → 登录 →「创建问卷」→「导入文本」（页面标题为「复制 word 文本」）→ 在左侧文本框粘贴 `survey/item_bank_wjx.txt` 全文 → 右侧实时显示识别结果 → 点「确定导入」→ 进入问卷编辑页。

逐张对应关系：

| 截图文件 | 平台路径与位置 | 内容 |
| --- | --- | --- |
| `wjx/wjx-01-import-text-recognized-q1-q2.png` | 问卷星 › 创建问卷 › 导入文本（左侧粘贴框 + 右侧识别结果） | 左侧粘贴 `item_bank_wjx.txt` 全文，右侧实时识别出第 1–2 题；选项以 `A.` `B.` 字母点号前缀列出，「信息技术 / 互联网」未被拆行 |
| `wjx/wjx-02-import-text-scale-questions.png` | 同上，识别结果滚动至下半部分 | 第 8–11 题量表题被识别为带 A–E 五档选项的单选题 |
| `wjx/wjx-03-import-success.png` | 同上，点「确定导入」之后 | 平台弹出「生成成功！」提示 |
| `wjx/wjx-04-editor-preview-cover.png` | 问卷星 › 问卷编辑页（导入完成后） | 封面：标题「会员空间满意度、NPS 与资源对接诉求调研（匿名）」、问卷说明与第 1 题 |
| `wjx/wjx-05-editor-preview-q1-q2.png` | 同上，编辑页继续下翻 | 第 1–2 题选项完整、顺序与 `survey/schema.json` 一致 |

**覆盖范围（如实说明）**：这 5 张证明「文本可被问卷星识别、导入成功、导入后题目结构与选项正确」，对应 AC4 要求的问卷平台预览截图。**它们未覆盖 Q17→Q18 的跳转行为**：文本导入本身不携带跳转设置，截图里没有出现「Q17 选『是』→ Q18 显示、选『否』→ Q18 跳过」的画面。该跳转的核对方法与预期见 `docs/platform-import-guide.md` 第 3.2 节；跳转两个分支的实际效果由本仓库的两次真人试填在本地答题页覆盖，见 `docs/pilot.md` 与 `docs/pilot/answers-20261202.jsonl`（第 1 次 Q17=是 → Q18 作答；第 2 次 Q17=否 → Q18 未出现）。

## 二、本机同源渲染截图：shot-01..shot-08

`shot-01.png` 至 `shot-08.png` 是**本机同源渲染截图**：由 `tools/render_preview.py` 从 `survey/schema.json` 生成 `docs/screens/preview.html`，再由 `tools/shoot_preview.py`（Playwright + 本机 Edge）真实渲染后逐部分截取。用途是逐题校验**题目类型、选项文本、是否必填、跳转关系**，字段与 `survey/schema.json` 完全一致。

| 截图文件 | 对应区间 | 内容 |
| --- | --- | --- |
| shot-01.png | 卷首 | 问卷标题、匿名说明、题量与预计时长 |
| shot-02.png | A 部分 Q01–Q04 | 企业画像：行业、员工规模、入驻年限、办公人数（不含企业名称） |
| shot-03.png | B 部分 Q05–Q15 | 10 个服务项满意度量表 + NPS（0–10） |
| shot-04.png | C 部分 Q16–Q18 | 资源对接类型、过去 12 个月对接情况、对接效果 |
| shot-05.png | D 部分 Q19–Q22 | 活动频次、偏好类型、时段、内容兴趣 |
| shot-06.png | E 部分 Q23–Q25 | 小程序使用、常用功能、期望线上办理事项 |
| shot-07.png | F 部分 Q26–Q27 | 续约意向与影响因素 |
| shot-08.png | G 部分 Q28–Q30 | 两道开放题 + 可选回访意愿题 |

## 复现命令

```bash
python tools/render_preview.py   # 从 survey/schema.json 生成 docs/screens/preview.html
python tools/shoot_preview.py     # Playwright(Edge) 渲染并逐部分截图
```

`docs/pilot-form.html` 是另一份产物：可真实作答的填写页，供 `tools/pilot_run.py` 驱动做试填计时，不是截图来源。

平台导入的复现步骤、字段映射与导入后必查三处见 `docs/platform-import-guide.md`。
