// Trang Nhân viên (templates/user/user.html): thêm, sửa, xoá nhân viên qua AJAX.
// Tách nguyên văn từ static/js/main.js; các hàm là toàn cục vì template gọi inline.

function ajaxInUserManagement() {
  // add
  $(document).ready(function () {
    $("#btn_add").click(function () {
      let name_add = $("#full_name_add").val();
      let gender_add = $("#gender_add").val();
      let email_add = $("#email_add").val();
      let dob_add = $("#dob_add").val();
      let phone_add = $("#phone_add").val();

      $.ajax({
        url: "/user/add",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({
          name: name_add,
          gender: gender_add,
          email: email_add,
          dob: dob_add,
          phone: phone_add,
        }),
        success: function (response) {
          $("#error_adding_user").html(response);
          $("#error_adding_user_outer").removeClass("d-none");
          //console.log(response);
          //alert(response.message);
        },
        error: function (error) {
          console.log(error);
        },
      });
    });
  });

  // edit
  // $(document).ready(function() {
  //     $('#btn_edit').click(function() {
  //         let name_edit = $('#full_name_edit').val();
  //         let gender_edit = $('#gender_edit').val();
  //         let email_edit = $('#email_edit').val();
  //         let dob_edit = $('#dob_edit').val();
  //         let phone_edit = $('#phone_edit').val();
  //         let avatar_edit = $('#avatar_edit');
  //         var file = avatar_edit.prop('files')[0];

  //         let tmp_email = $('#tmp_email').val();
  //         let user_id = $('#user_id').val();
  //         let acc_id = $('#acc_id').val();

  //         $.ajax({
  //             url: '/user/edit',
  //             type: 'POST',
  //             contentType: false,
  //             data: JSON.stringify(
  //                 {
  //                     name : name_edit,
  //                     gender: gender_edit,
  //                     email: email_edit,
  //                     dob: dob_edit,
  //                     phone: phone_edit,
  //                     avatar: formData,
  //                     tmp_email: tmp_email,
  //                     user_id: user_id,
  //                     acc_id: acc_id,
  //                 }
  //             ),
  //             success: function(response) {
  //                 $('#error_editing_user').html(response)
  //                 $('#error_editing_user_outer').removeClass('d-none')
  //             },
  //             error: function(error) {
  //                 console.log(error);
  //             }
  //         });
  //     });
  // });

  // edit
  $(document).ready(function () {
    $("#btn_edit").click(function () {
      let name_edit = $("#full_name_edit").val();
      let gender_edit = $("#gender_edit").val();
      let email_edit = $("#email_edit").val();
      let dob_edit = $("#dob_edit").val();
      let phone_edit = $("#phone_edit").val();

      // Truy cập trực tiếp đối tượng tệp từ đối tượng jQuery prop('files')
      // let avatar_edit = $('#avatar_edit').prop('files')[0];

      let tmp_email = $("#tmp_email").val();
      let user_id = $("#user_id").val();
      let acc_id = $("#acc_id").val();
      let img = $("#img_edit").val();


      $.ajax({
        url: "/user/edit",
        type: "POST",
        // contentType: false,
        // processData: false,
        contentType: "application/json",
        data: JSON.stringify({
          name: name_edit,
          gender: gender_edit,
          email: email_edit,
          dob: dob_edit,
          phone: phone_edit,
          tmp_email: tmp_email,
          user_id: user_id,
          acc_id: acc_id,
          img: img,
        }),
        success: function (response) {
          $("#error_editing_user").html(response);
          $("#error_editing_user_outer").removeClass("d-none");
        },
        error: function (error) {
          console.log(error);
        },
      });
    });
  });

  $(document).ready(function () {
    $(".btn-show-details").on("click", function () {
      var name = $(this).data("name");
      var gender = $(this).data("gender");
      var email = $(this).data("email");
      var dob = $(this).data("dob");
      var phone = $(this).data("phone");
      var user_id = $(this).data("user_id");
      var acc_id = $(this).data("acc_id");
      var img_profile = $(this).data("img");

      // alert(userId)
      $("#full_name_edit").attr("value", name);
      $("#gender_edit").val(gender);
      $("#email_edit").attr("value", email);
      $("#dob_edit").val(dob);
      $("#phone_edit").val(phone);
      $("#tmp_email").attr("value", email);
      $("#user_id").attr("value", user_id);
      $("#acc_id").attr("value", acc_id);
      $("#img_edit").attr("value", img_profile);
    });
  });

  $(document).ready(function () {
    $(".btn-show-details-delete").on("click", function () {
      var id = $(this).data("id");
      var name = $(this).data("name");

      $("#userIdDelete").attr("value", id);
      $("#userNameDelete").attr("value", name);

      $("#userIdDelete-para").html("Bạn chắc chắn muốn xoá " + name + " ?");
    });
  });

  // delete
  $(document).ready(function () {
    $("#btn-delete").click(function () {
      var id = $("#userIdDelete").val();

      $.ajax({
        url: "/user/delete",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({
          id: id,
        }),
        success: function (response) {
          $("#error_delete_user").html(response);
          $("#error_delete_user_outer").removeClass("d-none");
        },
        error: function (error) {
          console.log(error);
        },
      });
    });
  });
}
