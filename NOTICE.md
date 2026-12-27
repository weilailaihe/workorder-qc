# 数据来源与使用范围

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
