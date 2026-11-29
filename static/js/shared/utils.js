// Hàm tiện ích dùng chung cho mọi trang.
// Tách nguyên văn từ static/js/main.js; các hàm là toàn cục vì template gọi inline.

function removeQueryString(url) {
  var parts = url.split("?");
  var cleanedUrl = parts[0];
  return cleanedUrl;
}

function generateCode(length = 8) {
  const characters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  let result = '';
  const charactersLength = characters.length;
  for (let i = 0; i < length; i++) {
      result += characters.charAt(Math.floor(Math.random() * charactersLength));
  }
  return result;
}

function getCookie(cookieName) {
  var name = cookieName + "=";
  var decodedCookie = decodeURIComponent(document.cookie);
  var cookieArray = decodedCookie.split(";");
  for (var i = 0; i < cookieArray.length; i++) {
    var cookie = cookieArray[i];
    while (cookie.charAt(0) == " ") {
      cookie = cookie.substring(1);
    }
    if (cookie.indexOf(name) == 0) {
      return cookie.substring(name.length, cookie.length);
    }
  }
  return "";
}

// Đổi các ký tự đặc biệt của HTML thành entity, để chuỗi do người dùng gõ (tin nhắn, tên, ghi chú…) hiện ra
// đúng như chữ khi ghép vào HTML, thay vì được trình duyệt hiểu thành thẻ hay script (chống XSS).
// Dùng cho mọi giá trị động đặt vào template literal / chuỗi HTML, kể cả trong thuộc tính (src, id, title, data-*).
function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

// Gắn handler cho phần tử DOM, thay handler đã gắn trước đó bằng hàm này (cùng sự kiện) thay vì cộng thêm.
// Dùng cho các hàm init được gọi lại sau mỗi request AJAX ($(document).ajaxComplete).
function bindLatest(element, eventName, handler) {
  if (!element) return;
  var bound = element.__latestHandlers || (element.__latestHandlers = {});
  if (bound[eventName]) element.removeEventListener(eventName, bound[eventName]);
  bound[eventName] = handler;
  element.addEventListener(eventName, handler);
}
