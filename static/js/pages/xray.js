// Trang Phân tích X-quang (templates/xray/xray.html và fragment change_range.html):
// upload ảnh, thanh trượt ngưỡng, vẽ khung tay, lưu hồ sơ, phân đoạn cơ quan.
// Tách nguyên văn từ static/js/main.js; các hàm là toàn cục vì template gọi inline.

function downloadImage() {
  // var imgElement = document.getElementById("xray-img--output");

  var imageUrl = document.getElementById("xray-img--output").src;

  // Sử dụng Fetch API để tải hình ảnh từ URL
  fetch(imageUrl)
    .then((response) => response.blob()) // Chuyển đổi dữ liệu hình ảnh thành Blob
    .then((blob) => {
      // Tạo một URL từ Blob
      var url = window.URL.createObjectURL(blob);

      // Tạo một phần tử <a> để tạo ra một liên kết tải xuống
      var a = document.createElement("a");
      a.href = url;
      a.download = "image.jpg"; // Tên tệp khi tải xuống

      // Thêm phần tử <a> vào body
      document.body.appendChild(a);

      // Kích hoạt sự kiện click trên phần tử <a>
      a.click();

      // Xóa URL của Blob sau khi tải xuống hoàn tất
      window.URL.revokeObjectURL(url);
    });
}

function onClickItem(event) {
  console.log('hi world')
  var itemId = event.target.id;


}

