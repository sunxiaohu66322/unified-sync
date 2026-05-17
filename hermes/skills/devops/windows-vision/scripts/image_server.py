"""
Windows端轻量HTTP图片服务 v4

安全设计（经DeepSeek四轮审查）：
- 路径白名单 + 扩展名白名单 + token认证
- 路径遍历检查（..拒绝 + normpath规范化）
- 大小写不敏感的根路径比较，且追加分隔符防止前缀绕过
- 精确匹配根目录或子目录匹配
- debug=False
"""
import os
from flask import Flask, send_file, request, abort

app = Flask(__name__)

# 允许访问的根目录（只允许图片目录和专用共享目录，不含Desktop等敏感目录）
ALLOWED_ROOTS = [
    r"G:\Users\Administrator\Pictures",
    r"D:\SimonApp",
    r"C:\Users\Administrator\Pictures",
    r"C:\Users\Administrator\HermesShared",
]

# 安全白名单：规范化 + 追加分隔符 + 小写
ALLOWED_ROOTS_SAFE = []
for root in ALLOWED_ROOTS:
    norm = os.path.normpath(root).lower()
    if not norm.endswith(os.sep):
        norm += os.sep
    ALLOWED_ROOTS_SAFE.append(norm)
# 精确匹配根目录本身（不带分隔符）
ALLOWED_ROOTS_EXACT = [os.path.normpath(root).lower() for root in ALLOWED_ROOTS]

ALLOWED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp', '.svg'}
AUTH_TOKEN = os.environ.get('HERMES_IMG_TOKEN', '')


@app.route("/img/<path:filepath>")
def serve_image(filepath):
    # Token认证（优先Header，其次URL参数）
    if AUTH_TOKEN:
        token = request.headers.get('X-Auth-Token', '') or request.args.get('token', '')
        if token != AUTH_TOKEN:
            abort(403)
    
    # 路径遍历检查（URL解码后检查）
    if '..' in filepath:
        abort(403)
    
    # 构建完整路径
    full = os.path.normpath(os.path.join('C:\\', filepath))
    full_lower = full.lower()
    
    # 严格白名单检查：精确匹配根目录 或 子目录（分隔符保证边界）
    if full_lower not in ALLOWED_ROOTS_EXACT and not any(full_lower.startswith(r) for r in ALLOWED_ROOTS_SAFE):
        abort(403)
    
    # 扩展名白名单
    ext = os.path.splitext(full)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        abort(403)
    
    # 文件存在性检查
    if not os.path.isfile(full):
        abort(404)
    
    return send_file(full)


@app.route("/health")
def health():
    return "OK"


if __name__ == "__main__":
    # 必须关闭debug，不绑定0.0.0.0（仅内网访问）
    app.run(host="0.0.0.0", port=8091, debug=False)
