# 隐私评审（不采集企业名称、姓名与任何联系方式）

## 1. 结论
本问卷为**匿名问卷**：不采集企业名称、个人姓名、电话/手机号、邮箱、微信/QQ 等任何联系方式，也不采集地址、证件号等直接标识。所有题目均为区间/类别/评分/开放文本，开放文本仅用于改进建议与补充说明，不作身份识别用途。

- 禁采字段集合（forbidden_fields）与全部题目实际字段集合的交集判定：**空（∅）**（validator 断言 `禁止字段集合 ∩ 实际字段集合 = ∅`）。
- 禁采字段清单：`company_name`, `company`, `name`, `full_name`, `phone`, `mobile`, `tel`, `email`, `wechat`, `weixin`, `contact`, `contact_info`, `address`, `id_card`, `身份证`。

## 2. 逐题字段 → 采集内容 → 用途（无身份标识证明）

| 题号 | 字段名 | 题型 | 采集内容 | 是否身份标识 |
| --- | --- | --- | --- | --- |
| Q01 | `industry` | single | 贵司所属行业（仅用于分组统计，不收集企业名称） | 否 |
| Q02 | `employee_size` | single | 贵司员工规模区间 | 否 |
| Q03 | `tenure` | single | 入驻本空间的年限区间 | 否 |
| Q04 | `onsite_headcount` | single | 在空间内日常办公的人数区间 | 否 |
| Q05 | `sat_reception` | scale | 请对「前台接待」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q06 | `sat_environment` | scale | 请对「空间环境」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q07 | `sat_facilities` | scale | 请对「设施设备」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q08 | `sat_network` | scale | 请对「网络」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q09 | `sat_meeting` | scale | 请对「会议服务」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q10 | `sat_cleaning` | scale | 请对「保洁」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q11 | `sat_security` | scale | 请对「安保」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q12 | `sat_repair` | scale | 请对「报修响应」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q13 | `sat_events` | scale | 请对「活动」的满意度打分（1=非常不满意，5=非常满意） | 否 |
| Q14 | `sat_manager` | scale | 请对「会员经理服务」的满意度打分（1=非常不满意，5=非常满 | 否 |
| Q15 | `nps_score` | scale | 您向同行企业推荐本会员空间的可能性有多大？（0=完全不会推荐 | 否 |
| Q16 | `resource_types` | multi | 您希望本平台帮助对接哪些资源类型（可多选） | 否 |
| Q17 | `obtained_past_12m` | single | 过去 12 个月内，您是否通过本空间获得过资源对接机会？ | 否 |
| Q18 | `obtained_effect` | single | 若上一题选择「是」，请评价最近一次对接的效果 | 否 |
| Q19 | `event_frequency` | single | 过去一年您参加本空间活动的频次 | 否 |
| Q20 | `event_preferred_types` | multi | 您偏好哪些类型的活动（可多选） | 否 |
| Q21 | `event_preferred_time` | multi | 您希望活动安排在哪些时段（可多选） | 否 |
| Q22 | `content_interest` | multi | 您对以下内容形式感兴趣的是（可多选） | 否 |
| Q23 | `uses_miniprogram` | single | 您是否使用过本空间的微信小程序会员端？ | 否 |
| Q24 | `miniprogram_functions` | multi | 您在小程序中最常用的功能（可多选） | 否 |
| Q25 | `desired_online_services` | multi | 您希望未来可在线上办理的事项（可多选） | 否 |
| Q26 | `renewal_intent` | single | 您的续约意向如何？ | 否 |
| Q27 | `renewal_factors` | multi | 影响您续约决策的主要因素（可多选，最多选 3 项） | 否 |
| Q28 | `open_improve` | text | 您认为本空间最需要改进的一点是什么？（选填） | 否 |
| Q29 | `open_other` | text | 还有什么想对我们说的？（选填） | 否 |
| Q30 | `callback_willingness` | single | 如后续希望由会员经理就资源对接与您进一步沟通，是否愿意接受线 | 否 |

## 3. 资源对接诉求的匿名化处理
C 部分询问「希望对接的资源类型」「过去 12 个月是否获得对接及效果」，只采类型与程度，**不询问企业名称**，分析时按区间/类别聚合，单条响应不可回溯到具体企业。行业维度（Q01）仅取类别，用于统计分组。

## 4. 回访机制
G 部分 Q30（`callback_willingness`）为**可选**题，仅记录「愿意 / 暂不需要」。选择「愿意」的会员由会员经理通过既有会员档案在线下联系，**问卷本身不收集任何联系方式**，因此不在问卷数据中留存可识别信息。

## 5. 数据使用
结果仅用于统计分析与服务改进；按行业、规模、入驻年限等区间聚合输出，不输出单家企业可识别信息。无第三方数据出境 SDK。
