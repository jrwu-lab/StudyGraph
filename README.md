# 研知 StudyGraph

**题目里没写“切比雪夫不等式”，按定理名还能找到它吗？**

研知把 PDF、Word、图片和笔记整理成可追溯的学习单元。搜索一个考点，从题干开始读，展开原解，核对命中位置，再把错题放进自己的复习清单。

[**在线体验检索实验室 →**](https://jrwu-lab.github.io/StudyGraph/)　·　[观看 58 秒实机演示](https://jrwu-lab.github.io/StudyGraph/#movie)　·　[下载 MP4](docs/media/walkthrough.mp4)　·　[安装与运行](guide/setup.md)　·　[复现实验](guide/evaluation.md)

[![研知学习工作台，中央展示题干和解答，右侧展示知识网络](docs/media/workspace.png)](https://jrwu-lab.github.io/StudyGraph/#movie)

> **在线体验**在浏览器回放四份原创资料的 20 条预计算查询。无需注册，支持对比排名、点选节点、展开原解和临时错题清单。**Windows 本地版**提供实际文件导入、OCR、实时检索、持久化学习记录与可选模型问答。两者均可在不提供云端密钥的情况下体验。

## 先试这三次搜索

| 搜索 | 真实难点 | 研知如何处理 |
| --- | --- | --- |
| 切比雪夫不等式 | [题目和解答](examples/考研数学%20·%20概率论.md)都没有定理名 | 联合识别均值、方差和偏离概率界，显示“推断考点”及原因，允许确认和移除 |
| 方向向量 | 关键词只在[第二节解答](examples/考研数学%20·%20线性代数与几何.md)中 | 先命中片段，再回到关联题干。保留原文位置和手动修正入口 |
| 红黑树的删除操作 | [数据结构示例](examples/计算机408%20·%20数据结构.md)有树的题目，却没有删除算法 | 证据不足时停止资料问答。用户可以单独选择直接向模型提问 |

## 从检索到复习

<table>
<tr><td width="52%"><img src="docs/media/graph.gif" alt="录屏节选，拖动知识节点并缩放画布" width="390"></td>
<td>

**围绕当前题目展开关系**

点按考点或来源回到相应条目。图中的边来自同一学习单元、共享标签及文档结构。不同资料之间先检查科目兼容性。图可拖动、缩放、复位，正文保留在主阅读区。

**把复习动作放在题目旁边**

写私人批注、记错题、标记掌握或加入当天计划。侧栏同步任务状态。邀请同学查看资料时，各自保留自己的学习记录。

</td></tr></table>

<details>
<summary><b>展开截图画廊</b>　资料、证据、跨科目检索、模型与复习</summary>

| 进入本地学习空间 | 导入与科目推荐 |
| --- | --- |
| ![登录界面](docs/media/welcome.png) | ![资料列表](docs/media/library.png) |
| 核对命中依据 | 通过解答找原题 |
| ![检索依据](docs/media/evidence.png) | ![方向向量](docs/media/geometry.png) |
| 数据结构与知识网络 | 复习计划与侧栏任务 |
| ![层序遍历](docs/media/computer.png) | ![复习计划](docs/media/review.png) |
| 可选模型服务 | 资料中没有可靠依据 |
| ![模型选择](docs/media/models.png) | ![证据不足](docs/media/missing.png) |

录屏使用独立演示账号和仓库内的原创资料。画面按操作剪辑，增加了光标标记及中文字幕，无音频。实际导入用时与硬件、文件大小和 OCR 工作量有关。未调用付费模型。

</details>

## 工作原理

```mermaid
flowchart LR
    A[PDF / DOCX / 图片 / 文本] --> B[版面解析与 OCR]
    B --> C[来源片段与科目建议]
    C --> D[题解关联和考点推断]
    C --> E[MiniLM 多窗口编码]
    Q[用户查询] --> F[账号与文档范围]
    F --> G[BM25 与向量排序]
    E --> G
    D --> H[融合与证据判断]
    G --> H
    H -->|有依据| I[原题 · 原解 · 来源]
    H -->|不足| J[提示并等待选择]
    I --> K[个人知识网络与复习记录]
    I --> L[可选资料问答]
    J -->|主动选择| M[独立模型提问]
```

- **解析和索引**　pdfplumber 处理 PDF 文本与版面，lxml 读取 Word 段落及嵌图，RapidOCR 识别图片。保留可核查的位置、原图和转写。多模态输入在文本层汇合，当前没有训练视觉语言模型。
- **召回与排序**　NumPy 实现 MiniLM 的 CPU 前向计算。384 维向量与片段保存在 SQLite。当前在可见资料内精确计算相似度，再结合词项排名、短语和考点证据排序。
- **知识网络**　题解归组和标签在后端派生，浏览器按所选学习单元构图。图用于学习导航，检索过程没有依赖图数据库或多跳图推理。
- **模型与数据边界**　FastAPI 只监听本机。可选本地 Qwen 或自行配置 DeepSeek、通义千问、豆包。云端资料问答发送前展示内容，排除私人批注和其他用户共享的资料。Markdown 和公式由本地资源渲染。

[设计与算法](guide/architecture.md) · [接口与操作说明](guide/usage.md) · [隐私、限制及第三方组件](guide/privacy.md)

## 小规模可复现实验

[四份原创示例](examples/) → 21 个原始片段 → 12 个学习单元。16 条有答案查询，另有 4 条库外查询。以下是对同一批候选按不同方式排序、按学习单元去重后的结果。

| 排序方法 | 首位命中 Hit@1 | 前三命中 Hit@3 | MRR |
| --- | ---: | ---: | ---: |
| BM25 | 14 / 16 | 15 / 16 | 0.922 |
| MiniLM 向量 | 13 / 16 | 15 / 16 | 0.884 |
| 混合排序与考点规则 | 16 / 16 | 16 / 16 | 1.000 |

**排名第一也可能无法展示。** 混合排序中，14 / 16 条通过证据判断，另两条口语化查询被拦下。四条库外查询均提示证据不足。这组数据用于回归和讲解，不能代表通用准确率、OCR 表现或大模型答案质量。[查看逐例分析与测试命令](guide/evaluation.md)

## 本地运行

推荐 Windows 10/11 x64、Python 3.12。以下命令在 PowerShell 中执行。首次安装需要网络和约 0.5 GB 的检索模型下载空间，另需 Python 依赖的空间。

```powershell
git clone https://github.com/jrwu-lab/StudyGraph.git
Set-Location StudyGraph
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_models.py
.\.venv\Scripts\python.exe launch.py
```

浏览器打开后创建本地账号，导入 `examples` 下四个 Markdown 文件。等待资料就绪，在搜索框输入“方向向量”并按回车。要使用本地生成模型，请另行安装 [Qwen 与 llama.cpp](guide/setup.md)。仅体验静态页面可直接双击 `docs/index.html`。

## 代码导航

| 想了解什么 | 从这里读起 |
| --- | --- |
| 文档如何转成可检索片段 | [pipeline.py](pipeline.py) · [layout.py](layout.py) · [baseline.py](baseline.py) |
| 哪些线索让题干与解答成为一组 | [pairing.py](pairing.py) · [study.py](study.py) |
| 怎么编码、排序、判断证据 | [encoder.py](encoder.py) · [retrieval.py](retrieval.py) |
| 账号、数据表与回答路由 | [core.py](core.py) · [app.py](app.py) · [cloud_models.py](cloud_models.py) · [local_llm.py](local_llm.py) |
| 工作台、关系图、公式展示 | [web/desk.js](web/desk.js) · [web/network.js](web/network.js) · [web/answers.js](web/answers.js) |
| 如何复现在线数据 | [benchmark.py](benchmark.py) · [docs/](docs/) |

本项目定位为个人学习与工程实践。请在可信本机使用，避免将服务直接暴露到公网。仓库未附个人学习资料、运行数据库、模型权重或云端凭据。项目尚未指定代码许可，第三方组件保留各自许可。
