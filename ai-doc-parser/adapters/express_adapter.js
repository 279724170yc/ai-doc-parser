/**
 * Express.js 适配器 — 将 Doc Parser 挂载到 Express 应用
 *
 * 前提: 需要 Python 后端运行 doc_parser，本适配器通过 HTTP 转发。
 * 如果后端基于 Node.js，可使用 child_process 调用 Python 脚本。
 *
 * 使用方法:
 *   const { createDocParserRouter } = require('./adapters/express_adapter');
 *   app.use('/api/doc', createDocParserRouter('http://localhost:8000'));
 */

const express = require('express');
const multer = require('multer');
const FormData = require('form-data');
const fetch = require('node-fetch');
const path = require('path');

const DOC_EXTENSIONS = new Set([
  '.txt', '.md', '.py', '.js', '.json', '.yml', '.yaml', '.css',
  '.html', '.xml', '.csv', '.log', '.ini', '.cfg', '.toml', '.sh',
  '.bat', '.ts', '.tsx', '.jsx', '.java', '.c', '.cpp', '.h',
  '.go', '.rs', '.rb', '.php', '.sql', '.r', '.m', '.swift', '.kt',
]);

/**
 * 创建 Express Router，转发文档解析请求到 Python 后端
 *
 * @param {string} pythonBackend - Python 文档解析服务地址
 * @returns {express.Router}
 */
function createDocParserRouter(pythonBackend) {
  const router = express.Router();
  const upload = multer({
    storage: multer.memoryStorage(),
    limits: { fileSize: 10 * 1024 * 1024 }, // 10MB
  });

  router.post('/parse', upload.single('file'), async (req, res) => {
    try {
      if (!req.file) {
        return res.status(400).json({ ok: false, detail: '未找到上传文件' });
      }

      const ext = path.extname(req.file.originalname).toLowerCase();
      if (!DOC_EXTENSIONS.has(ext)) {
        return res.status(400).json({
          ok: false,
          detail: `不支持的文件类型: ${ext}。支持: ${[...DOC_EXTENSIONS].join(', ')}`
        });
      }

      // 转发到 Python 后端
      const form = new FormData();
      form.append('file', req.file.buffer, {
        filename: req.file.originalname,
        contentType: req.file.mimetype,
      });

      const response = await fetch(`${pythonBackend}/api/doc/parse`, {
        method: 'POST',
        body: form,
        headers: form.getHeaders(),
      });

      const data = await response.json();
      return res.status(response.status).json(data);
    } catch (err) {
      return res.status(500).json({ ok: false, detail: `解析失败: ${err.message}` });
    }
  });

  return router;
}

module.exports = { createDocParserRouter, DOC_EXTENSIONS };
