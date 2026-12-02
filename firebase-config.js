// =========================================================================
// Future Zone Academy (FZA) - إعدادات الاتصال بـ Firebase & Firestore
// =========================================================================
// 1. ادخل على Firebase Console: https://console.firebase.google.com/
// 2. اختر مشروعك (أو أنشئ مشروع جديد باسم Future Zone Academy)
// 3. اذهب إلى Project Settings (علامة الترس) -> General -> في الأسفل اختر Web App (أيقونة </>)
// 4. انسخ بيانات firebaseConfig وضعها مكان القيم الموجودة بالأسفل:
// =========================================================================

const firebaseConfig = {
  apiKey: "PASTE_YOUR_API_KEY_HERE",
  authDomain: "PASTE_YOUR_PROJECT_ID.firebaseapp.com",
  projectId: "PASTE_YOUR_PROJECT_ID",
  storageBucket: "PASTE_YOUR_PROJECT_ID.appspot.com",
  messagingSenderId: "PASTE_YOUR_MESSAGING_SENDER_ID",
  appId: "PASTE_YOUR_APP_ID"
};

// هل تم ضبط بيانات فايربيز من قبل المستخدم؟
const isFirebaseConfigured = () => {
  return typeof firebaseConfig !== 'undefined' && 
         firebaseConfig.apiKey && 
         firebaseConfig.apiKey !== "PASTE_YOUR_API_KEY_HERE" &&
         firebaseConfig.projectId !== "PASTE_YOUR_PROJECT_ID";
};

if (typeof window !== 'undefined') {
  window.FZA_FIREBASE_CONFIG = firebaseConfig;
  window.isFirebaseConfigured = isFirebaseConfigured;
}
