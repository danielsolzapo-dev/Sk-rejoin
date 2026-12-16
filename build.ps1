$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$fx="$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319"
& "$fx\csc.exe" /codepage:65001 /nologo /target:winexe /optimize+ /win32icon:sk.ico /out:SK-Rejoin-03.exe /r:"$fx\WPF\PresentationCore.dll" /r:"$fx\WPF\PresentationFramework.dll" /r:"$fx\WPF\WindowsBase.dll" /r:System.Xaml.dll /r:System.Web.Extensions.dll Rejoin.cs Extras.cs Local.cs
if ($LASTEXITCODE) {throw 'Erro de compilação'}
foreach ($arg in '--test','--preview') {
    $p=Start-Process -FilePath "$PWD\SK-Rejoin-03.exe" -ArgumentList $arg -Wait -PassThru -WindowStyle Hidden
    if ($p.ExitCode) {throw "Falha $arg $($p.ExitCode)"}
}
if ((Get-ChildItem SK-*.png).Count -lt 6) {throw 'Temas ausentes'}
