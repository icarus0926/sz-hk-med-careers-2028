@echo off
setlocal
pushd "%~dp0"
powershell.exe -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $src=(Resolve-Path -LiteralPath 'skills/sz-hk-careers').Path; if(!(Test-Path 'data/careers.sqlite3')){throw 'Missing data/careers.sqlite3'}; $paths=@((Join-Path $HOME '.codex/skills'),(Join-Path $HOME '.gemini/config/skills')) | Where-Object {Test-Path -LiteralPath $_}; if(!$paths){throw 'No local skill directory found'}; foreach($base in $paths){$dst=Join-Path $base 'sz-hk-careers'; if(Test-Path -LiteralPath $dst){$old=Get-Item -LiteralPath $dst -Force; if($old.LinkType -ne 'Junction' -or $old.Target[0] -ne $src){throw ('Existing skill left untouched '+$dst)}}}; foreach($base in $paths){$dst=Join-Path $base 'sz-hk-careers'; if(!(Test-Path -LiteralPath $dst)){$null=New-Item -ItemType Junction -Path $dst -Target $src}; python -X utf8 (Join-Path $dst 'scripts/guide.py') start | Out-Null; if($LASTEXITCODE -ne 0){throw 'Skill start failed'}; Write-Output ('Ready '+$dst)}"
if errorlevel 1 (popd & exit /b 1)
popd
echo Open a new agent chat and invoke $sz-hk-careers.
if /i not "%1"=="--quiet" pause
