# 工单智检 · 制造业质量异常分析助手

**[在线试用](https://weilailaihe.github.io/workorder-qc/)**　·　[90 秒演示](https://weilailaihe.github.io/workorder-qc/video.html)　·　[五种读表方法与复测记录](docs/bench.md)　·　[下载源码](https://github.com/weilailaihe/workorder-qc/archive/refs/heads/main.zip)

模型把 20.004 mm 判在公差内，图纸下限却是 20.005 mm。工单智检把这 1 微米的差异追溯到原表，再记录同一张工单上的两次复测。

## 5.0　换刀后的第一件，轴径超了 5 微米

**[打开协作分析](https://weilailaihe.github.io/workorder-qc/flow.html)**　·　[运行实时版与复核方法](docs/flow.md)　·　[分组结果](docs/report5.json)　·　[新工单与失败记录](docs/retest5.json)

选择 S1206 第一行，核对 99.810 mm 与上限 99.805 mm。按顺序查看检验员缺证清单、工程师的反证试验、8D 草稿与独立审核。最后点 **交给工程师复测**，原始测点和审核意见会一起进入复测台。第三行也超差，需另行核查。

公开网页使用脱敏回执回放，可本地读表、试算、复测和导出。要分析自己的新工单，请在本机启动 `app/studio.py`。授权后，四个角色通过 OpenCSG 主站按步骤协作，检查失败会中止交接。质量主管保留决定权。

| 要核实的问题 | 实测结果 | 可以检查的证据 |
| --- | --- | --- |
| 两家一起读表有何代价？ | 1,200 张合成表共 4,800 行，双读正确 3,967 行、待核 833 行，样本内未见错收。留出的 360 张上，双读与千问单读相同。 | [逐表读数](docs/forms5.json) |
| 审核模型会误报吗？ | 144 份合成报告中，144 个预设错段全部检出。5 份多标了 8 段，139 份与预设完全相符。 | [报告与审核标注](docs/reviews5.json) |
| 工单会在哪一步停下？ | 在预先固定的 60 例中，47/50 形成待核稿，10/10 必须停止的输入均被拦截。另 3 例因条件句被误拦，后续改由系统锁定审批状态。 | [分轮过程](docs/retest5.json) |

这些结果衡量合成输入上的读数、审核和流程完成情况。真实工厂的漏检率、根因正确率与工时收益尚未验证。下文保留早期版本的独立对照。

## 4.0　检验员、工程师和质量主管如何核实同一条证据

打开[在线复核台](https://weilailaihe.github.io/workorder-qc/)，从首屏点 **查看换刀记录，追查原因**。切换六类模拟异常，查看每条假设需要的证据。进入 **审查 8D**，点 **插入三处矛盾**，核对虚构的 100 件复检和签字记录。可下载修订稿。在线页回放脱敏响应，本机版另有主管授权的实时复核。

**千卡对照** 展示一个多数票失效的例子。1,000 张合成单点卡上，双读一致时 611 张正确，389 张转人工，未出现错收。分歧时追加 Max 多读对 33 张，却把反光卡 K0261 的 16.768 抄成 16.763。现场请查原件。

[读表与报告评测细节](docs/audit4.md) · [逐卡结果和用量](docs/audit4.json) · [六类工单和模型回复](docs/cases4.json) · [复算脚本](scripts/test_audit.py)

## 现场复核和既有对照

1. **当场读表**　打开「识别新表」，使用 [R00 轴套首检单](docs/R00.jpg) 或上传自己的四列数字图。公开页面在浏览器中推理，不上传图片。授权的本机版可按需追加 OpenCSG 主站模型。
2. **试一次退回**　在「一微米案例」转入 8D，提交异常、填入模拟复测记录、送审。主管退回后再次填入模拟记录并送审。检查原值、复测值和退回理由。
3. **核查模型会怎样出错**　打开「验证记录」。72 张模拟表的 432 行中，DeepSeek 单读 3 行错读、39 行转人工。双读降至 1 行错读，转人工增至 50 行。两家模型同时把 R44 的 30.606 读为 30.605。另有 [36 张低对比度留出样本](docs/hold.json)。

[本机部署与费用](docs/bench.md) · [数据与许可](NOTICE.md) · [跨工位验证](docs/validation.md) · [原版千点对照](docs/reader.md) · [字幕](media/demo.srt)

## 90 秒演示

[在线播放与章节跳转](https://weilailaihe.github.io/workorder-qc/video.html) · [下载 MP4](media/demo.mp4)

> 本项目提供在线体验和本地原型。数据来自公开工业数据集、合成工单和脱敏技术测试。系统只辅助复核，产品放行与根因确认由质量人员负责。

## 早期原型与补充实验

直接下载[演示视频](media/demo.mp4)即可观看。若 GitHub 未显示播放器，请在文件页点击 **Download raw file**。解压仓库后，还可直接用浏览器打开 [跨工位复核页](app/transfer.html) 查看各工位结果。创建工单需要启动本地应用。

推荐 Python 3.13。以下命令在仓库根目录执行。

```powershell
# Windows PowerShell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r app/requirements.txt
.\.venv\Scripts\python.exe -X utf8 app/local_trial.py
```

```bash
# macOS / Linux
python3 -m venv .venv
.venv/bin/python -m pip install -r app/requirements.txt
.venv/bin/python -X utf8 app/local_trial.py
```

启动后浏览器自动打开本机试用页。试用模式禁用在线推理，使用独立 SQLite 数据库。按 Ctrl+C 停止服务。

| 入口 | 操作 | 观察重点 |
| --- | --- | --- |
| [案例回放](http://127.0.0.1:5189/replay) | 跟随演示检查尺寸异常 | 区分模型原答、程序复算和人工处置 |
| [工单台](http://127.0.0.1:5189/) | 输入下方样例并复核，查看 8D 草稿 | 原始测量值可追溯，缺少验证证据时阻止结案 |
| [跨工位验证](http://127.0.0.1:5189/transfer) | 展开优先队列外的异常，生成模拟工单 | 排序靠后的样本仍需复核 |
| [测试记录](http://127.0.0.1:5189/audit) | 查阅模型调用及样本对照 | 既看正确案例，也看漏检和误报 |

```text
产品：轴套  批次：YC-045  工序：精加工  不良数：2件
外径 20.00±0.05 mm，实测 20.08 mm。
```

## 如何验证

在已安装上述依赖的 Python 环境中运行以下命令。还需将 Node.js 22 或更高版本加入 PATH，无需安装 npm 包。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 scripts/verify.py
```

macOS / Linux 使用 `.venv/bin/python -B -X utf8 scripts/verify.py`。脚本把程序复制到临时目录，清除模型配置后检查公差边界、复核与结案约束、记录一致性、机床留出结果等，并解析 12 个页面的脚本。运行时无需 API 密钥。追加 `--report` 可重新生成 [94 项检查记录](docs/test-results.txt)。检查数和业务准确率是两种不同指标。

### 换一台机床，先看哪批记录？

用两台机床的振动特征训练，在第三台机床上测试，轮换三次。每台设备每道工序按得分取前 20% 优先复核，数量向上取整。基线按振幅偏离程度排序。

| 测试范围 | 总记录 | 优先复核 | 基线找到的异常 | 模型找到的异常 | 队列外异常 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 五道同类工序 | 684 | 143 | 24 / 35 | **30 / 35** | 5 |
| 追加十道未参与训练的工序 | 1,018 | 215 | 14 / 35 | **28 / 35** | 7 |

第一组优先队列里仍有 113 条正常记录。直接迁移到其他图像来源也可能严重漏检。上述结果只能说明复核顺序的效果，不能推算工厂节省的工时。[验证预案](docs/protocol.md) · [分机床数据与失败案例](docs/validation.md) · [跨来源复测和人工计时方案](docs/cross-source.md)

## 模型调用与费用

应用采用 Flask、SQLite、OpenCV 和 scikit-learn。图文分析通过服务端调用 OpenCSG 主站的 `deepseek-v4.1-flash-1017`，接口为 `https://opencsg.com/aigateway/v1/chat/completions`。本地公差复算和振动排序独立运行。

- [两条合成工单](app/platform-main.json)分别测试文字毛刺识别和图文划伤识别，返回 HTTP 200，分别消耗 151 和 341 tokens。
- [复核页](app/audit.html)汇总的 177 条主站记录共使用 60,357 tokens。按当次输入与输出单价估算约 0.171 元，仅覆盖该批请求。实际费用以平台账单为准。
- 公开记录只保留请求号尾码。主站技术记录无法证明盐城赛区主账号绑定或组委会认可。上述两条合成工单单独列示。

如需自行验证主站，请在已激活虚拟环境的终端中进入 `app`，执行 `python -X utf8 verify_live.py`。脚本会先提示确认费用，再按需隐藏输入密钥。需启用在线功能时，仅向本机服务进程提供 `OPC_KEY` 并启动 `python -X utf8 app.py`。只使用获准发送的脱敏材料。切勿提交密钥、个人账号、业务数据库或原始日志。

## 仓库导览

| 路径 | 内容 |
| --- | --- |
| [app/app.py](app/app.py) · [quality.py](app/quality.py) · [engineer.py](app/engineer.py) | 工单服务、公差判定、8D 草稿与复核 |
| [app/gateways.py](app/gateways.py) · [check_binding.py](app/check_binding.py) | 网关配置及调用记录核对 |
| [app/station.py](app/station.py) · [test_transfer.py](app/test_transfer.py) | 跨机床排序与留出结果复验 |
| [docs](docs) · [scripts](scripts) · [media](media) | 验证报告、回归脚本和演示视频 |

生成式 AI 用于辅助开发、测试案例设计和文案整理。应用内模型输出作为缺陷线索和整改草稿，演示采用合成语音。公开仓库包含运行和回归所需的样本、特征及结果，复现全量训练需从[原始来源](NOTICE.md)另取完整数据。
