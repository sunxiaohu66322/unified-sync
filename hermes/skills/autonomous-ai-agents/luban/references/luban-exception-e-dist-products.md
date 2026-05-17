# 鲁班例外(e)：npm/pip dist产物配置性修改

## 背景

鲁班skill的强制路由规则要求所有代码文件修改必须走鲁班（Claude Code）。但实际部署中存在一类场景：npm/pip全局安装的dist/build产物需要做配置性修改，走鲁班不合理。

## 例外(e)定义

**npm/pip全局安装包的dist/build产物中的配置性修改**——无git仓库、无项目上下文、`npm update`会覆盖的构建产物。

### 判断标准（全部满足才走例外）

1. 文件在`node_modules/`或`site-packages/`的`dist/`/`build/`下
2. 修改是配置性质（改常量/字符串值），不是逻辑修改
3. 无对应的项目源码workdir可走鲁班
4. 下次包管理器更新会覆盖此文件

### 如果项目源码存在且有workdir

**必须走鲁班改源码再重新build**，不能只改dist。

## 实际案例：skill-hub host绑定修改（2026-05-09）

### 场景

skill-hub CLI（npm全局安装）的`dist/server/index.js`中`host: '127.0.0.1'`需改为`'0.0.0.0'`以允许局域网访问。

### 为什么走例外而非鲁班

1. **文件路径**：`~/.npm-global/lib/node_modules/claude-skill-hub/dist/server/index.js`——在npm全局包的dist/下
2. **无git仓库**：npm全局安装目录没有.git，鲁班的diff/review功能无法使用
3. **无项目workdir**：源码在`/tmp/skillmanager`（临时clone），不是持久项目
4. **修改性质**：配置性（改一个字符串常量），不是逻辑修改
5. **会被覆盖**：下次`npm update`或`npm install -g .`会重写此文件

### 修改内容

```javascript
// 修改前
await app.listen({ port, host: '127.0.0.1' });

// 修改后
await app.listen({ port, host: '0.0.0.0' });
```

两端都改了：
- Linux: `/home/simon/.npm-global/lib/node_modules/claude-skill-hub/dist/server/index.js`
- Windows: `D:\Users\Administrator\AppData\Roaming\npm\node_modules\claude-skill-hub\dist\server\index.js`

### course-correct插件同步更新

`_is_code_file_operation()`函数新增`_LUBAN_EXEMPT_SUBSTRINGS`集合：

```python
_LUBAN_EXEMPT_PREFIXES = {
    "/etc/", "/proc/", "/sys/",
    "/tmp/", "/var/tmp/",
}

_LUBAN_EXEMPT_SUBSTRINGS = {
    "/node_modules/", "/site-packages/",
}
```

匹配逻辑：
- 前缀匹配：`file_path.startswith(exempt_path)`
- 子串匹配：`exempt_sub in file_path`

### 长期方案

如果需要持久化此类修改，正确做法是：fork项目→改源码→从fork重新build安装。改dist是紧急部署时的临时方案。

## 同类场景预判

| 场景 | 修改类型 | 走例外？ |
|------|----------|----------|
| 改npm包dist/下的host绑定 | 配置性 | ✅ |
| 改pip包site-packages/下的默认端口 | 配置性 | ✅ |
| 改npm包dist/下的业务逻辑 | 逻辑性 | ❌ 走鲁班改源码 |
| 改项目源码中node_modules/下的文件 | 依赖修改 | ❌ 走鲁班或改package.json |
| 改`/mnt/hdd/projects/`下的项目代码 | 项目代码 | ❌ 必须走鲁班 |
