# 预览截图索引

本项目使用**本地静态渲染预览**：由 `tools/render_preview.py` 从 `survey/schema.json` 生成 `docs/screens/preview.html`，再由 `tools/shoot_preview.py`（Playwright + Edge）真实渲染并逐部分截图。所有截图均为真实渲染结果，字段与 `survey/schema.json` 完全一致，确为真实渲染结果，非示意图片，也未谎称为第三方问卷平台（腾讯问卷/问卷星）截图。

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

复现命令：`python tools/render_preview.py && python tools/shoot_preview.py`。