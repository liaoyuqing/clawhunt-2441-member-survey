# 预览截图索引

## 这些截图是什么

`shot-01.png` 至 `shot-08.png` 是**本机同源渲染截图**：由 `tools/render_preview.py` 从 `survey/schema.json` 生成 `docs/screens/preview.html`，再由 `tools/shoot_preview.py`（Playwright + 本机 Edge）真实渲染后逐部分截取。用途是逐题校验**题目类型、选项文本、是否必填、跳转关系**，字段与 `survey/schema.json` 完全一致。

**本单位未持有问卷星、腾讯问卷账号，因此未提供平台后台的界内截图**，也没有把本地渲染图标注成平台截图。平台导入后的界面需按 `docs/platform-import-guide.md` 的步骤自行复现；如买方提供平台账号，可在 1 个工作日内补交平台后台的导入结果截图。

## 截图清单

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

## 平台界面如何复现

`docs/platform-import-guide.md` 给出了完整步骤：`survey/item_bank_wjx.txt` 从问卷星的「创建问卷 → 导入文本」入口粘贴即可看到平台内的识别预览；导入后需核对三处（题库结构 30 题、Q17→Q18 跳转、25 题必答 / 5 题选答）。腾讯问卷无文本批量入口，需按 `survey/schema.json` 逐题录入。

## 复现命令

```bash
python tools/render_preview.py
python tools/shoot_preview.py
```

`docs/pilot-form.html` 是另一份产物：可真实作答的填写页，供 `tools/pilot_run.py` 驱动做试填计时，不是截图来源。
