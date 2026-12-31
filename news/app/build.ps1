param([string[]]$Only=@('AI_News','OmniDeckReader'))
$ErrorActionPreference='Stop'
Push-Location $PSScriptRoot
try {
 foreach($name in $Only){
  $source=if($name -eq 'AI_News'){'App.cs'}else{"$name.cs"}
  & "$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /win32icon:AI_News.ico /platform:x64 /codepage:65001 "/out:$name.exe" /reference:Microsoft.Web.WebView2.Core.dll /reference:Microsoft.Web.WebView2.WinForms.dll /reference:System.Web.Extensions.dll $source
  if($LASTEXITCODE){throw "Build of $name failed"}
 }
} finally {Pop-Location}
