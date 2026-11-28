// Trang Bệnh nhân (templates/patient/patient.html): sửa thông tin, xem hồ sơ khám.
// Tách nguyên văn từ static/js/main.js; các hàm là toàn cục vì template gọi inline.

function jsInPatient() {
  // delete
  $(document).ready(function () {
    $(".btn-show-details-delete").on("click", function () {
      var id = $(this).data("id");
      var name = $(this).data("name");

      $("#patientIdDelete").attr("value", id);
      $("#patientNameDelete").attr("value", name);

      $("#patientIdDelete-para").html("Bạn chắc chắn muốn xoá " + name + " ?");
    });
  });

  // $(document).ready(function(){
  //   $("#btn-delete").click(function(){
  //     var id = $("#patientIdDelete").val();

  //     $.ajax({
  //       url: "/patient/delete",
  //       type: "POST",
  //       contentType: "application/json",
  //       data: JSON.stringify({
  //         id: id
  //       }),
  //       success: function(response) {
  //         $("#error_delete_user").html(response);
  //         $("#error_delete_user_outer").removeClass("d-none");
  //       },
  //       error: function(error) {
  //         console.log(error);
  //       }
  //     });
  //   });
  // });

  // show details record
  $(document).ready(function () {
    $(".btn-show-details-medical-record").click(function () {
      var patient_id = $(this).data("patient_id");
      // console.log(patient_id);
      var name = $(this).data("name");

      $.ajax({
        url: "/patient/medical_record",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({
          patient_id: patient_id,
          name: name,
        }),
        success: function (response) {
          $("#more-patient-medical-record").html(response);
          // $("#error_editing_user_outer").removeClass("d-none");
        },
        error: function (error) {
          console.log(error);
        },
      });
    });
  });

  // show img of record
  $(document).ready(function () {
    $(".btn-show-details-xray-img").click(function () {
      var m_rec_id = $(this).data("m_rec_id");
      var img_before = $(this).data("img_before");
      var img_last = $(this).data("img_last");
      var medical_predict = $(this).data("medical_predict");

      console.log(img_before);
      console.log(img_last);
      console.log(medical_predict);
      console.log($(".img-left"));

      $("#img-left").attr("src", img_before);
      $("#img-right").attr("src", img_last);
      $("#medical_predict").val(medical_predict);
    });
  });

  // edit
  $(document).ready(function () {
    $(".btn-show-details").on("click", function () {
      var patient_id = $(this).data("patient_id");
      var name = $(this).data("name");
      var age = $(this).data("age");
      var img = $(this).data("img");
      var phone = $(this).data("phone");
      var PID = $(this).data("pid");
      var gender = $(this).data("gender");
      var address = $(this).data("address");
      var date_created = $(this).data("date_created");
      var dob = $(this).data("dob");
      var email = $(this).data("email");

      $("#patient_id").attr("value", patient_id);
      $("#full_name_edit").attr("value", name);
      $("#age_edit").attr("value", age);
      $("#phone_edit").val(phone);
      $("#PID_edit").attr("value", PID);
      $("#gender_edit").val(gender);
      $("#address_edit").attr("value", address);
      $("#dob_edit").val(dob);
      $("#email_edit").attr("value", email);
      $("#date_created_edit").attr("value", date_created);
      // $("#img_edit").attr("value", img_profile);
    });
  });

  $(document).ready(function () {
    $("#btn_edit").click(function () {
      let patient_id = $("#patient_id").val();
      let name_edit = $("#full_name_edit").val();
      let age_edit = $("#age_edit").val();
      let phone_edit = $("#phone_edit").val();
      let PID_edit = $("#PID_edit").val();
      let gender_edit = $("#gender_edit").val();
      let address_edit = $("#address_edit").val();
      let dob_edit = $("#dob_edit").val();
      let email_edit = $("#email_edit").val();
      let date_created = $("#date_created_edit").val();

      $.ajax({
        url: "/patient/edit",
        type: "POST",
        contentType: "application/json",
        data: JSON.stringify({
          patient_id: patient_id,
          name_edit: name_edit,
          age_edit: age_edit,
          phone_edit: phone_edit,
          PID_edit: PID_edit,
          gender_edit: gender_edit,
          address_edit: address_edit,
          dob_edit: dob_edit,
          email_edit: email_edit,
          date_created: date_created,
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
}
