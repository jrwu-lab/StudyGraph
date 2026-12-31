# 安装与排查

[回首页](../README.md) · [第一次导入](usage.md) · [查看测试](evaluation.md)

## 选择使用范围

| 目标 | 需要安装 | 数据位置 |
| --- | --- | --- |
| 浏览交互样例、观看视频 | 现代浏览器 | `docs` 中的静态文件 |
| 实时搜索、OCR、学习记录 | Windows x64、Python 3.12、依赖和 MiniLM | 默认位于项目的 `data` |
| 根据资料在本地生成回答 | 上述组件、llama.cpp Windows 版、Qwen GGUF | 本机运行 |
| 根据资料请求云模型 | 实时搜索环境、厂商账号与可用额度 | 用户核对后向所选服务发送问题及预览内容 |

## 安装

在 PowerShell 进入仓库根目录。建议使用全新的虚拟环境，直接调用其 Python 可以避免更改系统执行策略。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe setup_models.py
.\.venv\Scripts\python.exe launch.py
```

脚本仅在所需文件缺失时从 [MiniLM 模型仓库](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/main) 下载 `model.safetensors` 与 `tokenizer.json`，按本次实验使用的 SHA-256 校验。已有同名文件不匹配时会中止。网络受限时可在可访问 Hugging Face 的环境从同一模型仓库取得这两个文件，放入 `models` 再执行脚本核验。若上游更新，请核对文件历史与脚本所列摘要。不要直接换入其他同维度模型，编码过程依赖具体网络结构。

默认入口为 [本机工作台](http://localhost:8797)，自动打开的浏览器可能使用等价的数字回环域名。请一直使用同一入口，浏览器按主机区分 Cookie。按 Ctrl+C 停止服务，也可以在同目录另一个终端使用以下命令。

```powershell
.\.venv\Scripts\python.exe launch.py --stop
```

### 可选的独立空间

```powershell
$env:STUDY_DATA = "data/practice"
$env:STUDY_PORT = "8801"
.\.venv\Scripts\python.exe launch.py --headless
```

- `STUDY_DATA` 相对项目根目录解析，承载数据库和上传副本。多个实例请分别使用不同的数据目录、端口和浏览器配置文件。不要并发写同一套索引。
- `STUDY_MODELS` 指定模型目录，建议使用绝对路径。可供多个隔离的数据目录读取。启动前设置，并在运行安装脚本时使用同一个值。
- `STUDY_PORT` 影响启动与停止命令。需要启动页面时取消 `--headless`。
- 默认首次注册会接收尚未归属账号的预导入资料。空目录没有预导入数据。请勿直接接入他人的数据库。

## 可选本地问答

1. 从 [Qwen 官方 GGUF 仓库](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) 获取 Qwen2.5-1.5B-Instruct 的 Q4_K_M 单文件，放到 `models/qwen.gguf`。
2. 从 [llama.cpp 发布页](https://github.com/ggml-org/llama.cpp/releases) 选择匹配机器的 Windows x64 CPU 包，把可执行文件与相应 DLL 一起解压到 `models/llama/`。确认 `models/llama/llama-server.exe` 存在。
3. 重启研知，选择本地 Qwen。首次提问会加载模型，可能比后续慢。文件存在只代表具备启动条件，实际还需匹配的运行库、内存和 CPU 指令集。

```text
models/
├── model.safetensors
├── tokenizer.json
├── qwen.gguf                  可选
└── llama/
    ├── llama-server.exe       可选
    └── 发行包所需动态库
```

## 排查顺序

| 表现 | 检查 |
| --- | --- |
| 页面打不开 | 命令行是否提示缺少 MiniLM，`/health` 是否返回 StudyGraph，端口是否已被占用 |
| 导入一直排队 | 单工作线程按顺序索引。先试一份小型 Markdown，再查看终端是否存在 OCR 或文件格式异常 |
| 扫描页文字有误 | 在“待校对”对照原图。显示旋转只改个人预览，识别有误需另行校正 |
| 输入关键词找不到 | 清空文件范围，换用题目原词，查看科目及配对。证据不足时也可能存在相关候选 |
| 云模型无法验证 | 检查厂商地域、模型名称、接入点和余额。不要在 Issue 中粘贴密钥或请求头 |
| 本地模型未启动 | 检查完整的可执行文件、依赖库和 GGUF。可以继续检索和阅读已有解析 |

本次开发环境验证了已有权重的摘要、索引与回归脚本。不同网络下的首次下载、不同版本依赖组合和厂商实时计费接口需要在目标环境另行验证。
