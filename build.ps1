$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$fx="$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319"
& "$fx\csc.exe" /codepage:65001 /nologo /target:winexe /optimize+ /win32icon:sk.ico /out:RejoinDesk.exe /r:"$fx\WPF\PresentationCore.dll" /r:"$fx\WPF\PresentationFramework.dll" /r:"$fx\WPF\WindowsBase.dll" /r:System.Xaml.dll /r:System.Web.Extensions.dll Rejoin.cs Extras.cs Local.cs Release.cs
if ($LASTEXITCODE) {throw 'Erro de compilação'}
foreach ($arg in '--test','--preview') {
    $p=Start-Process -FilePath "$PWD\RejoinDesk.exe" -ArgumentList $arg -Wait -PassThru -WindowStyle Hidden
    if ($p.ExitCode) {throw "Falha $arg $($p.ExitCode)"}
}
if ((Get-ChildItem SK-*.png).Count -lt 6) {throw 'Temas ausentes'}

$exe=(Resolve-Path ./RejoinDesk.exe).Path
if ((Get-Item $exe).VersionInfo.FileVersion -ne '0.15.6.0') { throw 'Versão incorreta' }
$confirm=$exe+'.confirm-'+[guid]::NewGuid().ToString('N')
$env:REJOIN_UPDATE_CONFIRM=$confirm
try {
    $proc=Start-Process -FilePath $exe -ArgumentList '--smoke' -WindowStyle Hidden -PassThru
    if (!$proc.WaitForExit(29000) -or $proc.ExitCode -ne 0 -or [IO.File]::ReadAllText($confirm) -ne 'ready') {throw 'Falha na confirmação da interface'}
} finally { $env:REJOIN_UPDATE_CONFIRM=$null }
Write-Host 'Inicialização confirmada'
