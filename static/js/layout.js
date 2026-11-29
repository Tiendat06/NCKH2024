// Khung dashboard nhân viên: nút thu gọn sidebar, nút toàn màn hình, thông tin người dùng trên navbar.
// Các hàm được templates/index.html gọi sau khi khung đã render, nên giữ là hàm toàn cục.

const NARROW_SCREEN_QUERY = "(max-width: 991.98px)"; // khớp breakpoint trong css/dashboard/layout.css
const STAFF_ROLE_ID = "ROL0000002"; // nhân viên thường: không thấy mục Tài khoản, Nhân viên

// ---------- Sidebar ----------
// Trạng thái là một class trên <body>, CSS lo phần hiển thị:
//   màn rộng: mặc định mở rộng, "sidebar-collapsed" = thu về thanh icon
//   màn hẹp:  mặc định thanh icon, "sidebar-open" = mở ngăn kéo đè lên nội dung

function isNarrowScreen() {
  return window.matchMedia(NARROW_SCREEN_QUERY).matches;
}

function isSidebarExpanded() {
  const body = document.body.classList;
  return isNarrowScreen() ? body.contains("sidebar-open") : !body.contains("sidebar-collapsed");
}

function closeDrawer() {
  document.body.classList.remove("sidebar-open");
  syncSidebarState();
}

// Cập nhật aria-expanded của nút ☰ và lớp phủ sau ngăn kéo theo trạng thái hiện tại.
function syncSidebarState() {
  const toggleButton = document.getElementById("toggleButton");
  if (toggleButton) toggleButton.setAttribute("aria-expanded", String(isSidebarExpanded()));

  let backdrop = document.querySelector(".ui-sidebar-backdrop");
  const drawerOpen = isNarrowScreen() && document.body.classList.contains("sidebar-open");
  if (drawerOpen && !backdrop) {
    backdrop = document.createElement("div");
    backdrop.className = "ui-sidebar-backdrop";
    backdrop.addEventListener("click", closeDrawer);
    document.body.appendChild(backdrop);
  } else if (!drawerOpen && backdrop) {
    backdrop.remove();
  }
}

function collapsedSideBar() {
  const toggleButton = document.getElementById("toggleButton");
  if (!toggleButton) return;

  toggleButton.addEventListener("click", function () {
    document.body.classList.toggle(isNarrowScreen() ? "sidebar-open" : "sidebar-collapsed");
    syncSidebarState();
  });

  // Esc đóng ngăn kéo trên màn hẹp
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && document.body.classList.contains("sidebar-open")) closeDrawer();
  });

  // Đổi qua lại giữa màn rộng và màn hẹp: bỏ trạng thái của chế độ kia để không bị sót
  const narrowScreen = window.matchMedia(NARROW_SCREEN_QUERY);
  const onBreakpointChange = function () {
    document.body.classList.remove("sidebar-open", "sidebar-collapsed");
    syncSidebarState();
  };
  if (narrowScreen.addEventListener) {
    narrowScreen.addEventListener("change", onBreakpointChange);
  } else {
    narrowScreen.addListener(onBreakpointChange); // Safari < 14
  }

  syncSidebarState();
}

// ---------- Toàn màn hình ----------

function fullScreen() {
  const fullscreenButton = document.getElementById("navbar-bottom__icon--fullscreen");
  const page = document.getElementById("body");
  if (!fullscreenButton || !page) return;

  fullscreenButton.addEventListener("click", function () {
    const isFullscreen = document.fullscreenElement || document.webkitFullscreenElement;
    // Safari cũ chỉ có bản tiền tố webkit
    const toggle = isFullscreen
      ? document.exitFullscreen || document.webkitExitFullscreen
      : page.requestFullscreen || page.webkitRequestFullscreen;
    if (!toggle) return;

    const result = toggle.call(isFullscreen ? document : page);
    if (result && result.catch) {
      result.catch((error) => console.warn("Không chuyển được chế độ toàn màn hình:", error));
    }
  });
}

// ---------- Thông tin người dùng ----------
// Tên và ảnh đã được server render sẵn từ session; hàm này làm mới chúng, điền thẻ chào ở trang chủ
// và ẩn hai mục quản trị với nhân viên thường.

function getUserInformationForHeader() {
  fetch("/user/get_user_info")
    .then((response) => {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    })
    .then((user) => {
      try {
        localStorage.setItem("user_info", JSON.stringify(user));
      } catch (storageError) {
        // trình duyệt chặn hoặc đầy bộ nhớ: không ảnh hưởng phần hiển thị bên dưới
      }

      if (user.user_name) $("#navbar_username, #dashboard-username").text(user.user_name);
      if (user.user_img) $("#navbar_user_img, #dashboard_userimg").attr("src", user.user_img);

      if (user.role_id === STAFF_ROLE_ID) {
        $("#side-bar__account, #side-bar__user").addClass("d-none");
      }
    })
    .catch((error) => console.error("Không lấy được thông tin người dùng:", error));
}
