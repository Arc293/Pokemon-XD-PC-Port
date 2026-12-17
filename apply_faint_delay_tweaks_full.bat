@echo off
setlocal enabledelayedexpansion

set "PATCH_NAME=faint_delay_tweaks_full.patch"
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
        exit /b 1
    )
)

pushd "%REPO_DIR%"

if /i "%~1"=="revert" goto :revert

echo Checking %PATCH_NAME% against %REPO_DIR%...
git apply --reverse --check --ignore-whitespace "%PATCH_FILE%" >nul 2>&1
if !errorlevel! equ 0 (
    echo [INFO] Consolidated labeled patch is already applied.
    goto :maybe_build
)

REM Cleanly reverse the 3 earlier split patches if they are currently applied
for %%P in (faint_recall_tweaks_testfix.patch faint_recall_tweaks_ui.patch faint_recall_cmake.patch) do (
    if exist "%~dp0%%P" (
        git apply --reverse --check --ignore-whitespace "%~dp0%%P" >nul 2>&1
        if !errorlevel! equ 0 (
            echo [INFO] Reversing earlier split patch %%P...
            git apply --reverse --ignore-whitespace --whitespace=nowarn "%~dp0%%P"
        )
    )
)

git apply --check --ignore-whitespace "%PATCH_FILE%"
if !errorlevel! neq 0 (
    echo [ERROR] Patch failed pre-check.
    echo         If you already applied the earlier unlabeled patches and deleted those .patch files,
    echo         reset the 9 touched files on Animation-Tweaks first and re-run this script.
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
echo [OK] Labeled consolidated patch applied cleanly across all 10 files.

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
