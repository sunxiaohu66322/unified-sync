# 不死鸟 Phoenix V4.8 — Windows 安装脚本
# 支持 Windows 10/11
# 用法: 右键 → 使用PowerShell运行

param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$PHOENIX_DIR = "$env:USERPROFILE\.hermes\phoenix"
$HERMES_DIR = "$env:USERPROFILE\.hermes"
$SKINS_DIR = "$HERMES_DIR\skins"

Write-Host ""
Write-Host "============================================" -ForegroundColor Yellow
Write-Host "  Phoenix V4.8 Windows Installer" -ForegroundColor Yellow
Write-Host "  浴火不灭，迭代永生" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Yellow
Write-Host ""

# 检查Python
Write-Host "[1/6] 检查Python..." -ForegroundColor Cyan
try {
    $pyVer = python --version 2>&1
    Write-Host "  OK: $pyVer" -ForegroundColor Green
} catch {
    Write-Host "  错误: 未找到Python，请先安装Python 3.10+" -ForegroundColor Red
    Write-Host "  下载: https://www.python.org/downloads/" -ForegroundColor Yellow
    exit 1
}

# 检查pip
Write-Host "[2/6] 检查pip..." -ForegroundColor Cyan
try {
    pip --version 2>&1 | Out-Null
    Write-Host "  OK" -ForegroundColor Green
} catch {
    Write-Host "  错误: 未找到pip" -ForegroundColor Red
    exit 1
}

# 安装依赖
Write-Host "[3/6] 安装依赖..." -ForegroundColor Cyan
$REQUIREMENTS = Join-Path $PSScriptRoot "requirements.txt"
if (Test-Path $REQUIREMENTS) {
    pip install -r $REQUIREMENTS --quiet 2>&1 | Out-Null
    Write-Host "  OK" -ForegroundColor Green
} else {
    Write-Host "  跳过: 未找到requirements.txt" -ForegroundColor Yellow
}

# 创建目录
Write-Host "[4/6] 创建目录结构..." -ForegroundColor Cyan
$dirs = @(
    $HERMES_DIR,
    $PHOENIX_DIR,
    "$PHOENIX_DIR\core",
    "$PHOENIX_DIR\router",
    "$PHOENIX_DIR\executor",
    "$PHOENIX_DIR\memory",
    "$PHOENIX_DIR\self_heal",
    "$PHOENIX_DIR\integration",
    "$PHOENIX_DIR\security",
    "$PHOENIX_DIR\adapt",
    "$PHOENIX_DIR\sandbox",
    "$PHOENIX_DIR\workflow",
    "$PHOENIX_DIR\github",
    "$PHOENIX_DIR\desktop",
    "$PHOENIX_DIR\plugins",
    "$PHOENIX_DIR\config",
    "$PHOENIX_DIR\skills",
    "$PHOENIX_DIR\data",
    "$SKINS_DIR"
)
foreach ($d in $dirs) {
    if (!(Test-Path $d)) {
        New-Item -ItemType Directory -Path $d -Force | Out-Null
    }
}
Write-Host "  OK" -ForegroundColor Green

# 复制文件
Write-Host "[5/6] 复制文件..." -ForegroundColor Cyan
$source = $PSScriptRoot
$copied = 0

# 复制Python文件
Get-ChildItem -Path $source -Filter "*.py" -Recurse | ForEach-Object {
    $relPath = $_.FullName.Substring($source.Length + 1)
    $dest = Join-Path $PHOENIX_DIR $relPath
    $destDir = Split-Path $dest -Parent
    if (!(Test-Path $destDir)) {
        New-Item -ItemType Directory -Path $destDir -Force | Out-Null
    }
    Copy-Item $_.FullName $dest -Force
    $copied++
}

# 复制JSON配置
Get-ChildItem -Path $source -Filter "*.json" -Recurse | ForEach-Object {
    $relPath = $_.FullName.Substring($source.Length + 1)
    $dest = Join-Path $PHOENIX_DIR $relPath
    $destDir = Split-Path $dest -Parent
    if (!(Test-Path $destDir)) {
        New-Item -ItemType Directory -Path $destDir -Force | Out-Null
    }
    Copy-Item $_.FullName $dest -Force
    $copied++
}

