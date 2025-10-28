# MVS 架构快速参考

## 🚀 快速开始

### 验证安装

```bash
python test_mvs_architecture.py
```

### 运行应用

```bash
python main_new.py    # 新架构(推荐)
python main.py        # 旧版(兼容)
```

---

## 📦 核心组件速查

### 1. Config - 配置管理

```python
from ollama_processor.core.config import Config

config = Config("config.json")
title = config.get("app.title")           # 读取
config.set("app.window_size.width", 1200) # 写入
config.save()                              # 保存
```

### 2. Logger - 日志记录

```python
from ollama_processor.core.logger import Logger

logger = Logger(name="module", log_dir="logs")
logger.info("信息")
logger.warning("警告")
logger.error("错误")
```

### 3. EventBus - 事件总线

```python
from ollama_processor.core.eventbus import EventBus

eventbus = EventBus.instance()

# 发送信号
eventbus.log_message.emit("消息")
eventbus.processing_progress.emit(50, 100, "阶段")

# 订阅信号
eventbus.log_message.connect(self.on_log)
```

### 4. OllamaService - Ollama 通信

```python
from ollama_processor.services.ollama_service import OllamaService

service = OllamaService("http://localhost:11434")
await service.test_connection()
models = await service.list_models()
result = await service.process_with_llm(
    text="Hello",
    system_prompt="You are...",
    user_prompt="Translate...",
    model="mistral:latest"
)
```

### 5. ProcessorService - 处理编排

```python
from ollama_processor.services.processor_service import ProcessorService
from ollama_processor.models.pipeline import Pipeline, OperationSettings

service = ProcessorService(config=config.data)

pipeline = Pipeline()
pipeline.add_operation(OperationSettings(
    operation_id="translation",
    config=config.get("operations.translation"),
    model="mistral:latest"
))

await service.process_pipeline("in.txt", "out.txt", pipeline)
```

### 6. TextChunker - 文本分块

```python
from ollama_processor.utils.text_chunker import TextChunker

chunker = TextChunker()
chunks = chunker.chunk_text(
    text="Long text...",
    max_chars=2500,
    overlap=200
)

for chunk, context, is_first in chunks:
    print(f"Chunk: {len(chunk)} chars")
```

### 7. FileUtils - 文件工具

```python
from ollama_processor.utils.file_utils import (
    calculate_file_stats,
    generate_output_path
)

size, words, chars = calculate_file_stats("input.txt")
output = generate_output_path("input.txt", output_dir="./output")
```

---

## 🏗️ 目录结构速查

```
ollama_processor/
├── core/           → App, Config, Logger, EventBus
├── models/         → Pipeline, FileBatch, ProcessingState
├── services/       → OllamaService, ProcessorService
├── utils/          → TextChunker, FileUtils
└── ui/             → MainWindow, Widgets (待迁移)
```

---

## 🔌 EventBus 信号列表

| 信号名                | 参数            | 说明                     |
| --------------------- | --------------- | ------------------------ |
| `processing_started`  | 无              | 处理开始                 |
| `processing_stopped`  | 无              | 处理停止                 |
| `processing_progress` | `int, int, str` | 进度更新(当前,总数,阶段) |
| `processing_finished` | `str`           | 处理完成(输出路径)       |
| `processing_error`    | `str`           | 处理错误(错误消息)       |
| `log_message`         | `str`           | 日志消息                 |
| `file_added`          | `str`           | 文件添加                 |
| `file_removed`        | `str`           | 文件移除                 |
| `files_cleared`       | 无              | 文件清空                 |
| `config_changed`      | `str, object`   | 配置变更                 |
| `model_list_updated`  | `list`          | 模型列表更新             |

---

## 🎯 设计模式速查

| 模式           | 位置                    | 用途             |
| -------------- | ----------------------- | ---------------- |
| **Singleton**  | `EventBus`              | 全局唯一事件总线 |
| **Facade**     | `App`                   | 简化复杂初始化   |
| **Observer**   | `EventBus + Qt Signals` | 发布-订阅        |
| **Strategy**   | `ProcessorService`      | 动态选择处理策略 |
| **Repository** | `Config`                | 统一配置访问     |
| **Factory**    | `OperationSettings`     | 动态创建操作对象 |