function sumUpManualBoundingBoxAndDownloadInXray() {
  // edit and download file
  $(document).ready(function () {
    // document.addEventListener("DOMContentLoaded", function () {
    var canvas = document.getElementById("canvas");
    var ctx = canvas.getContext("2d");
    var realImg = document.getElementById("xray-img--output");
    var image = document.getElementById("img_link_download");
    // console.log(image);
    // var imgSrc = image.src;
    // image.src = removeQueryString(imgSrc);
    var editBtn = document.getElementById("editing");
    var downloadBtn = document.getElementById("downloading");
    var undoBtn = document.getElementById("btn-undo-xray");
    var redoBtn = document.getElementById("btn-redo-xray");
    // Nút chỉnh khung / tải xuống chỉ render khi đã có ảnh kết quả: chưa có thì không có gì để gắn
    if (!editBtn || !downloadBtn) return;

    // Trạng thái vẽ gắn với chính phần tử canvas: hàm này chạy lại sau mỗi AJAX nhưng vẫn dùng lại khung đã vẽ.
    // Chỉ khi gặp canvas mới (fragment change_range.html thay canvas) mới khởi tạo và đặt kích thước
    // (đặt width/height sẽ xoá hình trên canvas).
    var state = canvas.__drawState;
    if (!state) {
      state = canvas.__drawState = {
        boundingBoxes: [], hashMapData: [], hashMapNote: [],
        redoStackBB: [], redoStackHM: [], redoStackNote: [],
        currentBox: null, isDownloading: false,
      };
      canvas.width = 330;
      canvas.height = 330;
    }
    var isClickOnBoundingBox = false;
    var redoStackBB = state.redoStackBB;
    var redoStackHM = state.redoStackHM;
    var redoStackNote = state.redoStackNote;
    var boundingBoxes = state.boundingBoxes;
    var hashMapData = state.hashMapData;
    var hashMapNote = state.hashMapNote;

    var isDrawing = false;
    var startX, startY, endX, endY;

    // Sự kiện khi nhấn nút "Edit"
    bindLatest(editBtn, "click", function (e) {
      // var imgSplit = image.src.split('?')
      // image.src = imgSplit[0];
      // console.log("split:"+image.src);

      // console.log("Width:"+image.width);
      // console.log("Height:"+image.height);

      // canvas.width = ( image.width) ;
      // canvas.height = ( image.height) ;
      // canvas.width = canvas.clientWidth;
      // canvas.height = canvas.clientHeight;

      // image.src = imgSplit[0]+"?"+imgSplit[1];
      canvas.style.objectFit = "contain";

      image.style.display = "none";
      canvas.style.display = "block";
      realImg.style.display = "none";
      document.getElementById("xray-btn--undo").style.display = "block";
      document.getElementById("xray-btn--redo").style.display = "block";
      isDrawing = true;
    });


    function redrawCanvas() {
      isDrawing = true;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(image, 0, 0); // Vẽ lại hình ảnh
      boundingBoxes.forEach(function (box) {
        ctx.beginPath();
        ctx.rect(
          box.startX,
          box.startY,
          box.endX - box.startX,
          box.endY - box.startY
        );

        ctx.strokeStyle = "red";
        ctx.lineWidth = 2;
        ctx.stroke();

        // Vẽ lựa chọn lên bounding box
        if (box.option) {
          ctx.font = "12px Arial";
          ctx.textBaseline = "top"; // Đặt baseline văn bản

          // Tính toán kích thước văn bản
          var textWidth = ctx.measureText(box.option).width;
          var textHeight = 12; // 12px Arial

          // Vẽ nền đỏ cho văn bản
          ctx.fillStyle = "red";
          ctx.fillRect(box.startX, box.startY - 13, textWidth, textHeight);

          // Vẽ văn bản trắng lên trên
          ctx.fillStyle = "white";
          ctx.fillText(box.option, box.startX, box.startY - 13);
        }
      });
    }


    bindLatest(canvas, "mousedown", function (e) {
      if (!isClickOnBoundingBox) {
        isDrawing = true;
        startX = e.offsetX;
        startY = e.offsetY;
      } else {
        isDrawing = false;
      }
    });

    bindLatest(canvas, "mousemove", function (e) {
      if (isDrawing) {
        var currentX = e.offsetX;
        var currentY = e.offsetY;

        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(image, 0, 0); // Vẽ lại hình ảnh

        // Vẽ lại tất cả các bounding box đã lưu
        boundingBoxes.forEach(function (box) {
          ctx.beginPath();
          ctx.rect(
            box.startX,
            box.startY,
            box.endX - box.startX,
            box.endY - box.startY
          );
          ctx.strokeStyle = "red";
          ctx.lineWidth = 2;
          ctx.stroke();

          // Vẽ lựa chọn lên bounding box
          if (box.option) {
            ctx.font = "12px Arial";
            ctx.textBaseline = "top"; // Đặt baseline văn bản

            // Tính toán kích thước văn bản
            var textWidth = ctx.measureText(box.option).width;
            var textHeight = 12; // 12px Arial

            // Vẽ nền đỏ cho văn bản
            ctx.fillStyle = "red";
            ctx.fillRect(box.startX, box.startY - 13, textWidth, textHeight);

            // Vẽ văn bản trắng lên trên
            ctx.fillStyle = "white";
            ctx.fillText(box.option, box.startX, box.startY - 13);
          }
        });

        ctx.beginPath();
        ctx.rect(startX, startY, currentX - startX, currentY - startY);
        ctx.strokeStyle = "red";
        ctx.lineWidth = 2;
        ctx.stroke();
      }
    });

    bindLatest(canvas, "mouseup", function () {
      isDrawing = false;
      // isDownloadOk = true;
      endX = event.offsetX;
      endY = event.offsetY;
      state.currentBox = { startX: startX, startY: startY, endX: endX, endY: endY }; // Lưu bounding box đang được vẽ vào biến tạm thời
      //$("#selectOptionModal").modal("show"); // Hiển thị modal

      isClickOnBoundingBox = false;
      var modal = document.getElementById("selectOptionModal");
      modal.classList.add("show");
      modal.style.display = "block";
      modal.setAttribute("aria-modal", "true");
      modal.setAttribute("aria-hidden", "false");
    });

    bindLatest(undoBtn, "click", function () {
      if (boundingBoxes.length != 0 && hashMapData.length != 0) {
        var itemBB = boundingBoxes.pop();
        redoStackBB.push(itemBB);
        redrawCanvas();
        var itemHM = hashMapData.pop();
        redoStackHM.push(itemHM);

        var itemNote = hashMapNote.pop();
        redoStackNote.push(itemNote);

        writeDataToFront(hashMapData, hashMapNote);
        isDrawing = false;
      }
    });

    bindLatest(redoBtn, "click", function () {
      if (redoStackBB.length != 0 && redoStackHM.length != 0) {
        isDrawing = false;
        boundingBoxes.push(redoStackBB.pop());
        redrawCanvas();
        hashMapData.push(redoStackHM.pop());
        hashMapNote.push(redoStackNote.pop());
        writeDataToFront(hashMapData, hashMapNote);
        isDrawing = false;
      }
    });

    function writeDataToFront(hashMapData, hashMapNote) {
      var htmlContent = "";
      var indexNote = 0;
      hashMapData.forEach(function (item) {

        htmlContent +=
          "<div style='cursor: pointer' class='text-light xray-predict__item w-100 mb-2'>" +
          "<div class='xray-predict__title d-flex flex-wrap mb-2'>" +
          "<p class='mb-0 w-75 text-left text-secondary'>" +
          escapeHtml(item) + ' (' + escapeHtml(hashMapNote[indexNote]) + ')' +
          "</p>" +
          "<div class='w-25 text-right'>" +
          "<input type='hidden' class='delete-doctor-predict' value='" +
          escapeHtml(item) +
          "' />" +
          "<i onclick='onClickItem(event)' id='" +
          escapeHtml(item) +
          "' style='font-size: 18px' class='doctor-predict-icon fa-solid fa-pen-to-square text-right text-danger'></i>" +
          "</div>" +
          "</div>" +
          "<div style='height: 5px;background-color: #ccc;border-radius: 10px;overflow: hidden;' class='xray-percent--outer w-100'>" +
          "<div style='width: 100%; background-color: red' class='xray-percent h-100'></div>" +
          "</div>" +
          "</div>";

        indexNote++;
      });
      // <i class="fa-solid fa-pen-to-square"></i>
      $("#profile").html(htmlContent);
    }

    // Sự kiện khi nhấn nút "Save" trong modal
    bindLatest(document.getElementById("saveOption"), "click", function () {
      var selectedOption = document.getElementById("options").value;
      var noteOption = document.getElementById("note-id").value;
      // console.log("Selected option:", selectedOption);

      // Canvas vừa được thay (AJAX) trong lúc modal đang mở: không còn khung nào để gắn nhãn
      if (!state.currentBox) return;

      // Lưu thông tin đã chọn vào bounding box đang được vẽ
      state.currentBox.option = selectedOption;

      // Đóng modal
      var modal = document.getElementById("selectOptionModal");
      modal.classList.remove("show");
      modal.style.display = "none";
      modal.setAttribute("aria-modal", "false");
      modal.setAttribute("aria-hidden", "true");

      // Vẽ lựa chọn lên bounding box
      ctx.font = "12px Arial";
      ctx.textBaseline = "top"; // Đặt baseline văn bản

      // Tính toán kích thước văn bản
      var textWidth = ctx.measureText(selectedOption).width;
      var textHeight = 12; // 12px Arial

      // Vẽ nền đỏ cho văn bản
      ctx.fillStyle = "red";
      ctx.fillRect(state.currentBox.startX, state.currentBox.startY - 13, textWidth, textHeight);

      // Vẽ văn bản trắng lên trên
      ctx.fillStyle = "white";
      ctx.fillText(selectedOption, state.currentBox.startX, state.currentBox.startY - 13);

      // Lưu bounding box vào mảng boundingBoxes
      boundingBoxes.push(state.currentBox);

      // Thêm phần tử vào Map
      hashMapData.push(selectedOption);
      hashMapNote.push(noteOption);

      $("#note-id").html('');

      writeDataToFront(hashMapData, hashMapNote);
    });

    bindLatest(document.getElementById("closeModal"), "click", function () {
      // Xóa bounding box tạm thời
      state.currentBox = null;

      // Đóng modal
      var modal = document.getElementById("selectOptionModal");
      modal.classList.remove("show");
      modal.style.display = "none";
      modal.setAttribute("aria-modal", "false");
      modal.setAttribute("aria-hidden", "true");

      // Vẽ lại canvas
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(image, 0, 0); // Vẽ lại hình ảnh
      boundingBoxes.forEach(function (box) {
        ctx.beginPath();
        ctx.rect(
          box.startX,
          box.startY,
          box.endX - box.startX,
          box.endY - box.startY
        );
        ctx.strokeStyle = "red";
        ctx.lineWidth = 2;
        ctx.stroke();

        // Vẽ lựa chọn lên bounding box
        if (box.option) {
          ctx.font = "12px Arial";
          ctx.textBaseline = "top"; // Đặt baseline văn bản

          // Tính toán kích thước văn bản
          var textWidth = ctx.measureText(box.option).width;
          var textHeight = 12; // 12px Arial

          // Vẽ nền đỏ cho văn bản
          ctx.fillStyle = "red";
          ctx.fillRect(box.startX, box.startY - 13, textWidth, textHeight);

          // Vẽ văn bản trắng lên trên
          ctx.fillStyle = "white";
          ctx.fillText(box.option, box.startX, box.startY - 13);
        }
      });
    });


    // Sự kiện khi nhấn nút "Download"
    bindLatest(downloadBtn, "click", async function () {
      var count = 0;
      if (state.isDownloading) {
        // alert("Vui lòng đợi 5 giây rồi thử lại")
        return;
      }
      state.isDownloading = await true;
      // Lấy reference đến canvas và context
      if (boundingBoxes.length != 0 && hashMapData.length != 0) {
        var imageUrl = document.getElementById("img_link_download").src;
        var proxyUrl = "xray/proxy-image?url=" + encodeURIComponent(imageUrl);

        var imageClass = new Image();
        // Đảm bảo sử dụng cross-origin
        // Using like this, system will know that imgs from another place are safety
        imageClass.crossOrigin = "Anonymous";

        imageClass.onload = function () {
          // Vẽ hình ảnh lên canvas
          ctx.drawImage(imageClass, 0, 0);
        };

        imageClass.src = proxyUrl;

        canvas.toBlob(function (blob) {
          if (count == 0) {
            var link = document.createElement("a");
            link.href = URL.createObjectURL(blob);
            link.download = "image_with_bounding_box.jpg";
            link.click();
            count = count + 1;
          }
        }, "image/jpeg");
        isDrawing = false;
        redrawCanvas();
      } else {
        if (count == 0) {
          downloadImage();
          isDrawing = false;
          redrawCanvas();
          count = count + 1;
        }
      }
      redrawCanvas();

      setTimeout(async function () {
        state.isDownloading = await false;
        isDrawing = false;
      }, 15000);
    });
  });
}

