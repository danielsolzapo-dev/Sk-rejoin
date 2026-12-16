$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$fx="$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319"
if (!(Test-Path crypto.zip)) {
    Invoke-WebRequest 'https://api.nuget.org/v3-flatcontainer/bouncycastle.cryptography/2.6.2/bouncycastle.cryptography.2.6.2.nupkg' -OutFile crypto.zip
}
if ((Get-FileHash crypto.zip).Hash -ne '623936FB1FD171579C706390390711282898CF2C759A5167852E5AB82208F8CB') {throw 'Pacote incorreto'}
Expand-Archive -LiteralPath crypto.zip -DestinationPath crypto -Force
python -c "import ast,pathlib; p=pathlib.Path; tree=ast.parse(p('previous_update.py').read_text()); fn=next(x for x in tree.body if getattr(x,'name','')=='_powershell_script'); p('installer.bin').write_bytes(fn.body[0].value.func.value.value.lstrip().encode('utf-16le'))"
if ($LASTEXITCODE) {throw 'Falha ao incorporar instalador'}
& "$fx\csc.exe" /r:Microsoft.CSharp.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:crypto/lib/net461/BouncyCastle.Cryptography.dll /resource:crypto/lib/net461/BouncyCastle.Cryptography.dll,crypto /resource:BouncyCastle-LICENSE.md,license /resource:installer.bin,installer /resource:sample.json,sample /resource:sample.sig,signature /codepage:65001 /nologo /target:winexe /optimize+ /win32icon:sk.ico /out:RejoinDesk.exe /r:"$fx\WPF\PresentationCore.dll" /r:"$fx\WPF\PresentationFramework.dll" /r:"$fx\WPF\WindowsBase.dll" /r:System.Xaml.dll /r:System.Web.Extensions.dll Rejoin.cs Extras.cs Local.cs Release.cs DesktopTools.cs Updates.cs
if ($LASTEXITCODE) {throw 'Erro de compilação'}
foreach ($arg in '--test','--preview') {
    $p=Start-Process -FilePath "$PWD\RejoinDesk.exe" -ArgumentList $arg -Wait -PassThru -WindowStyle Hidden
    if ($p.ExitCode) {throw "Falha $arg $($p.ExitCode)"}
}
if ((Get-ChildItem SK-*.png).Count -lt 6) {throw 'Temas ausentes'}

$exe=(Resolve-Path ./RejoinDesk.exe).Path
if ((Get-Item $exe).VersionInfo.FileVersion -ne '0.15.7.0') { throw 'Versão incorreta' }
$confirm=$exe+'.confirm-'+[guid]::NewGuid().ToString('N')
$env:REJOIN_UPDATE_CONFIRM=$confirm
try {
    $proc=Start-Process -FilePath $exe -ArgumentList '--smoke' -WindowStyle Hidden -PassThru
    if (!$proc.WaitForExit(29000) -or $proc.ExitCode -ne 0 -or [IO.File]::ReadAllText($confirm) -ne 'ready') {throw 'Falha na confirmação da interface'}
} finally { $env:REJOIN_UPDATE_CONFIRM=$null }
Write-Host 'Inicialização confirmada'
