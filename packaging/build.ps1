param(
    [string]$Version = '3.0.0',
    [switch]$SkipFrontend,
    [switch]$SkipInstaller
)

$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location -LiteralPath $root

function Step([string]$text) { Write-Host "`n==> $text" -ForegroundColor Cyan }
function Need([string]$name, [scriptblock]$check, [string]$hint) {
    try { & $check | Out-Null } catch { throw "$name 不可用。$hint" }
}

Step '检查工具链'
Need 'Python 3.10+' { python -c "import sys; assert sys.version_info >= (3,10)" } '安装 64 位 Python 3.10+ 并加入 PATH。'
Need 'Node.js 18+' { node -e "if(parseInt(process.versions.node)<18)process.exit(1)" } '安装 Node.js 18+（含 npm）。'
Write-Host ("    python: " + (python --version))
Write-Host ("    node:   " + (node --version))

Step '准备构建环境 .venv'
$python = Join-Path $root '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { python -m venv .venv }
& $python -m pip install --disable-pip-version-check -q --upgrade pip
& $python -m pip install --disable-pip-version-check -q -r requirements.txt
& $python -m pip install --disable-pip-version-check -q pyinstaller
# 可选：装了 pywebview 才有独立窗口，否则退回默认浏览器
& $python -m pip install --disable-pip-version-check -q pywebview 2>$null
Write-Host '    依赖就绪'

if (!$SkipFrontend) {
    Step '构建前端'
    if (!(Test-Path 'frontend\node_modules')) { npm ci --prefix frontend }
    npm run build --prefix frontend
    if (!(Test-Path 'frontend\dist\index.html')) { throw '前端构建失败：frontend/dist 不存在。' }
} else {
    Write-Host '    跳过前端构建'
}

Step '收集 node 运行时'
$nodeExe = (Get-Command node).Source
if (!$nodeExe -or !(Test-Path $nodeExe)) { throw '找不到 node.exe，无法打包 PinDou 转换。' }
New-Item -ItemType Directory -Force -Path node | Out-Null
Copy-Item $nodeExe 'node\node.exe' -Force
Write-Host ("    node.exe -> {0:N1} MB" -f ((Get-Item 'node\node.exe').Length / 1MB))

Step 'PyInstaller 打包'
& $python -m PyInstaller --noconfirm --clean --log-level WARN BeadStudio.spec
if (!(Test-Path 'dist\BeadStudio\BeadStudio.exe')) { throw '打包失败：dist\BeadStudio\BeadStudio.exe 不存在。' }

$size = (Get-ChildItem 'dist\BeadStudio' -Recurse -File | Measure-Object -Property Length -Sum).Sum
Write-Host ("    产物: dist\BeadStudio ({0:N0} MB)" -f ($size / 1MB))

if (!$SkipInstaller) {
    Step '生成安装包'
    $candidates = @(
        (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
        (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe'),
        (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
    ) | Where-Object { $_ -and (Test-Path $_) }

    if (!$candidates) {
        Write-Host '    未安装 Inno Setup 6，跳过安装包生成。' -ForegroundColor Yellow
        Write-Host '    下载: https://jrsoftware.org/isdl.php   或执行: choco install innosetup'
        return
    }
    $iscc = @($candidates)[0]
    & $iscc "/DMyAppVersion=$Version" 'packaging\BeadStudio.iss'
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup 编译失败。' }
    Get-ChildItem 'release' -Filter *.exe | ForEach-Object {
        Write-Host ("    安装包: {0} ({1:N0} MB)" -f $_.FullName, ($_.Length / 1MB))
    }
}

Step '完成'
Write-Host '    绿色版: dist\BeadStudio\BeadStudio.exe'