function jsAjaxChangRangeInXray() {
  $(document).ready(function () {
    $("#myRange").off("input.xray").on("input.xray", function () {
      var slider = this;
      $("#rangeValue").text(slider.value);   // nhãn luôn theo vị trí thanh trượt
      // Đang chờ request: ghi nhớ là còn thay đổi, request xong sẽ gửi giá trị cuối.
      // Cờ gắn với phần tử nên không bị reset khi hàm này chạy lại sau AJAX.
      if (slider.__rangeBusy) {
        slider.__rangePending = true;
        return;
      }
      sendChangeRange(slider);
    });
  });
}

// Gửi ngưỡng hiện tại của thanh trượt; trong lúc chờ chỉ có 1 request chạy.
function sendChangeRange(slider) {
  slider.__rangeBusy = true;
  slider.__rangePending = false;

  var formData = new FormData();
  formData.append("img_link", $("#img_link_predict").val());
  formData.append("range", slider.value);

  $.ajax({
    url: "/xray/ajax/changeRange",
    type: "POST",
    processData: false,
    contentType: false,
    data: formData,
    complete: function () {
      slider.__rangeBusy = false;
      if (slider.__rangePending) sendChangeRange(slider);
    }
  })
    .done((response) => {
      $("#xray-general__predict").html(response);
    })
    .fail((error) => {
      console.log(error);
    });
}

