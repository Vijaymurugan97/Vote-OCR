@echo off
setlocal
echo Building OCR Extractor EXE...

if not exist "venv\Scripts\activate" (
    echo [!] Virtual environment not found. Please create it and install requirements first.
    exit /b 1
)

call "venv\Scripts\activate"

if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist VoteOCR.spec del VoteOCR.spec

pyinstaller --noconfirm ^
    --clean ^
    --onefile ^
    --name VoteOCR ^
    --add-data "C:\poppler\poppler-25.11.0\Library\bin;poppler" ^
    --add-data "C:\Program Files\Tesseract-OCR\tessdata;tessdata" ^
    --hidden-import "pypdf._crypt_providers._cryptography" ^
    launcher.py

if errorlevel 1 (
    echo Build failed.
    exit /b 1
)

echo Build Completed! EXE located in dist\VoteOCR.exe
pause
endlocal
