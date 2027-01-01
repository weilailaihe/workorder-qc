# 工单智检 v16.0

面向中小制造企业的首件检验与 8D 报告复核助手　·　OpenCSG 开放引力 OPC 先锋挑战赛（盐城站）

[打开交互演示](https://weilailaihe.github.io/workorder-qc/experience16.html)　[90 秒视频](https://weilailaihe.github.io/workorder-qc/video.html)　[下载 10 页 PPT](https://raw.githubusercontent.com/weilailaihe/workorder-qc/main/media/Workorder-QC-v16.0.pptx)　[逐单查错](https://weilailaihe.github.io/workorder-qc/audit16.html)　[复核方法](docs/acceptance16.md)

[![模拟首检单 016，实测比下限低 1 微米，常规模型判为限内。点击观看演示](docs/cover16.jpg)](https://weilailaihe.github.io/workorder-qc/video.html)

## 低于下限 1 微米，为什么模型判为限内？

模拟首检单 016 的 M01 公称尺寸为 18.075 mm，下偏差为 −0.026 mm。两次模型调用都读出了 18.048 mm，常规模式将其判为限内，深度思考判为越限。程序按整数微米计算出 **18,048 − 18,049 = −1 μm**，给检验员留下了可以回查的算式。

1. 在[首检体验](https://weilailaihe.github.io/workorder-qc/experience16.html)把实测值增加 1 μm。此时恰好触限，按本次演示的处置规则仍需隔离复测。实际处置须遵从企业检验规程。
2. 模拟两份抄件同时误读。只有找到独立的量具记录或重新测量，才能进一步排查共同错误。原件本身有误时，程序无法仅靠复算发现。
3. 打开 8D 纠正措施。对“先申请复查主轴，定位工装昨天换过了”，工程师须给后半句补交记录。主管对照原句和凭证决定是否退回。
4. 在[测试明细](https://weilailaihe.github.io/workorder-qc/audit16.html)查看待核报告、切换修订前的参考、检查历史错例。两页均支持下载后离线查看。演示页回放脱敏回执，在浏览器内重新计算，不发送用户资料。

## 模型用在什么位置

通过 OpenCSG 官方网关调用 `hackathon/DeepSeek-V4.1-Flash-1214`。在授权模式下，质量主管逐单确认后，服务端可发送必要的脱敏文本，核对首检抄件和 8D 陈述。程序绑定点号、单位与原文，检查测量结论和执行凭证。网页不携带凭据。放行、签字和整改验收始终由人负责。

|同一批 152 张模拟文本表|与参考一致的测点|应复测却判为限内|接口中位耗时|估算模型费 / 表|
|---|---:|---:|---:|---:|
|常规模式直接判定|888 / 1,216|153 / 638|6.48 秒|¥0.001424|
|深度思考直接判定|1,216 / 1,216|0 / 638|23.76 秒|¥0.004928|
|常规读数 + 整数微米复算|1,216 / 1,216|0 / 638|6.48 秒|¥0.001424|

第三行复用第一行回复。费用按调用时段单价和用量估算，未扣优惠券。与深度思考相比，同批表单的平均模型费低 **71.1%**。接口耗时不含复算、网络重试及人工核对。原计划 256 张表，因连接中断等原因，仅 152 张两边均有效。全部状态、未配对结果和缺测值见[逐表回执](docs/evidence16/measurements.json)及[重算统计](docs/evidence16/recount.json)。这项比较无法推出现场照片识别率、节省工时或合格放行率。

## 报告复核表现

下表按版本列出冻结程序与可选本机模型参与的 8D 复核结果。整单匹配要求风险段号完整相同，严格匹配另要求没有待核段。各组分别统计。

|题组|份数|整单匹配|严格匹配|待核|少报|多报|
|---|---:|---:|---:|---:|---:|---:|
|自建用例（修订参考）|2160|2160（100.0%）|2152（99.6%）|8|0|0|
|六轮历史回归|1200|1191（99.25%）|1158（96.5%）|36|0|9|
|上版 M · 跨写法弱标签|1366|1196（87.6%）|1049（76.8%）|169|99|71|

自建题参与了开发，考查已定义的规则和边界。历史回归是看过的旧题。当前 N 版的跨写法测试已中止，未计入成绩。该行沿用上版 M 的完整记录，使用两种模型意见相同的弱标签，仍有分歧，不能代表独立盲测或真实工厂准确率。[明细与原始标注](docs/acceptance16.md)保留了修订前后的口径、待核及少报情况。

## 运行与复核

**只看演示**　打开 [experience16.html](docs/experience16.html) 或 [audit16.html](docs/audit16.html) 的在线版本。也可下载原文件放在同一个目录后双击打开。视频有[章节和文字稿](https://weilailaihe.github.io/workorder-qc/video.html)，另附 [MP4](media/demo.mp4) 和 [SRT](media/demo.srt)。

**运行本机工作台**　使用 Windows、Python 3.12 或 3.13，在项目根目录安装依赖并启动。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app\requirements.txt
.\.venv\Scripts\Activate.ps1
.\start16.cmd
```

打开 <http://127.0.0.1:5197/>，用启动窗口显示的对应临时口令进入检验员、工程师或主管工作台。数据写入本机用户目录。默认关闭外部模型。无需本机大模型即可使用表格核对和八段初筛。本机完整推理另需匹配的模型及运行库，详见[环境说明](docs/acceptance16.md#本机与联网模式)。此单站原型不应直接暴露到公网。

**核验公开结果**　以下均不会发起付费请求。保留正常断言模式。执行前请按上文安装 Python 依赖，网页检查另需 Node.js 22。

```text
python -B -X utf8 scripts/recount16.py
python -B -X utf8 scripts/verify16.py --inputs
python -B -X utf8 scripts/verify16.py --inputs --replay
node scripts/check-tour16.cjs
node scripts/check-audit16.cjs
```

前两项分别重算配对记录及核对公开输入。第三项重新执行可由程序独立判断的报告，遇到需要本机模型的 32 份单独列出。网页测试比对嵌入的原表、回执、段号和计算边界。

## 交付范围与披露

- [服务端](app/server7.py) · [抄件校验](app/transcript16.py) · [整数微米换算](app/measurement16.py) · [8D 核证](app/contest16.py) · [调用计量](app/meter7.py) · [公开样例](scripts/fixtures16) · [代码清单](freeze14.json)。
- [真实调用样例](docs/evidence16/workstation.json)来自研发阶段的模拟工单。当前版本增加了约束检查。对最终代码的离线测试、历史回放与真实平台请求分别标注。专用券账单已核实，项目主账号绑定和赛区认定以主办方记录为准。
- 生成式 AI 用于开发、测试设计、生成模拟语料、辅助标注、文本审核和演示材料制作。录音为本机合成语音。所有工单演示均采用模拟数据。尚无独立工厂工时试验或收益证明。
- [数据、模型和许可说明](NOTICE.md) · [早期功能演练](https://weilailaihe.github.io/workorder-qc/legacy16.html)。保留旧版验证依赖供复核，早期页面的样本与本版分开统计。
