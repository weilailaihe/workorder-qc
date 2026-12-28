# 工单智检 7.1　评审复核指南

## 90 秒看完一张单

[工作台](https://weilailaihe.github.io/workorder-qc/desk7.html) · [浏览器操作录屏](https://weilailaihe.github.io/workorder-qc/video.html) · [逐步回放](https://weilailaihe.github.io/workorder-qc/desk7.html#trace) · [失败样本](https://weilailaihe.github.io/workorder-qc/evidence7.html)

1. 先试轴套读数。20.004 mm 比下限 20.005 mm 小 1 μm。改到下限仍需核对边界，改成 20.015 mm 再比较。该题来自早期读表案例。
2. 在“调用证据”内核对表图 S1206。点击“独立复算”，比对原图上的列序及异常行。选“阀体 · 漏行补写”，核对首次错误和补写结果。公开工作台的导入只比对原图字节，不向云端发请求。
3. 回到 YC-007。签收后故意保持首轮风险读数送审，主管只能退回。用不同的记录号提交第二轮，区间均在限内时才能归档。打开 8D 报告回查两轮量具及意见。录屏使用浏览器自动化操作，时间经剪辑，不用作耗时实验。
4. 在看板切换工位。把每月采用量从 210 调到 300，比较回本门槛。在图像验证页调整筛查阈值，观察优先队列和延后队列中的异常数。任何队列都需人工确认。

## 架构与分工

```mermaid
flowchart TD
  Web[公开静态页面] --> Replay[脱敏记录和模拟工单]
  Web --> Image[浏览器内钢板纹理分析]
  Local[本机登录] --> Role[独立账号与服务端角色检查]
  Role --> Input[首检表或手工测点]
  Input --> Search[工位与事件检索]
  Search --> Read[图表双读或手工输入]
  Read --> Calc[整数微米复算]
  Calc --> Gate{检验员确认}
  Gate -->|停止或超时| Stop[停止后续调用]
  Gate -->|继续| Inspect[检验补证]
  Inspect --> Engineer[工艺假设及反证]
  Engineer --> Draft[起草八段报告]
  Draft --> Review[独立审核与首检证据核查]
  Review -->|未通过| Stop
  Review -->|可送审| Order[检验员建单]
  Order --> Process[工程师签收与复测]
  Process --> Quality{主管核对复测区间}
  Quality -->|退回| Process
  Quality -->|严格在限内且证据完整| Archive[人工归档]
  Order --> Store[(SQLite 工单和版本)]
  Process --> Store
  Archive --> Store
  Store --> Export[备份与台账导出]
  Role --> Budget[单次同意和用量预留]
  Budget --> Gateway[主站或独立配置的社区网关]
  Gateway --> Read
  Gateway --> Inspect
  Gateway --> Engineer
  Gateway --> Draft
  Gateway --> Review
```

检索和复算是确定性程序。千问负责检查、审核，DeepSeek 负责追因和起草。指定版式图片由两者分别读表。六项职责共用两种模型。工单中的资料与审阅权限分开，模型不能替人签批。

## 两笔可复核的核心功能记录

| 模拟输入 | 主站返回与独立核对 | 请求 | 总词元 | 含排队秒数 | 按实验单价估算 |
| --- | --- | ---: | ---: | ---: | ---: |
| [S1206 轴套首检图](input5.jpg) | [两次图片读数、复算、取证及报告](case71-0.json) | 6 | 3,569 | 93.79 | ¥0.008646 |
| 阀体换班首检，534.248 mm，超上限 1 μm | [首次取证缺项、补写和审核](case71-1.json) | 5 | 3,233 | 79.72 | ¥0.008732 |

这两单属于端到端样本中的前两单，不另计样本。回执保留模型、UTC 时间、HTTP 状态、请求尾号、输入输出词元、费用估算和处理结果。scripts/check71.py 把 11 个尾号与原始脱敏台账逐项对齐。实际券抵扣以账号账单为准，不公开账户或明细标识。报名、券抵扣与赛事平台认定需分别核实。

## 测试解读

- 原有首批 140/160 与另一批 77/80 的 Wilson 95% 区间分别为 81.48%～91.76%、89.55%～98.72%。题目由固定种子生成，两批采用不同的排队和重试条件。未验证跨企业迁移或根因真实性。原付费调用来自 7.0，新增人工核对节点在 7.1 用模拟网关做端到端回归，没有追加付费。
- 审核对照使用已有 DeepSeek 回复。[首次和规则复核](audit71.json) 与 [缺失项补查](retry71.json) 分开保存。先按原分组审核。仅缺少有效返回时调用另一顺序的已存回复，已有合法答案不得替换。模型加规则首次为 192/200，倒序为 196/200。两方向补查后均为 196/200。四份仍缺结果，记失败。规则已接触模板，不能当作新盲测或线上单次通过率。40 份单独审核仅 34 份完全匹配。
- 线束重测使用上版同一批 300 张图，按类别及文件名中的时间排序，每类连续分为五折。每折从训练中移除相邻两张，仍可能存在同源相似图。断股仅判对 21/68，正常件判对 124/133，散股 78/99。优先复核得分低于 0.70 或被判异常者，仍会把 6 张异常图排到后面。不能据此自动放行。
- 计时仅覆盖逐行找错。每个匿名编号 12 题，按奇偶编号交换先后，导出保留错误、中断和修改次数。现场验证须补计取证、二次复测及返工。回本估算基于假设，未取得完整工时实测。

## 离线验收

先按[部署文档](workflow7.md)安装依赖。以下检查不需要密钥或充值。

```sh
python -B scripts/check7.py
python -B scripts/replay7.py
python -B scripts/check71.py
python -B scripts/replay_batch71.py
```

浏览器流程验收见 [工作流](../.github/workflows/journey.yml)。在隔离的 Chromium 环境测试 390 像素宽度下的六个入口，录制桌面端示例图导入、回执核对、首轮拦截、二次审批、统计和测算。脚本只操作本地静态演示。要复核线束结果，可另行取得 [Stripped Wire Dataset](../NOTICE.md) 对应压缩包，运行 `python scripts/wire71.py wires.zip`。默认不覆盖记录。