function jsInXray() {
  //   check
  $(document).ready(function () {
    $("#checking").off("click.xray").on("click.xray", function () {
      $("#form").submit();
    });
  });

  // overlay
  // document.addEventListener("DOMContentLoaded", function () {
  $(document).ready(function () {
    const form = document.getElementById("form");
    const overlay = document.getElementById("overlay");

    form.addEventListener("submit", function (event) {
      event.preventDefault(); // Ngăn chặn form submit mặc định
      //overlay.style.display = 'block'; // Hiển thị overlay
      $("#overlay").removeClass("d-none");

      setTimeout(function () {
        //overlay.style.display = 'none'; // Ẩn overlay
        $("#overlay").addClass("d-none");

        // Xử lý dữ liệu trả về từ form
      }, 100000);
    });
  });
  // })

  // add record
  $(document).ready(function () {
    $("#btn_add-record").off("click.xray").on("click.xray", function () {
      var name = $("#full_name_add").val();
      var PID = $("#number_add").val();
      var age = $("#age_add").val();
      var phone = $("#phone_add").val();
      var gender = $("#gender_add").val();
      var address = $("#address_add").val();
      var dob = $("#date_add").val();
      var email = $("#email_add").val();
      var predict = $("#doctor_predict_add").val();

      $.ajax({
        type: "POST",
        url: "/xray/saveRecord",
        contentType: "application/json",
        data: JSON.stringify({
          name: name,
          PID: PID,
          age: age,
          phone: phone,
          gender: gender,
          address: address,
          dob: dob,
          email: email,
          predict: predict,
        }),
        success: function (response) {
          $("#error_adding_record_outer").removeClass("d-none");
          $("#error_adding_record").text(response);
        },
        error: function (err) {
          console.log(err);
        },
      });
    });
  });

  // open-img
  $(document).ready(function () {
    $("#xray-img__small").off("click.xray").on("click.xray", function () {
      // var imgUrl = $(this).attr('src');
      var imgUrl = document.getElementById("xray-img__small").src;
      $("#xray-img--show").attr("src", imgUrl);
    });
  });
// app

  // open-img-show-body
  // $(document).ready(function () {
  //   $("#pills-body-target-tab").click(function () {
  //     // var imgUrl = $(this).attr('src');
  //     var imgUrl = document.getElementById("xray-img--small-body").src;
  //     // console.log('hi world');
  //     $("#xray-img--show-body").attr("src", imgUrl);
  //   });
  // });

  // check body target
  $(document).ready(function () {
    var selectedOptions = [];
    let isLocked = false;
    $('#btn__body-target--submit').off("click.xray").on("click.xray", function () {
      $('#overlay__show-body').removeClass('d-none');
      if (isLocked) return

      isLocked = true;

      $('input[name="checkbox__body-target"]:checked').each(function () {
        selectedOptions.push($(this).val());
      });
      console.log(selectedOptions);
      var img = document.getElementById("upload-body");

      var formData = new FormData();
      console.log(img.files[0]);
      formData.append("file", img.files[0]);
      formData.append('checkbox', selectedOptions);
      selectedOptions.splice(0, selectedOptions.length);
      
      $.ajax({
        type: 'POST',
        url: '/xray/show_body_target',
        contentType: false,
        processData: false,
        data: formData,
        success: function (response) {
          $('#body-target--showed').html(response);
        },
        fail: function (error) {
          console.log(error);
        },
        complete: function () {
          $('#overlay__show-body').addClass('d-none');
          isLocked = false;
        }
      })
    })
  })

  // upload ratio
  $(document).ready(function () {
    let isLocked = false;
    $('#btn__upload-ratio').off("click.xray").on("click.xray", function () {
      // console.log('hi world');
      $('#overlay__show-body').removeClass('d-none');
      if (isLocked) return

      isLocked = true;

      // input riêng của modal (tab "Tỉ lệ tim – lồng ngực"); #upload-ratio là của tab Phân vùng cơ quan
      var img = document.getElementById("upload-ratio-modal");
      if (!img.files[0]) {
        $('#overlay__show-body').addClass('d-none');
        isLocked = false;
        alert("Hãy bấm \"Tải ảnh lên\" trong hộp thoại này để chọn ảnh X-quang trước.");
        return;
      }

      var formData = new FormData();
      // console.log(img.files[0]);
      formData.append("file", img.files[0]);
      // formData.append('checkbox', selectedOptions);
      // selectedOptions.splice(0, selectedOptions.length);
      
      $.ajax({
        type: 'POST',
        url: '/xray/upload_ratio',
        contentType: false,
        processData: false,
        data: formData,
        success: function (response) {
          // console.log(response);

          $('#xray-img-ratio').attr('src', response.processed_image_url+"?random_code="+generateCode(8));
        },
        fail: function (error) {
          console.log(error);
        },
        complete: function () {
          $('#overlay__show-body').addClass('d-none');
          isLocked = false;
        }
      })
    })
  })

  $(document).ready(function (){
    $('#btn__upload-angle').click(function (){

    })
  })

//   upload contours
  $(document).ready(function () {
      let isLocked = false;
      $('#btn__upload-contours').off("click.xray").on("click.xray", function (){
          $('#overlay__show-body').removeClass('d-none');

          var formData = new FormData();
          var img = document.getElementById("upload-contours");
          formData.append("file", img.files[0]);
          if (isLocked) return

          isLocked = true;

          $.ajax({
            type: 'POST',
            url: '/xray/upload_contours',
            contentType: false,
            processData: false,
            data: formData,
            success: function (response){
                document.getElementById('xray-img-contours').style = 'margin-right: 500px !important;';

                $('#xray-img-contours').attr('src', response.processed_image_url+"?random_code="+generateCode(8));
            },
            error: function (error){
                console.log(error);
            },
            complete: function (xhr, status){
                console.log(status);
                $('#overlay__show-body').addClass('d-none');
                isLocked = false;
            }
          })
      })

  })


  $(document).ready(function (){
    $('#btn-submit__body-target').off("click.xray").on("click.xray", function (){
      let selectedBodyOptions = [];
      let selectedFunctionOptions = [];
      let img_url = document.getElementById('body-target__img').src;
      const fileInput = document.getElementById('upload-ratio');
      const file = fileInput.files[0];

      $('input[name="checkbox__body-target"]:checked').each(function () {
        selectedBodyOptions.push($(this).val());
      });

      $('input[name="checkbox__body-target--function"]:checked').each(function () {
        selectedFunctionOptions.push($(this).val());
      });

      // console.log(selectedBodyOptions);
      // console.log(selectedFunctionOptions);
      // console.log(img_url);
      var formData = new FormData();
      formData.append('body-options', JSON.stringify(selectedBodyOptions));
      formData.append('function-options', JSON.stringify(selectedFunctionOptions));
      formData.append('file', file);

      $('#overlay__show-body').removeClass('d-none');
      fetch('/xray/combine_body_target', {
        method: 'POST',
        body: formData
      })
          .then(response => response.json())
          .then(data => {
            if (data['error']) {
              // Lỗi xử lý: báo cho người dùng, không gán ảnh rỗng/hỏng
              console.error(data['error']);
              alert(data['error']);
              return;
            }
            img_url = data['img_url']
            console.log(data)
            if (data['isAngle'] === true){
              document.getElementById('body-target__img').style = 'margin-right: 450px; width: 100%; height: 100%';
            } else{
              document.getElementById('body-target__img').style = 'margin-right: 0';
            }
            document.getElementById('body-target__img').src = img_url;
          })
          .catch(error => {
            console.log(error)
          })
          .finally(() => {
            $('#overlay__show-body').addClass('d-none');
          })
    })

  })

}

