# AI Doc Parser

> 为你的 AI Agent / ChatBot 加上"读文件"能力

轻量级文档解析中间件 —— 上传 txt / md / py / js 等文本文件，自动解析内容并注入 AI 对话上下文。**零外部依赖**，纯 Python 标准库，3 个文件即可接入任何项目。

---

## ✨ 功能

- 🔍 支持 30+ 种文本/代码格式
- 🌐 自动编码检测（UTF-8 / GBK / GB2312 / UTF-16…）
- 📊 代码文件自动语言识别 + 代码块包裹
- ✂️ 超长文本自动截断（可配置上限）
- 🔌 与现有上传入口无缝融合，不改业务逻辑
- 🧩 多框架适配：FastAPI / Flask / Express
- 📦 零外部依赖，核心文件 1 个 `.py`

---

## 🗂 文件结构

```
ai-doc-parser/
├── doc_parser.py              # 核心解析器（纯 Python，零依赖）
├── adapters/
│   ├── fastapi_adapter.py     # FastAPI 路由适配器
│   ├── flask_adapter.py       # Flask 路由适配器
│   └── express_adapter.js     # Express.js 转发适配器
├── static/
│   └── doc-parser.js          # 前端上传模块（浏览器端，零框架依赖）
├── README.md
└── LICENSE                    # MIT
```

---

## 🚀 5 分钟接入

### 选你的后端框架，复制文件即可。

---

#### FastAPI（Python）

```python
# 1. 复制 doc_parser.py 和 adapters/fastapi_adapter.py 到项目

from adapters.fastapi_adapter import create_doc_parser_router

# 2. 注册路由
router = create_doc_parser_router()
app.include_router(router)

# 完成！POST /api/doc/parse 已就绪
```

---

#### Flask（Python）

```python
# 1. 复制 doc_parser.py 和 adapters/flask_adapter.py 到项目

from adapters.flask_adapter import register_doc_parser

# 2. 注册路由
register_doc_parser(app)  # 默认 /api/doc/parse

# 完成！
```

---

#### Express.js（Node）

```bash
npm install multer form-data node-fetch
```

```javascript
// 1. 复制 adapters/express_adapter.js 到项目
// 2. 确保 Python doc_parser 后端运行中

const { createDocParserRouter } = require('./adapters/express_adapter');
app.use('/api/doc', createDocParserRouter('http://localhost:8000'));
```

---

#### 或完全 DIY

核心只有一个函数，你可以直接调用：

```python
from doc_parser import parse_document, format_for_ai
from pathlib import Path

# 解析文件
doc = parse_document(Path("config.py"))
# 或从字节解析:
# doc = parse_document(Path("upload.py"), raw_bytes=b"...", original_filename="config.py")

# 格式化为 AI 上下文字符串
ctx = format_for_ai(doc)
print(ctx)
# 输出:
# [文件: config.py] (python)
# 编码: utf-8 | 大小: 284B | 12行
#
# ```python
# DEBUG = True
# ...
# ```
```

---

### 前端接入（任意框架）

`static/doc-parser.js` 是纯原生 JS，不依赖任何框架。

#### 方式一：自动接管（最简单）

```html
<!-- 你的 file input -->
<input type="file" id="fileInput" accept="image/*,video/*" multiple>

<!-- 引入脚本 -->
<script src="doc-parser.js"></script>
<script>
  // 指定已有的 file input，自动接管文档文件
  DocParser.init('#fileInput');

  // 发送消息前取出文档上下文
  function sendMessage(userText) {
    const context = DocParser.getContextText();   // 已格式化的文档内容
    const fullText = context ? context + '\n\n' + userText : userText;
    DocParser.clear();  // 发送后清空
    // ... 发送 fullText 到你的 AI API
  }
</script>
```

#### 方式二：手动控制

```javascript
// 监听自定义 input
DocParser.init(document.querySelector('#myFileInput'));

// 文档池实时状态
console.log(DocParser.docs);  // [{filename, content, context_text, ...}, ...]

// 渲染预览面板
<div id="doc-preview"></div>  <!-- DocParser 自动渲染到这里 -->

// 移除某个文档
DocParser.remove(0);

// 切换回调
window.DOC_PARSER_ON_CHANGE = (docs) => {
  updateSendButton(docs.length > 0);
};
```

---

## 📡 API 参考

### `POST /api/doc/parse`

| 字段 | 类型 | 说明 |
|------|------|------|
| file | File (multipart) | 上传的文档文件 |

**响应:**

```json
{
  "ok": true,
  "filename": "example.py",
  "extension": ".py",
  "content": "print('hello')\n",
  "context_text": "[文件: example.py] (python)\n编码: utf-8 | 大小: 14B | 1行\n\n```python\nprint('hello')\n```",
  "char_count": 14,
  "line_count": 1,
  "byte_size": 14,
  "encoding": "utf-8",
  "language": "python",
  "is_code": true
}
```

**关键字段说明:**

- `context_text` — 直接拼接到用户消息前，即可注入 AI 上下文。代码文件自动包裹代码块，纯文本自动识别。
- `content` — 原始文本内容，可用于前端预览或进一步处理。
- `language` / `is_code` — 用于 UI 展示（图标、高亮、标签）。

---

## 🎨 支持的文件格式

| 类别 | 扩展名 |
|------|--------|
| 纯文本 | `.txt` `.log` `.csv` |
| 标记语言 | `.md` `.json` `.yml` `.yaml` `.toml` `.ini` `.cfg` `.xml` `.html` |
| JavaScript | `.js` `.jsx` `.ts` `.tsx` |
| Python | `.py` |
| Java / Kotlin | `.java` `.kt` |
| C / C++ | `.c` `.cpp` `.h` |
| Go / Rust | `.go` `.rs` |
| Ruby / PHP | `.rb` `.php` |
| SQL | `.sql` |
| R / MATLAB | `.r` `.m` |
| Swift | `.swift` |
| Shell | `.sh` `.bat` |
| CSS | `.css` |

---

## ⚙️ 配置

| 参数 | 位置 | 默认值 | 说明 |
|------|------|--------|------|
| 文件大小上限 | 各 adapter 的 `max_bytes` | 10MB | 超过拒绝解析 |
| 上下文截断 | `format_for_ai(max_chars=)` | 30000 字符 | 注入 AI 的最大字符数 |
| 编码检测顺序 | `doc_parser.py` → `_ENCODINGS` | utf-8 → gbk → … | 按顺序尝试解码 |

---

## 🧪 快速自测

```bash
# 无需安装任何依赖，直接运行
cd ai-doc-parser
python -c "
from doc_parser import parse_document, format_for_ai
from pathlib import Path

# 用自身做测试
doc = parse_document(Path('doc_parser.py'))
print(format_for_ai(doc)[:200])
"
```

---

## 🗺 使用场景

- **AI 编程助手** — 用户上传代码文件，AI 直接阅读并分析
- **知识库问答** — 上传 .md /.txt 文档，AI 基于内容回答
- **代码审查 Bot** — 上传 .py /.js，AI 自动审查
- **多模态 ChatBot** — 在图片/视频上传之外增加文档能力
- **任何需要"让 AI 读文件"的场景**

---

## 📄 许可证

MIT License

---

## 🤝 贡献

欢迎提 Issue 和 PR。想支持更多文件格式？在 `SUPPORTED_EXTENSIONS` 和 `_LANG_MAP` 中添加映射即可，一行代码的事。
