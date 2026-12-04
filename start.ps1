# CTIA 一键启动：确保数据集存在，起服务，开浏览器
$ErrorActionPreference = "Stop"
$port = if ($args.Count -ge 1) { $args[0] } else { 8770 }
$root = Split-Path -Parent $MyInvocation.MyCommand.Definition
if (-not (Test-Path "$root\data\audit_dataset.json")) {
    Write-Host "未找到数据集，正在构建 build_dataset.py ..."
    python "$root\build_dataset.py"
}
Write-Host "启动 CTIA 于 http://localhost:$port"
Start-Process "http://localhost:$port"
python "$root\server.py" $port