function handleUploadImg() {
  const fileInput = document.getElementById("upload");
  const img = document.getElementById("xray-img--output");
  const editImg = document.getElementById("img_link_download");
  const canvas = document.getElementById("canvas");
  img.style.display = "block";
  editImg.style.display = "none";
  canvas.style.display = "none";

  const file = fileInput.files[0];

  if (file) {
    const reader = new FileReader();

    reader.onload = function (e) {
      const imgDataUrl = e.target.result;

      // Tạo một hình ảnh mới
      const image = new Image();

      // Khi hình ảnh đã được tải lên
      image.onload = function () {
        const canvas = document.createElement("canvas");
        const ctx = canvas.getContext("2d");

        // Thiết lập kích thước mới cho canvas
        const maxWidth = 330; // Đặt kích thước tối đa cho chiều rộng
        const maxHeight = 330; // Đặt kích thước tối đa cho chiều cao

        let newWidth = image.width;
        let newHeight = image.height;

        // Kiểm tra xem có cần thay đổi kích thước không
        if (image.width > maxWidth || image.height > maxHeight) {
          const aspectRatio = image.width / image.height;
          if (aspectRatio > 1) {
            newWidth = maxWidth;
            newHeight = maxWidth / aspectRatio;
          } else {
            newHeight = maxHeight;
            newWidth = maxHeight * aspectRatio;
          }
        }

        // Thiết lập kích thước mới cho canvas
        canvas.width = newWidth;
        canvas.height = newHeight;

        // Vẽ hình ảnh mới với kích thước mới lên canvas
        ctx.drawImage(image, 0, 0, newWidth, newHeight);

        // Lấy dữ liệu của hình ảnh từ canvas dưới dạng URL
        const resizedImgDataUrl = canvas.toDataURL("image/jpeg");

        // Hiển thị hình ảnh đã thay đổi kích thước
        img.src = resizedImgDataUrl;
      };

      // Đặt nguồn hình ảnh cho hình ảnh mới
      image.src = imgDataUrl;
    };

    reader.readAsDataURL(file);
  }
}

function handleUploadImgInAjaxBody() {
  // console.log('hi world');
  const fileInput = document.getElementById("upload-body");
  const img = document.getElementById("xray-img--show-body");

  // console.log(fileInput);
  // console.log(img)
  const file = fileInput.files[0];

  if (file) {
    const reader = new FileReader();

    reader.onload = function (e) {
      img.src = e.target.result;
    };

    reader.readAsDataURL(file);
  }
}

function handleUploadImgRatio(fileInputId, imgId){
  const fileInput = document.getElementById(fileInputId);
  const img = document.getElementById(imgId);

  const file = fileInput.files[0];

  if (file) {
    const reader = new FileReader();

    reader.onload = function (e) {
      img.src = e.target.result;
    };

    reader.readAsDataURL(file);
    if(fileInputId === 'upload-contours'){
        document.getElementById('xray-img-contours').style = 'margin-right: 0 !important;';
    }

  }
}
