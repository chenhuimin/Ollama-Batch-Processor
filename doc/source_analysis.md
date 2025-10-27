# Ollama Batch Processor – Source Code Analysis

## 1. 项目概览

- 基于 PySide6 的桌面 GUI，提供批量文本处理、翻译与改写工作流。
- 借助 Ollama 本地 LLM 服务完成所有 NLP 任务，通过 `ollama.AsyncClient` 异步调用模型。
- 核心流程：GUI 收集用户配置 → 构建处理管线 → 异步逐文件逐分块执行 → 分步骤保存中间与最终结果。

## 2. 技术栈与关键依赖

- **Python 3.8+**：应用主语言。
- **PySide6 / Qt**：桌面界面、表单配置、日志与进度展示。
- **qasync**：将 Qt 事件循环与 `asyncio` 协调，确保异步 LLM 调用不阻塞 UI。
- **aiohttp**：在 GUI 初始化阶段拉取 Ollama 已安装模型列表。
- **ollama (AsyncClient)**：与本地 Ollama 服务的异步聊天接口。
- **标准库**：`asyncio`、`json`、`os`、`re` 等，用于配置加载、文件操作与文本处理。

## 3. 源码结构

```
main.py         # PySide6 GUI，负责界面、配置读取、事件绑定、信号处理
Translator.py   # LLM 管线引擎：分块、模型调用、结果保存、信号发射
config.json     # UI 布局、操作选项、提示词模板与默认参数
styles.qss      # 应用样式表（可选加载）
```

### 3.1 `ModularProcessorApp`（`main.py`）

- **配置加载**：启动时读取 `config.json`，初始化窗口标题、尺寸、Ollama Host 以及操作定义。
- **UI 构建**：根据配置动态生成管线顺序列表、全局分块区域、文件选择器与操作设置标签页。
- **模型同步**：启动后 100ms 使用 `aiohttp` 请求 `/api/tags`，填充模型下拉框（失败时使用内置备选）。
- **管线构建**：`start_processing` 收集勾选顺序、勾选的子操作、模型选择与分块参数，生成顺序执行的 `pipeline` 描述。
- **信号响应**：连接 `OllamaProcessor` 的进度、状态、错误与步骤保存信号，实时更新 UI 日志与进度条。
- **批处理控制**：循环处理选中文件，管理计时器、速率统计、停止逻辑与完成提示。

### 3.2 `OllamaProcessor`（`Translator.py`）

- **LLM 客户端**：初始化 `AsyncClient`，通过 `process_with_llm` 统一封装聊天调用、错误处理与结果清洗。
- **文本分块**：`TextChunker.chunk_text` 提供智能分块，优先按句号/段落断点分割，并支持重叠上下文；当 `max_chars=-1` 时处理整篇文本。
- **操作执行**：
  - `execute_translation`：按分块构建首段/续段提示词，逐块翻译、保存进度并可进行段落去重。
  - `execute_combined_operation`：为非翻译操作收集所有勾选的子任务，合并为单次提示，避免多次 LLM 调用。
- **文件 IO**：每个步骤之后调用 `save_step` 生成 `_step_xx_*.txt`，最终写入 `_processed` 成品文件。
- **信号发射**：每个阶段通过 Qt `Signal` 向 GUI 反馈 `processing_progress`、`step_status`、`step_saved` 等。

## 4. 业务时序（Mermaid Sequence Diagram）

```mermaid
sequenceDiagram
    participant U as User
    participant GUI as ModularProcessorApp (PySide6)
    participant Proc as OllamaProcessor
    participant LLM as Ollama API
    participant FS as File System

    U->>GUI: 选择文件、配置管线、点击开始
    GUI->>Proc: start_processing(files, pipeline)
    Proc->>LLM: list() 连接测试
    GUI<<--Proc: step_status 更新
    loop 每个文件与分块
        Proc->>LLM: chat(model, prompts)
        LLM-->>Proc: 返回处理结果
        Proc->>FS: save_step(step_n)
        Proc->>GUI: processing_progress 信号
    end
    Proc->>FS: 写入最终输出文件
    Proc->>GUI: processing_finished 信号
    GUI->>U: 弹出完成提示
```

## 5. 功能实现说明

- **动态管线**：配置文件定义所有操作（翻译、Audiobook、Debookify、Paraphrase）及其控件；用户在 UI 中拖拽排序、勾选启用，最终生成顺序执行的 `pipeline` 列表。
- **分块策略**：全局设置 chunk size、overlap，可选“整文件模式”；每块处理时附带前块尾部上下文保证翻译一致性。
- **多任务合并**：非翻译操作采用“单次提示+多指令”策略，将多项子操作合并到一个 LLM 请求中，提升速度并保持一致性。
- **渐进保存**：每个步骤和块结果立即写入磁盘；GUI 通过 `step_saved` 信号记录文件名，确保断点可追踪。
- **并发模型**：借助 `qasync` 将 `asyncio` 协程（Ollama 请求、文件处理）与 Qt 主循环融合，保证界面响应不卡顿。
- **错误与取消**：捕获超时、连接错误、ResponseError 等，向 GUI 发射错误信号；`stop_processing` 通过布尔状态取消后续任务。

## 6. 开发者关注点

- **扩展新操作**：在 `config.json` 中新增操作或子操作即可自动生成 UI 与管线参数，需在 `Translator.py` 中增加对应执行逻辑。
- **提示词迭代**：`config.json` 中的 prompts 可按业务需求定制，以改善 LLM 输出质量。
- **性能调优**：可调整 chunk 设置、温度、top_p 等参数；必要时为大文件引入流式处理或进度细分。
- **错误诊断**：`[DEBUG]` 日志打印关键阶段（连接测试、分块、LLM 调用），便于定位失败原因。
