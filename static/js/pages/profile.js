// Trang Cài đặt (templates/user/user_profile.html): đổi ảnh đại diện, sửa hồ sơ, đổi mật khẩu.
// Tách nguyên văn từ static/js/main.js; các hàm là toàn cục vì template gọi inline.

function handleUploadImgInProfile() {
  const fileInput = document.getElementById("fileInput");
  const img = document.getElementById("profile-img");

  const file = fileInput.files[0];

  if (file) {
    const reader = new FileReader();

    reader.onload = function (e) {
      img.src = e.target.result;
    };

    reader.readAsDataURL(file);
  }
}

function jsInUserProfile() {
  // change personal information
  $(document).ready(function () {
    $("#btn_submit_personal").click(function () {
      // console.log('hi world');
      $("#overlay").removeClass("d-none");
      var fullname = $("#fullname").val();
      var email = $("#email").val();
      var phone = $("#phone").val();
      var gender = $("#gender").val();
      var dob = $("#dob").val();

      var tmp_email = $("#tmp_email").val();
      var user_id = $("#user_id").val();
      var acc_id = $("#acc_id").val();
      var img = document.getElementById("fileInput");

      var formData = new FormData();
      formData.append("fullname", fullname);
      formData.append("email", email);
      formData.append("phone", phone);
      formData.append("gender", gender);
      formData.append("dob", dob);
      formData.append("tmp_email", tmp_email);
      formData.append("user_id", user_id);
      formData.append("acc_id", acc_id);
      formData.append("img", img.files[0]);

      $.ajax({
        url: "/user/profile/edit_personal_information",
        type: "POST",
        processData: false,
        contentType: false,
        data: formData,
        success: function (response) {
          $("#error_editing_user").html(response);
          $("#error_editing_user_outer").removeClass("d-none");
        },
        error: function (error) {
          console.log(error);
        },
        complete: function () {
          $("#overlay").addClass("d-none");
        },
      });
    });
  });

  // change pwd
  $(document).ready(function () {
    $("#btn_submit_change_pwd").click(function () {
      var currentPwd = $('#current_pwd').val();
      var newPwd = $('#new_pwd').val();
      var verifyPwd = $('#verify_pwd').val();

      var formData = new FormData();
      formData.append('currentPwd', currentPwd);
      formData.append('newPwd', newPwd);
      formData.append('verifyPwd', verifyPwd);

      $.ajax({
        url: "/user/profile/change_pwd",
        type: "POST",
        processData: false,
        contentType: false,
        data: formData,
        success: function (response) {
          $("#error_change_pwd_user").html(response);
          $("#error_change_pwd_user_outer").removeClass("d-none");
        },
        error: function (error) {
          console.log(error);
        },
        complete: function () {
          $("#overlay").addClass("d-none");
        },
      })
    })
  });
}