---

## 📊 数据模型速查

### Pipeline

```python
from ollama_processor.models.pipeline import (
    Pipeline,
    OperationSettings,
    ChunkingConfig
)

# 创建管道
pipeline = Pipeline()

# 添加操作
op = OperationSettings(
    operation_id="translation",
    config={"name": "Translation"},
    model="mistral:latest",
    chunk_size=2500,
    overlap=200
)
pipeline.add_operation(op)

# 遍历
for op in pipeline:
    print(op.operation_id)
```

### FileBatch

```python
from ollama_processor.models.file_batch import FileBatch

batch = FileBatch()
batch.add_file("file1.txt")
batch.add_file("file2.txt")
batch.output_directory = "./output"

print(f"Files: {len(batch)}")
for file in batch:
    print(file)
```

### ChunkingConfig

```python
from ollama_processor.models.pipeline import ChunkingConfig

config = ChunkingConfig(
    chunk_size=2500,
    overlap=200,
    process_entire_file=False
)

# 获取实际chunk大小
size = config.effective_chunk_size  # 2500 或 -1
```

---

## 🧪 测试模板

### 测试 Service

```python
import pytest
from ollama_processor.services.ollama_service import OllamaService

@pytest.mark.asyncio
async def test_ollama_connection():
    service = OllamaService("http://localhost:11434")
    result = await service.test_connection()
    assert result == True

@pytest.mark.asyncio
async def test_list_models():
    service = OllamaService("http://localhost:11434")
    models = await service.list_models()
    assert len(models) > 0
```

### 测试 Utils

```python
from ollama_processor.utils.text_chunker import TextChunker

def test_chunk_text():
    chunker = TextChunker()
    text = "Test. " * 100
    chunks = chunker.chunk_text(text, max_chars=100, overlap=20)
    assert len(chunks) > 0
    assert all(len(c[0]) <= 100 for c in chunks)
```

---

## 📝 常用命令

### 验证架构

```bash
python test_mvs_architecture.py
```

### 运行应用

```bash
python main_new.py
```

### 检查导入

```bash
python -c "from ollama_processor.core import Config; print('OK')"
```

### 查看项目结构

```bash
tree ollama_processor/
```

---

## 🔗 相关文档

- [STRUCTURE.md](../STRUCTURE.md) - 项目结构
- [mvs_architecture_refactoring.md](mvs_architecture_refactoring.md) - 详细架构
- [architecture_comparison.md](architecture_comparison.md) - 架构对比
- [mvs_refactoring_summary.md](mvs_refactoring_summary.md) - 重构总结

---

## 💡 最佳实践

### 1. 使用 EventBus 解耦

```python
# ❌ 不要直接调用 UI 方法
self.main_window.update_progress(50, 100, "Processing")

# ✅ 发送事件
self.eventbus.processing_progress.emit(50, 100, "Processing")
```

### 2. 使用 Config 统一配置

```python
# ❌ 不要硬编码
OLLAMA_HOST = "http://localhost:11434"

# ✅ 从配置读取
ollama_host = config.get("app.ollama_host", "http://localhost:11434")
```

### 3. 使用 Logger 统一日志

```python
# ❌ 不要直接 print
print("Processing started")

# ✅ 使用 Logger
logger.info("Processing started")
```

### 4. Service 不依赖 UI

```python
# ❌ Service 中不要导入 UI 类
from ollama_processor.ui.main_window import MainWindow

# ✅ 通过 EventBus 通信
self.eventbus.log_message.emit("Message")
```

---

## 🚨 常见错误

### 1. 忘记 await

```python
# ❌ 错误
result = service.process_with_llm(...)

# ✅ 正确
result = await service.process_with_llm(...)
```

### 2. 忘记 EventBus 单例

```python
# ❌ 错误(创建多个实例)
eventbus = EventBus()

# ✅ 正确(使用单例)
eventbus = EventBus.instance()
```

### 3. 直接修改 Config.\_config

```python
# ❌ 错误
config._config["app"]["title"] = "New Title"

# ✅ 正确
config.set("app.title", "New Title")
```

---

**最后更新**: 2025 年 1 月  
**架构版本**: 2.0 (MVS)
