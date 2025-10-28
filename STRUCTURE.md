# 项目结构总览

## 文件树

```
ollama-batch-processor/
├── 📄 main.py                           # 旧版入口(1102行,临时保留)
├── 📄 main_new.py                       # 新版入口(MVS架构)
├── 📄 Translator.py                     # 旧版业务逻辑(564行,临时保留)
├── 📄 test_mvs_architecture.py          # MVS架构验证脚本
├── 📄 config.json                       # 应用配置
├── 📄 README.md                         # 项目说明
├── 📄 LICENSE                           # 开源协议
├── 📄 .gitignore                        # Git忽略文件
│
├── 📁 ollama_processor/                 # 新架构主包 (MVS模式)
│   ├── 📄 __init__.py                   # 包初始化
│   │
│   ├── 📁 core/                         # 核心模块层
│   │   ├── 📄 __init__.py
│   │   ├── 📄 app.py                    # App类:QApplication封装 + 事件循环
│   │   ├── 📄 config.py                 # Config类:配置加载/保存/访问(支持点语法)
│   │   ├── 📄 logger.py                 # Logger类:日志管理(文件+控制台)
│   │   └── 📄 eventbus.py               # EventBus类:全局事件总线(Singleton)
│   │
│   ├── 📁 models/                       # 数据模型层
│   │   ├── 📄 __init__.py
│   │   ├── 📄 pipeline.py               # Pipeline, OperationSettings, ChunkingConfig
│   │   └── 📄 file_batch.py             # FileBatch, ProcessingState
│   │
│   ├── 📁 services/                     # 业务逻辑层(Service层)
│   │   ├── 📄 __init__.py
│   │   ├── 📄 ollama_service.py         # OllamaService:Ollama API通信
│   │   └── 📄 processor_service.py      # ProcessorService:处理流程编排
│   │
│   ├── 📁 utils/                        # 工具层
│   │   ├── 📄 __init__.py
│   │   ├── 📄 text_chunker.py           # TextChunker:智能文本分块算法
│   │   └── 📄 file_utils.py             # 文件统计、路径生成工具
│   │
│   ├── 📁 ui/                           # UI层
│   │   ├── 📄 __init__.py
│   │   ├── 📄 main_window.py            # 主窗口
│   │   ├── 📁 widgets/                  # 自定义控件
│   │   │   ├── 📄 __init__.py
│   │   │   ├── 📄 chunking_settings_widget.py
│   │   │   ├── 📄 file_selection_widget.py
│   │   │   ├── 📄 log_widget.py
│   │   │   ├── 📄 pipeline_order_widget.py
│   │   │   ├── 📄 progress_widget.py
│   │   │   └── 📄 settings_tabs_widget.py
│   │   ├── 📁 pages/                    # 页面模块(预留)
│   │   │   └── 📄 __init__.py
│   │   └── 📁 qss/                      # 样式文件目录 ⭐ NEW
│   │       └── 📄 styles.qss            # Qt样式表
│   │
│   └── 📁 resources/                    # 资源文件
│
├── 📁 doc/                              # 文档目录
│   ├── 📄 source_analysis.md            # 项目源码分析
│   ├── 📄 code_review_analysis.md       # 代码审查分析
│   ├── 📄 refactoring_summary.md        # 第一次重构总结
│   └── 📄 mvs_architecture_refactoring.md # MVS架构重构文档(本次)
│
├── 📁 test/                             # 测试/演示文件
│   └── 📄 LLM_Introduction.md           # LLM介绍材料
│
└── 📁 __pycache__/                      # Python缓存(忽略)
```

## 模块依赖关系

```
┌─────────────────────────────────────────────────────────┐
│                       UI Layer                          │
│  (main.py - 临时 | ui/ - 待迁移)                        │
│  - ModularProcessorApp (QMainWindow)                   │
│  - Widgets, Dialogs, Pages                             │
└────────────┬────────────────────────────────────────────┘
             │ 订阅信号
             ↓
┌─────────────────────────────────────────────────────────┐
│                  EventBus (core/)                       │
│  - processing_progress, log_message, etc.              │
└────────────┬────────────────────────────────────────────┘
             │ 发送信号
             ↓
┌─────────────────────────────────────────────────────────┐
│                 Service Layer (services/)               │
│  ┌─────────────────────┐  ┌──────────────────────────┐ │
│  │ ProcessorService    │→ │ OllamaService            │ │
│  │ - process_pipeline  │  │ - process_with_llm       │ │
│  │ - _execute_*        │  │ - test_connection        │ │
│  └─────────────────────┘  └──────────────────────────┘ │
└────────────┬────────────────────────────────────────────┘
             │ 使用
             ↓
┌─────────────────────────────────────────────────────────┐
│               Model Layer (models/)                     │
│  - Pipeline, OperationSettings                         │
│  - FileBatch, ProcessingState                          │
└────────────┬────────────────────────────────────────────┘
             │ 使用
             ↓
┌─────────────────────────────────────────────────────────┐
│              Utility Layer (utils/)                     │
│  - TextChunker                                         │
│  - file_utils                                          │
└─────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────┐
│               Core Layer (core/)                        │
│  - App (入口封装)                                       │
│  - Config (配置管理)                                    │
│  - Logger (日志)                                        │
│  - EventBus (事件总线)                                  │
└─────────────────────────────────────────────────────────┘
           ↑ 所有层都依赖 Core 层
```

