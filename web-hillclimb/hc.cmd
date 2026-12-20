@echo off
setlocal
REM hc.cmd - native Windows wrapper for web-hillclimb/scripts/hillclimb.py.

set "HERE=%~dp0"
set "SCRIPT=%HERE%scripts\hillclimb.py"

if not exist "%SCRIPT%" (
  echo hc: cannot find scripts\hillclimb.py next to %HERE% 1>&2
  exit /b 2
)

set "PY="
where python >nul 2>&1 && set "PY=python"
if not defined PY where python3 >nul 2>&1 && set "PY=python3"
if not defined PY where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
  echo hc: python 3 is not on PATH 1>&2
  exit /b 2
)

set "HILLCLIMB_BIN=hc"
set "STATE=.web-hillclimb\.current"
set "RUN=.web-hillclimb\ui"
if exist "%STATE%" (
  set /p RUN=<"%STATE%"
)

set "VERB=%~1"
if "%VERB%"=="" goto :usage
if /i "%VERB%"=="-h" goto :usage
if /i "%VERB%"=="--help" goto :usage
if /i "%VERB%"=="help" goto :usage

if /i "%VERB%"=="use" (
  if "%~2"=="" (
    echo hc use ^<run-dir^> 1>&2
    exit /b 2
  )
  if not exist ".web-hillclimb" mkdir ".web-hillclimb"
  > "%STATE%" echo %~2
  echo run dir: %~2
  exit /b 0
)

shift
set ARGS=
:collect
if [%1]==[] goto :collected
set ARGS=%ARGS% %1
shift
goto :collect
:collected

if /i "%VERB%"=="preflight" (
  %PY% "%SCRIPT%" preflight %ARGS%
  exit /b %ERRORLEVEL%
)

if /i "%VERB%"=="raw" (
  %PY% "%SCRIPT%" %ARGS%
  exit /b %ERRORLEVEL%
)

if /i "%VERB%"=="html" (
  %PY% "%SCRIPT%" compare-html "%RUN%" %ARGS%
  exit /b %ERRORLEVEL%
)

for %%V in (start finish next status logs settle lint discover state) do (
  if /i "%VERB%"=="%%V" (
    %PY% "%SCRIPT%" %VERB% "%RUN%" %ARGS%
    exit /b %ERRORLEVEL%
  )
)

%PY% "%SCRIPT%" %VERB% %ARGS%
exit /b %ERRORLEVEL%

:usage
echo hc - Web UI hillclimb (Windows, framework-agnostic)
echo.
echo   hc discover [--url URL] [--viewport desktop] [--limit 25]  discover interactive DOM controls (0 tokens)
echo   hc state list ^| add ^| remove ^| clear                       manage Modal / Drawer / Dropdown / Tab states
echo   hc lint [--path .] [--strict]                              free web design lint (0 tokens), writes lint.json
echo   hc preflight ^<web-path^> [--strict]                         0-token static web UI check
echo   hc start --url http://localhost:3000 --screen "Home" --criteria "hierarchy,responsive,readability"
echo   hc start                                                   capture viewports + states, write prompt, copy to clipboard
echo   hc start --reviewer-mode manual^|api^|subagent              choose reviewer mode (API requires --api)
echo   hc start --label final                                     final score, reusing the last kept captures
echo   hc start --strict-delta ^| --all-states                     control delta token filter on multi-state rounds
echo   hc finish 0 ^<reply^>                                        the baseline score
echo   hc finish ^<round^> --compare --clip                         blind A/B verdict -^> keep or revert
echo   hc finish ^<round^> --skeptic ^<reply^>                        contested round: skeptic follow-up -^> keep or revert
echo   hc settle "^<decision^>" ^| --list ^| --clear                  manage settled design decisions
echo   hc next ^| hc status ^| hc logs                              track progress ^& open findings
echo   hc html [round] [--summary] [--embed] [--open]             Slider + Hold + 2-Color Diff report (auto-summarizes at end)
echo   hc use ^<dir^>                                               switch run dir (remembered)
echo   hc raw ^<args...^>                                           anything else, passed to hillclimb.py
echo.
echo current run dir: %RUN%
if exist "%RUN%\config.json" (
  for /f "delims=" %%N in ('%PY% "%SCRIPT%" next "%RUN%" 2^>nul') do echo next: %%N
)
exit /b 0