# 复制皮肤
$skinSource = Join-Path $source "_package_skins\phoenix.yaml"
if (Test-Path $skinSource) {
    Copy-Item $skinSource "$SKINS_DIR\phoenix.yaml" -Force
    $copied++
}

Write-Host "  已复制 $copied 个文件" -ForegroundColor Green

# 配置Hermes
Write-Host "[6/6] 配置Hermes..." -ForegroundColor Cyan

# 配置皮肤
hermes config set display.skin phoenix 2>&1 | Out-Null
hermes config set display.streaming true 2>&1 | Out-Null
hermes config set display.tui_auto_resume_recent true 2>&1 | Out-Null

# 配置压缩和检查点
hermes config set compression.enabled true 2>&1 | Out-Null
hermes config set checkpoints.enabled true 2>&1 | Out-Null

# 启用插件
hermes config set plugins.enabled '[phoenix-full, disk-cleanup, kanban, observability]' 2>&1 | Out-Null

Write-Host "  OK" -ForegroundColor Green

# 交互式配置三方API
Write-Host ""
Write-Host "============================================" -ForegroundColor Yellow
Write-Host "  配置三方API（路由用）" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Yellow
Write-Host ""

$defaultBase = "https://inference-api.nousresearch.com/v1"
$defaultModel = "xiaomi/mimo-v2.5"

Write-Host "默认配置:" -ForegroundColor Gray
Write-Host "  Provider: Nous Portal"
Write-Host "  Base URL: $defaultBase"
Write-Host "  Model: $defaultModel"
Write-Host ""

$customProvider = Read-Host "自定义Provider名称 (回车跳过用默认)"
if ($customProvider) {
    $customBase = Read-Host "Base URL (回车跳过用默认: $defaultBase)"
    if (!$customBase) { $customBase = $defaultBase }
    $customModel = Read-Host "Model名称 (回车跳过用默认: $defaultModel)"
    if (!$customModel) { $customModel = $defaultModel }
    $customKey = Read-Host "API Key"
    
    hermes config set router.models.chat.primary "$customProvider/$customModel" 2>&1 | Out-Null
    hermes config set router.models.code_medium.primary "$customProvider/$customModel" 2>&1 | Out-Null
    Write-Host "  已配置: $customProvider ($customBase)" -ForegroundColor Green
} else {
    Write-Host "  使用默认配置" -ForegroundColor Green
}

# 配置兜底模型
Write-Host ""
Write-Host "============================================" -ForegroundColor Yellow
Write-Host "  配置兜底模型（三方欠费时自动切换）" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Yellow
Write-Host ""

$fbProvider = Read-Host "兜底模型Provider名称 (如 xiaomi, 回车跳过)"
if ($fbProvider) {
    $fbBase = Read-Host "兜底模型Base URL (回车跳过: https://token-plan-cn.xiaomimimo.com/v1)"
    if (!$fbBase) { $fbBase = "https://token-plan-cn.xiaomimimo.com/v1" }
    $fbModel = Read-Host "兜底模型名称 (回车跳过: xiaomi/mimo-v2.5)"
    if (!$fbModel) { $fbModel = "xiaomi/mimo-v2.5" }
    $fbKey = Read-Host "兜底模型API Key"
    
    hermes config set router.primary_model.provider $fbProvider 2>&1 | Out-Null
    hermes config set router.primary_model.model $fbModel 2>&1 | Out-Null
    hermes config set router.primary_model.base_url $fbBase 2>&1 | Out-Null
    hermes config set credit_monitor.enabled true 2>&1 | Out-Null
    hermes config set credit_monitor.auto_fallback_to_primary true 2>&1 | Out-Null
    Write-Host "  已配置兜底: $fbProvider ($fbModel)" -ForegroundColor Green
} else {
    Write-Host "  跳过兜底配置" -ForegroundColor Yellow
}

# 完成
Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  Phoenix V4.8 安装完成！" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ""
Write-Host "重启 Hermes 生效: hermes restart" -ForegroundColor Yellow
Write-Host "查看状态: hermes status" -ForegroundColor Gray
Write-Host ""
