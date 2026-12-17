@echo off
setlocal enabledelayedexpansion

set "PATCH_NAME=faint_recall_cmake.patch"
set "OLD_PATCH=faint_recall_sync.patch"
set "TARGET=games\xd\CMakeLists.txt"
set "PATCH_FILE=%~dp0%PATCH_NAME%"

if not exist "%PATCH_FILE%" (
    echo [ERROR] Could not find %PATCH_NAME% next to this script.
    echo         Place both %PATCH_NAME% and %~nx0 in H:\Pokemon-YL-Launcher and re-run.
    exit /b 1
)

set "REPO_DIR=%~dp0"
if not exist "%REPO_DIR%%TARGET%" (
    if exist "H:\Pokemon-YL-Launcher\%TARGET%" (
        set "REPO_DIR=H:\Pokemon-YL-Launcher\"
    ) else (
        echo [ERROR] Could not locate %TARGET%.
        echo         Move both files into your Pokemon-YL-Launcher repo root and run again.
        exit /b 1
    )
)

pushd "%REPO_DIR%"

if /i "%~1"=="revert" goto :revert

REM If the earlier direct snapshot patch was applied, revert it so snapshot/ stays clean
if exist "%~dp0%OLD_PATCH%" (
    git apply --reverse --check --ignore-whitespace "%~dp0%OLD_PATCH%" >nul 2>&1
    if !errorlevel! equ 0 (
        echo [INFO] Reverting earlier snapshot patch so snapshot/ stays clean...
        git apply --reverse --ignore-whitespace --whitespace=nowarn "%~dp0%OLD_PATCH%"
    )
)

echo Checking %PATCH_NAME% against %REPO_DIR%...
git apply --reverse --check --ignore-whitespace "%PATCH_FILE%" >nul 2>&1
if !errorlevel! equ 0 (
    echo [INFO] Patch is already applied.
    goto :maybe_build
)

git apply --check --ignore-whitespace "%PATCH_FILE%"
if !errorlevel! neq 0 (
    echo [ERROR] Patch failed pre-check. Check `git status` or local edits in games\xd\CMakeLists.txt.
    popd
    exit /b 1
)

echo Applying %PATCH_NAME%...
git apply --ignore-whitespace --whitespace=nowarn "%PATCH_FILE%"
if !errorlevel! neq 0 (
    echo [ERROR] git apply failed.
    popd
    exit /b 1
)
echo [OK] Patch applied cleanly to games\xd\CMakeLists.txt and games\xd\src\faint_recall.cpp.

:maybe_build
if /i "%~1"=="nobuild" (
    echo Skipping build ^(nobuild flag passed^).
    popd
    exit /b 0
)

if exist "build.bat" (
    echo Building release...
    call build.bat release
    set BUILD_ERR=!errorlevel!
    popd
    exit /b !BUILD_ERR!
)

popd
exit /b 0

:revert
echo Reverting %PATCH_NAME%...
git apply --reverse --ignore-whitespace --whitespace=nowarn "%PATCH_FILE%"
if !errorlevel! neq 0 (
    echo [ERROR] Could not revert patch ^(it may not be applied^).
    popd
    exit /b 1
)
echo [OK] Patch reverted cleanly.
popd
exit /b 0
