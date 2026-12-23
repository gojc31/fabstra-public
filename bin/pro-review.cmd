@echo off
rem pro-review shim for cmd/PowerShell: bounded read-only diff/file review via astrapro (GPT-6.2 Sol / GPT-6 Pro)
setlocal
set "PRO_REVIEW_PY=%~dp0..\scripts\pro_review.py"
if not exist "%PRO_REVIEW_PY%" if defined MODEL_ROUTER_HOME set "PRO_REVIEW_PY=%MODEL_ROUTER_HOME%\scripts\pro_review.py"
if not exist "%PRO_REVIEW_PY%" set "PRO_REVIEW_PY=%USERPROFILE%\model-router\scripts\pro_review.py"
python "%PRO_REVIEW_PY%" %*
exit /b %ERRORLEVEL%
