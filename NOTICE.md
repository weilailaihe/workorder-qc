# 数据来源与使用范围

9.0 可选 OCR 使用 [RapidOCR](https://github.com/RapidAI/RapidOCR) 的 rapidocr_onnxruntime 1.2.3 与 [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) PP-OCRv3 识别权重（Apache-2.0），通过 [ONNX Runtime](https://github.com/microsoft/onnxruntime)（MIT）在本机推理。依赖由用户环境安装，仓库不含对应权重和字体。示例表由项目程序生成，改写笔迹为模拟。演示采用 Windows 本机合成语音，图像源自本项目界面和模拟材料。

以下署名适用于应用、示例数据、截图及演示视频中的对应材料。调整和分析由本项目完成，原作者未对本项目作出背书。

| 来源 | 许可 | 使用方式 |
| --- | --- | --- |
| Davide Pasanisi、Consorzio Intellimech，[Sheet Metal Components with Crack Defects: Labeled Image Dataset for Quality Inspection](https://doi.org/10.5281/zenodo.18731788) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 钣金图像选取、缩放、配对、裁剪及不同光照下的对照测试 |
| Shengquan Jiang、Xiaoyu Wang，[CR7-DET](https://doi.org/10.5281/zenodo.14264153) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 演示图像子集、局部特征、分类和复核结果 |
| M. Buscema、S. Terzi、W. Tastle，[Steel Plates Faults](https://doi.org/10.24432/C5J88N)，UCI Machine Learning Repository，2010 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 原始数据压缩包、示例表格、分类及排序测试 |
| Bosch Research，[CNC Machining](https://github.com/boschresearch/CNC_Machining/tree/d60581d6a3ab6015dcc5488c3d76112bb8e1bcb1) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | 振动信号特征、来源路径、散列与留出评估结果。未打包原始信号 |
| Zureks，[Metal burr.jpg](https://commons.wikimedia.org/wiki/File:Metal_burr.jpg)，Wikimedia Commons | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | 毛刺样例、展示缩放与模型分析 |

其他对照研究使用 [NEU-CLS](https://faculty.neu.edu.cn/songkechen/zh_CN/zdylm/263270/list/index.htm)、[Feng 等的 X-SDD](https://www.mdpi.com/2073-8994/13/4/706) 与 [NHTSA 召回记录](https://www.nhtsa.gov/recalls)。仅提供相应测试结果、标识或统计信息。获取完整数据时请遵循各自来源的使用条件。

上述许可仅适用于对应第三方材料。项目自有代码尚未另行授予开源许可。

## v3.0 本地读表

- [Tesseract.js 6.0.1](https://github.com/naptha/tesseract.js)、[tesseract.js-core 6.1.2](https://github.com/naptha/tesseract.js-core) 和 [eng 语言数据](https://github.com/tesseract-ocr/tessdata_best) 随网页提供，用于浏览器本机识别。数据打包来源为 @tesseract.js-data/eng 1.0.0 的 4.0.0_best_int。[Apache 2.0 许可](docs/ocr-license.txt)。
- 生成器中手写数字来自 [mnist 1.1.0](https://www.npmjs.com/package/mnist) 的分类样本，MNIST 由 Yann LeCun、Corinna Cortes、Christopher J.C. Burges 整理。使用小量数字拼接并缩放，非真实工厂手写单。[包装库 MIT 许可](docs/mnist-license.txt)。
- 轴套、减速器轴、定位销等名称及测点、工时和报价均为模拟示例。脱敏结果只含结构化模型回复、请求尾号和统计字段。

## 6.0 补充说明

- Albert Scheck、Patrick Bründl，[Stripped Wire Dataset v2](https://zenodo.org/records/16686806)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。线束样张、特征和测试结果来自该数据。实验按任务旋转、拼接、缩放及调整对比度。
- 上表 CR7-DET 提供冷轧钢板样图和训练数据。保留单标签文件，按文件内容摘要去重，生成纹理特征、本地分类器和参考拼图。钣金图使用右机位的局部裁剪。原作者未参与本项目评价。
- 计量表、8D 草稿和角色演练均为模拟。公开主站调用记录已裁去凭据、完整请求标识和网络头。模型输出可能包含错误，不用于生产判定或人员归责。

## 7.0 补充说明

- CR7-DET 用于同划分特征比较和 36 张定向困难图测试，Stripped Wire Dataset v2 用于线束困难图与对照。另用东北大学 NEU-CLS 钢材表面图像 150 张做分布差异检查，只发布汇总，不附该数据集。分组和处理见 scripts/vision7.py。
- 360 张排查卡、工单、签批与报告均为模拟，模型回复仅作演示。记录保留用量、时间和回执尾号，去掉完整标识及授权信息。7.0 视频使用原型操作截图。7.1 视频使用本项目 Chromium 自动化操作录屏、字幕与系统合成旁白，经过时间剪辑。线束复盘使用上述 Stripped Wire Dataset 的 300 张图，仅发布逐图摘要和预测。
- 生成式 AI 辅助需求整理、代码、测试、报告和演示制作。应用内用于读表、取证、提出反证、起草和审核。签批属于人工操作。
- 上游数据、字体和依赖遵循各自许可。仓库公开供查看与参赛评审，尚未对项目自有代码另授通用开源许可。

7.2 继续使用上列 CR7-DET 和 Stripped Wire Dataset v2，新增模型参数、分类矩阵、降采样预览及对比度增强的复核试验。NEU-CLS 仅披露汇总。视频为本项目 GitHub Actions 上 Chromium 实际运行的模拟工单录屏剪辑，使用系统合成语音。工单、复测、报告与人物分工为程序模拟。生成式 AI 辅助设计代码、测试材料、文案和演示。模型只收到授权的合成记录或公开图像，回执仅保留短尾号。


8.0 使用相同来源的钢板与线束数据。新增检测表、工单、8D 和排查卡均为程序生成的模拟材料。生成式 AI 参与开发、测试、文案和演示制作。实验范围见 docs/acceptance8.md。

8.1 新增的 strand81-0.jpg 至 strand81-5.jpg 为 Albert Scheck、Patrick Bründl 发布的 [Stripped Wire Dataset v2](https://zenodo.org/records/16686806) 原始图块，按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用。页面旋转、局部放大和标记为本项目新增。实验使用 torchvision ResNet18 冻结特征。预训练权重不随项目发布。线性模型、分组结果和流程测试由本项目生成，见 [复现实验](docs/acceptance81.md)。

## v15.0 本机语义核查

通过 [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE)（MIT）在本机使用 [Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B)（基座 Apache-2.0）Q6_K 量化权重。不在本材料分发量化文件、CUDA 或推理运行库。具体文件摘要由 app/runtime14.py 及 scripts/runtime14.json 核验。演示是项目自制页面，数据来自脱敏历史调用记录和模拟测量表。生成式 AI 用于读表、8D 草稿、语义复核、开发和模拟测试。历史主站模型与本机模型分开统计。

## v16.0 模型与评测

OpenCSG 赛事模型 `hackathon/DeepSeek-V4.1-Flash-1214` 用于模拟文本表、8D 核证联调和合成语言材料。统计基于脱敏回执。本机复核仍使用上述 Qwen 和 llama.cpp 运行方案。开发过程使用生成式 AI 辅助程序实现、测试设计和材料编写。九组受控题公开原始输入和参考。其他组只提供脱敏段号及摘要。跨写法结果来自 M 阶段，本次 N 版未完成该组测试。视频中工单交接画面取自本项目既有工作台演练。演示采用合成语音，无外部音乐。无生产工单、客户资料或工厂收益承诺。
