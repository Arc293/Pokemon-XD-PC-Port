@echo off
setlocal enabledelayedexpansion

set "PATCH_NAME=faint_recall_tweaks_ui.patch"
set "TARGET=games\xd\src\faint_recall.cpp"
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
        echo         Apply faint_recall_cmake.patch first, or place both files in H:\Pokemon-YL-Launcher.
        exit /b 1
    )
)

pushd "%REPO_DIR%"

if /i "%~1"=="revert" goto :revert

echo Checking %PATCH_NAME% against %REPO_DIR%...
git apply --reverse --check --ignore-whitespace "%PATCH_FILE%" >nul 2>&1
if !errorlevel! equ 0 (
    echo [INFO] Patch is already applied.
    goto :maybe_build
)

git apply --check --ignore-whitespace "%PATCH_FILE%"
if !errorlevel! neq 0 (
    echo [ERROR] Patch failed pre-check. Check `git status` or local edits.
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
echo [OK] Tweaks tab and Pokemon Faint Delay toggle applied cleanly.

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
    if !BUILD_ERR! equ 0 if exist "build\release\bin\xd_settings_test.exe" (
        echo Running xd_settings_test...
        "build\release\bin\xd_settings_test.exe"
        set BUILD_ERR=!errorlevel!
    )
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
