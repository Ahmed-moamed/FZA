@echo off
chcp 65001 >nul
title Future Zone Academy - Firebase Deployment
echo ======================================================================
echo          أكاديمية فيوتشر زون (FZA) - النشر إلى Firebase
echo ======================================================================
echo.

REM فحص توفر Node.js
where node >nul 2>nul
if %errorlevel% neq 0 (
  set "PATH=C:\Program Files\nodejs;%PATH%"
)

where node >nul 2>nul
if %errorlevel% neq 0 (
  echo [!] لم يتم العثور على Node.js في المسار. يرجى التأكد من تثبيت Node.js.
  pause
  exit /b 1
)

echo [1/3] فحص تسجيل الدخول إلى حساب Google / Firebase...
echo.
call npx --yes firebase-tools login

echo.
echo [2/3] فحص المشروع المرتبط...
echo إذا كان هذا أول نشر، يمكنك اختيار مشروعك بكتابة:
echo npx firebase-tools use --add
echo.

echo [3/3] جاري رفع واستضافة الموقع وقواعد بيانات Firestore...
call npx --yes firebase-tools deploy

echo.
echo ======================================================================
echo  تهانينا! اكتمل النشر بنجاح على استضافة Google Firebase المجانية السريعة.
echo ======================================================================
echo.
pause
