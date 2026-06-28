@echo off
setlocal
set PYTHON_EXE=python

if exist .venv\Scripts\python.exe (
    set PYTHON_EXE=.venv\Scripts\python.exe
) else (
    %PYTHON_EXE% -m venv .venv
    if errorlevel 1 exit /b 1
    set PYTHON_EXE=.venv\Scripts\python.exe
)

%PYTHON_EXE% -m pip install -r requirements.txt
%PYTHON_EXE% wsgi.py