## 关键文件说明

### 入口文件

- **main.py** (1102 行): 旧版单体应用,临时保留用于兼容
- **main_new.py** (50 行): 新版 MVS 架构入口,演示新架构使用

### 核心层 (ollama_processor/core/)

| 文件          | 类/函数    | 行数 | 说明                                  |
| ------------- | ---------- | ---- | ------------------------------------- |
| `app.py`      | `App`      | ~80  | 封装 QApplication,事件循环,全局初始化 |
| `config.py`   | `Config`   | ~100 | JSON 配置管理,支持点语法访问          |
| `logger.py`   | `Logger`   | ~80  | 日志管理,文件+控制台输出              |
| `eventbus.py` | `EventBus` | ~60  | 全局事件总线,Singleton 模式           |

### 模型层 (ollama_processor/models/)

| 文件            | 数据类                                            | 行数 | 说明               |
| --------------- | ------------------------------------------------- | ---- | ------------------ |
| `pipeline.py`   | `Pipeline`, `OperationSettings`, `ChunkingConfig` | ~100 | 管道配置数据结构   |
| `file_batch.py` | `FileBatch`, `ProcessingState`                    | ~80  | 文件批次和处理状态 |

### 服务层 (ollama_processor/services/)

| 文件                   | 类                 | 行数 | 说明                  |
| ---------------------- | ------------------ | ---- | --------------------- |
| `ollama_service.py`    | `OllamaService`    | ~200 | Ollama API 低级别通信 |
| `processor_service.py` | `ProcessorService` | ~300 | 处理流程高级别编排    |

### 工具层 (ollama_processor/utils/)

| 文件              | 类/函数       | 行数 | 说明               |
| ----------------- | ------------- | ---- | ------------------ |
| `text_chunker.py` | `TextChunker` | ~130 | 智能文本分块算法   |
| `file_utils.py`   | 工具函数      | ~100 | 文件统计、路径生成 |

## 代码统计

### 旧架构

- **总行数**: ~1700 行
  - main.py: 1102 行
  - Translator.py: 564 行
- **文件数**: 2 个核心文件
- **耦合度**: 高(UI 与业务逻辑混合)

### 新架构

- **总行数**: ~1300 行(核心代码,不含 UI)
  - core/: ~320 行
  - models/: ~180 行
  - services/: ~500 行
  - utils/: ~230 行
- **文件数**: 13 个模块文件
- **耦合度**: 低(分层清晰,EventBus 解耦)

## 使用指南

### 1. 运行旧版本(兼容模式)

```bash
python main.py
```

### 2. 运行新版本(MVS 架构)

```bash
python main_new.py
```

### 3. 验证新架构

```bash
python test_mvs_architecture.py
```

### 4. 导入新模块

```python
# 导入核心模块
from ollama_processor.core.config import Config
from ollama_processor.core.eventbus import EventBus

# 导入服务
from ollama_processor.services.processor_service import ProcessorService

# 导入模型
from ollama_processor.models.pipeline import Pipeline
```

## 下一步工作

### 高优先级

1. **UI 层迁移**: 将 main.py 中的 UI 代码迁移到`ollama_processor/ui/`
   - 创建 `ui/main_window.py`
   - 提取自定义控件到 `ui/widgets/`
   - 使用 EventBus 替代直接信号连接

### 中优先级

2. **测试套件**: 为 Service 层和 Utils 层添加单元测试
3. **API 文档**: 使用 Sphinx 生成 API 文档

### 低优先级

4. **依赖注入**: 引入 DI 容器简化依赖管理
5. **插件系统**: 支持动态加载第三方处理操作

## 架构优势

| 优势            | 说明                           |
| --------------- | ------------------------------ |
| ✅ **分层清晰** | Core-Model-Service-UI 四层结构 |
| ✅ **低耦合**   | EventBus 解耦 UI 与 Service    |
| ✅ **可测试**   | Service 可独立测试,无需 UI     |
| ✅ **可扩展**   | 新增功能只需添加 Service 方法  |
| ✅ **可维护**   | 小文件模块化,职责单一          |

## 参考文档

- [MVS 架构详细文档](doc/mvs_architecture_refactoring.md)
- [源码分析](doc/source_analysis.md)
- [代码审查分析](doc/code_review_analysis.md)
