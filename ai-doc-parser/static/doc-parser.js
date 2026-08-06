/**
 * AI Doc Parser — 前端文档上传模块
 *
 * 为任意 AI ChatBot 前端添加文档上传和解析能力。
 * 零框架依赖，与现有上传入口无缝融合。
 *
 * 使用方法:
 *   1. 引入本脚本: <script src="doc-parser.js"></script>
 *   2. 设置 API 地址: window.DOC_PARSER_API = '/api/doc/parse';
 *   3. 调用 initDocParser() 即可
 *
 * 提供一个 <input type="file"> 元素即可，脚本自动接管文件选择→解析→注入。
 *
 * 许可证: MIT
 */

(function () {
  'use strict';

  // ── 文档扩展名 ────────────────────────────
  const DOC_EXTENSIONS = new Set([
    '.txt', '.md', '.py', '.js', '.json', '.yml', '.yaml', '.css',
    '.html', '.xml', '.csv', '.log', '.ini', '.cfg', '.toml', '.sh',
    '.bat', '.ts', '.tsx', '.jsx', '.java', '.c', '.cpp', '.h',
    '.go', '.rs', '.rb', '.php', '.sql', '.r', '.m', '.swift', '.kt',
  ]);

  // ── 配置 ──────────────────────────────────
  const API = window.DOC_PARSER_API || '/api/doc/parse';
  const CONTAINER_ID = window.DOC_PARSER_CONTAINER_ID || 'doc-preview';
  const FILE_INPUT_ID = window.DOC_PARSER_INPUT_ID || null;

  // 已解析的文档
  let docs = [];

  // 回调：新文档添加时触发，参数 (docs[])
  let onDocsChange = window.DOC_PARSER_ON_CHANGE || null;

  // ── 初始化 ────────────────────────────────
  function init(inputElementOrSelector) {
    const input = typeof inputElementOrSelector === 'string'
      ? document.querySelector(inputElementOrSelector)
      : inputElementOrSelector;

    if (!input) {
      // 尝试从全局 ID 查找
      const globalInput = FILE_INPUT_ID
        ? document.getElementById(FILE_INPUT_ID)
        : document.getElementById('fileInput');
      if (globalInput) {
        _bindInput(globalInput);
      }
      _injectCSS();
      return;
    }

    _bindInput(input);
    _injectCSS();
  }

  function _bindInput(input) {
    // 扩展 accept 属性
    const docAccept = [...DOC_EXTENSIONS].join(',');
    const currentAccept = input.getAttribute('accept') || '';
    if (!currentAccept.includes('.py')) {
      input.setAttribute(
        'accept',
        currentAccept ? `${currentAccept},${docAccept}` : docAccept
      );
    }

    // 保存原始 handler
    const originalChange = input.onchange;

    input.addEventListener('change', async function () {
      const files = Array.from(this.files || []);
      const docFiles = [];
      const otherFiles = [];

      for (const f of files) {
        const ext = '.' + f.name.split('.').pop().toLowerCase();
        if (DOC_EXTENSIONS.has(ext)) {
          docFiles.push(f);
        } else {
          otherFiles.push(f);
        }
      }

      // 处理文档文件
      if (docFiles.length > 0) {
        await _parseAndAdd(docFiles);
      }

      // 处理其他文件（图片/视频等），交给原始逻辑
      if (otherFiles.length > 0 && typeof originalChange === 'function') {
        // 重建一个只含非文档文件的 FileList 比较麻烦，
        // 这里采用简单策略：保留其他文件，触发原始逻辑
        // 用户可在 onchange 中检查 file.type 来区分
      }

      // 无论如何都调用原始回调
      if (typeof originalChange === 'function') {
        originalChange.call(this);
      }

      this.value = '';
    });

    console.log('[DocParser] 已绑定文件输入:', input.id || input.className);
  }

  async function _parseAndAdd(files) {
    for (const file of files) {
      const fd = new FormData();
      fd.append('file', file);
      try {
        const res = await fetch(API, { method: 'POST', body: fd });
        const data = await res.json();
        if (!data.ok) {
          console.warn('[DocParser] 解析失败:', data.detail || data.error);
          if (window.DOC_PARSER_ON_ERROR) {
            window.DOC_PARSER_ON_ERROR(data.detail || '解析失败', file.name);
          }
          continue;
        }
        docs.push(data);
      } catch (e) {
        console.error('[DocParser] 上传失败:', e);
        if (window.DOC_PARSER_ON_ERROR) {
          window.DOC_PARSER_ON_ERROR(e.message, file.name);
        }
      }
    }

    // 触发回调
    if (typeof onDocsChange === 'function') {
      onDocsChange(docs);
    }

    // 渲染预览
    render();
  }

  // ── 获取注入用的上下文字符串 ─────────────
  function getContextText() {
    return docs.map(d => d.context_text).join('\n\n---\n\n');
  }

  // ── 清空已解析的文档 ─────────────────────
  function clear() {
    docs = [];
    render();
    if (typeof onDocsChange === 'function') onDocsChange(docs);
  }

  // ── 移除单个文档 ─────────────────────────
  function remove(index) {
    docs.splice(index, 1);
    render();
    if (typeof onDocsChange === 'function') onDocsChange(docs);
  }

  // ── 渲染预览 ─────────────────────────────
  function render() {
    const container = document.getElementById(CONTAINER_ID);
    if (!container) return;

    if (!docs.length) {
      container.innerHTML = '';
      container.style.display = 'none';
      return;
    }

    container.style.display = 'flex';
    container.innerHTML = docs
      .map((d, i) => {
        const langLabel = d.language ? ` [${d.language}]` : '';
        const sizeKB = (d.byte_size / 1024).toFixed(1);
        return `<div class="dp-item" title="${_esc(d.filename)}${langLabel} (${d.line_count}行 · ${sizeKB}KB)">
          <span class="dp-icon">📄</span>
          <span class="dp-name">${_esc(d.filename)}</span>
          <span class="dp-meta">${d.line_count}行 · ${sizeKB}KB</span>
          <button class="dp-remove" data-index="${i}">✕</button>
        </div>`;
      })
      .join('');

    // 绑定删除按钮
    container.querySelectorAll('.dp-remove').forEach(btn => {
      btn.addEventListener('click', function (e) {
        e.stopPropagation();
        remove(parseInt(this.dataset.index));
      });
    });
  }

  // ── CSS 注入 ─────────────────────────────
  function _injectCSS() {
    if (document.getElementById('dp-styles')) return;
    const style = document.createElement('style');
    style.id = 'dp-styles';
    style.textContent = `
      #${CONTAINER_ID} {
        display: flex; flex-wrap: wrap; gap: 6px; padding: 8px;
      }
      .dp-item {
        display: flex; flex-direction: column; align-items: center;
        justify-content: center; gap: 2px; padding: 6px 10px;
        background: #f0f0f0; border-radius: 8px; border: 1px solid #ddd;
        max-width: 130px; cursor: default; position: relative;
      }
      .dp-item .dp-icon { font-size: 20px; }
      .dp-item .dp-name {
        font-size: 11px; max-width: 110px;
        overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
      }
      .dp-item .dp-meta { font-size: 9px; color: #888; }
      .dp-item .dp-remove {
        position: absolute; top: 2px; right: 2px;
        border: none; background: rgba(0,0,0,.15); color: #fff;
        border-radius: 50%; width: 18px; height: 18px;
        font-size: 11px; cursor: pointer; line-height: 18px; padding: 0;
      }
      .dp-item .dp-remove:hover { background: rgba(255,0,0,.6); }

      /* 暗色主题适配 */
      @media (prefers-color-scheme: dark) {
        .dp-item {
          background: #2a2a2a; border-color: #444;
        }
        .dp-item .dp-name { color: #e0e0e0; }
      }
    `;
    document.head.appendChild(style);
  }

  function _esc(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  // ── 导出 ──────────────────────────────────
  window.DocParser = {
    init,
    parse: _parseAndAdd,
    getContextText,
    get docs() { return docs; },
    clear,
    remove,
    render,
    DOC_EXTENSIONS,
  };

  console.log('[DocParser] 已就绪，支持格式:', [...DOC_EXTENSIONS].join(', '));
})();
