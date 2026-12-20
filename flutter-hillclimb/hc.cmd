@echo off
setlocal
REM hc.cmd - native Windows wrapper for hillclimb.py. No python path, no run-dir repetition.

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
set "STATE=.hillclimb\.current"
set "RUN=.hillclimb\ui"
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
  if not exist ".hillclimb" mkdir ".hillclimb"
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

for %%V in (start finish next status logs settle lint discover state nav reload) do (
  if /i "%VERB%"=="%%V" (
    %PY% "%SCRIPT%" %VERB% "%RUN%" %ARGS%
    exit /b %ERRORLEVEL%
  )
)

REM Unknown verb: forward directly to hillclimb.py
%PY% "%SCRIPT%" %VERB% %ARGS%
exit /b %ERRORLEVEL%

:usage
echo hc - Flutter UI hillclimb (Windows)
echo.
echo   hc preflight ^<dart-path^> [--strict]              0-token static Flutter UI check
echo   hc lint [--path lib] [--strict]                  free design lint (0 tokens), writes lint.json
echo   hc discover [--emu^|--device] [--limit N] [--all] discover interactive widgets (0 tokens)
echo   hc state list ^| add ^| remove ^| clear             manage BottomSheet / Dialog / inline UI states
echo   hc nav list ^| add ^| remove ^| clear ^| run         0-token return-to-screen navigation (hook / nav-steps)
echo   hc reload [--restart] [--emu^|--device]          0-token Hot Reload (VM Service) + return to screen
echo   hc start [--scroll N] [--stitch] [--themes ...]  capture, resize, write prompt ^& copy to clipboard
echo   hc start --screen "Checkout" --criteria "clarity,layout,spacing" --themes light,dark   (first time)
echo   hc start --label final                           final score, reusing the last kept captures
echo   hc start --strict-delta ^| --all-states           control delta token filter on multi-state rounds
echo   hc start --api gemini                            optional automated vision API call
echo   hc finish 0 ^<reply^>                              the baseline score
echo   hc finish ^<round^> --compare --clip               save the blind comparison -^> keep or revert
echo   hc finish ^<round^> --skeptic ^<reply^>              contested round: skeptic follow-up -^> keep or revert
echo   hc settle "^<decision^>" ^| --list ^| --clear        manage settled design decisions
echo   hc next ^| hc status ^| hc logs                    track progress ^& open findings
echo   hc html [round] [--summary] [--embed] [--open]   before/after + diff heatmap (auto-summarizes at end)
echo   hc use ^<dir^>                                     switch run dir (remembered)
echo   hc raw ^<args...^>                                 anything else, passed to hillclimb.py
echo.
echo current run dir: %RUN%
if exist "%RUN%\config.json" (
  for /f "delims=" %%N in ('%PY% "%SCRIPT%" next "%RUN%" 2^>nul') do echo next: %%N
)
exit /b 0
