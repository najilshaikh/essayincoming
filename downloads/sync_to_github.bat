@echo off
cd /d "C:\Users\shaik\OneDrive\Documents\VS Code"
echo Staging changes...
git add .
echo.
set /p message="Enter commit message: "
git commit -m "%message%"
echo.
echo Pushing to GitHub...
git push
pause
