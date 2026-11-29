// Trang Tin nhắn (templates/chat/chat.html): danh sách cuộc trò chuyện và chat thời gian thực qua Socket.IO.
// Chuyển từ <script> inline trong template. setLatestChatTime được template gọi cho từng bệnh nhân.

let intervalIds = {};

function setLatestChatTime(patient_id, latest_chat, options=1) {
    // Nếu có interval cũ, dừng nó
    console.log(latest_chat)
    if (intervalIds[patient_id]) {
        clearInterval(intervalIds[patient_id]);
    }

    // Tạo một setInterval mới cho bệnh nhân này
    intervalIds[patient_id] = setInterval(() => {
        const now = Date.now();
        const targetDate = new Date(`${latest_chat}`).getTime();
        const vietnamOffset = 7 * 60 * 60 * 1000;
        let targetDateVietnam = new Date(now + vietnamOffset);
        if(options !== 1){
            targetDateVietnam = now
        }

        const difference = targetDateVietnam - targetDate;
        let timeDifference;
        if (difference < 0) {
            timeDifference = "--:--";
        } else if (difference < 60000) {
            //${Math.floor(difference / 1000)}
            timeDifference = `vài giây`;
        } else if (difference < 3600000) {
            timeDifference = `${Math.floor(difference / 60000)} phút`;
        } else if (difference < 86400000) {
            timeDifference = `${Math.floor(difference / 3600000)} giờ`;
        } else {
            timeDifference = `${Math.floor(difference / 86400000)} ngày`;
        }
        $(`.${CSS.escape(patient_id)}`).text(timeDifference);
    }, 1000);
}

function convertCreatedAt (created_at, opt=1) {
    let dateObj = new Date()
    if(opt === 1){
        const inputDate = created_at+"";
        dateObj = new Date(inputDate);
    }

    const options = {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: false
    };

    const formattedDate = dateObj.toLocaleString('en-GB', {
        ...options,
        timeZone: 'Asia/Ho_Chi_Minh'
    }).replace(',', '');
    return formattedDate
}

// Kết nối socket của nhân viên, gửi/nhận tin, đổi bệnh nhân đang chat. Gọi một lần sau khi trang chat render.
function jsInChat() {
    // bệnh nhân đang mở: server render sẵn vào ô ẩn #patient-content__id
    let patientID = document.getElementById("patient-content__id").value
    let currentChatRequestId = '-1'
    const adminSocket = io({ query: { user_type: 'admin' } });

    window.onload = () => {

        adminSocket.on('connect', () => {
            let chatContainer = document.getElementById('chat-content__msg');
            chatContainer.scrollTop = chatContainer.scrollHeight;
            console.log('Server connected !');
        })

        adminSocket.on('disconnect', () => {
            console.log('Server disconnected !');
        })

        adminSocket.on('private message from client', privateMessageFromClient);

        adminSocket.on('load patient chat', loadPatientData);

        adminSocket.on('load current admin chat', loadCurrentAdminChat)

        // Server từ chối (phiên đăng nhập hết hạn) hoặc báo lỗi (bệnh nhân không tồn tại): báo cho nhân viên
        const showChatError = (message) => {
            if (window.toastr) toastr.error(message);
            else console.log(message);
        };
        adminSocket.on('error', (data) => showChatError((data && data.message) || 'Không gửi được tin nhắn'));
        adminSocket.on('connect_error', () => showChatError('Không kết nối được chat. Hãy đăng nhập lại.'));

        // Enter trong ô nhập hoặc bấm nút gửi đều gửi tin. Gắn mỗi handler đúng một lần
        // (trước đây nút gửi được gắn thêm ở mỗi lần gõ phím nên một lần bấm gửi đi nhiều tin).
        $('#chat-text__inp').keydown(event => {
            if (event.key === 'Enter'){
                event.preventDefault();
                enterMessage()
            }
        })
        $('#chat-text__icon-send').off('click.chat').on('click.chat', enterMessage)

        $('#chat-contact__list').on('click', '.chat-contact__item', clickPatientContact)

    }

    const privateMessageFromClient = data => {
        for (const patient of data.data) {
            if (intervalIds[patient.patient_id]) {
                clearInterval(intervalIds[patient.patient_id]);
            }
        }

        const patient_data = data.data;

        $('#chat-contact__list').html('');
        let count = 0
        for (const patient of patient_data) {
            $('#chat-contact__list').append(`
                <li class="chat-contact__item"
                    data-patient_id="${escapeHtml(patient.patient_id)}"
                    data-patient_request_id="${escapeHtml(count === 0 ? data.from : '-1')}"
                    >
                    <div class="chat-contact__item-img">
                        <img src="${escapeHtml(patient.img)}" alt="">
                    </div>
                    <div class="ml-2">
                        <h6>${escapeHtml(patient.name)}</h6>
                        <div class="d-flex align-items-center">
                            <p id="${escapeHtml(patient.patient_id)}-chat-content" class="mb-0 chat-contact__content">${escapeHtml(patient.chat_content)}</p>
                            <i style="font-size: 2px" class="fa-solid fa-circle mr-1 ml-1 mb-0"></i>
                            <p id="${escapeHtml(patient.patient_id)}-chat-time" class="mb-0 ${escapeHtml(patient.patient_id)}">--:--</p>
                        </div>
                    </div>
                </li>
            `);
            // Gọi lại hàm setLatestChatTime cho mỗi bệnh nhân
            console.log(patient.latest_chat)
            setLatestChatTime(patient.patient_id, patient.latest_chat);
            count++
        }

        if (patient_data[0].patient_id === patientID){
            console.log(patient_data[0])
            const created_at = convertCreatedAt('', 2)
             $('#chat-content__text').append(`
                <li class="chat-content__item" title="${escapeHtml(created_at)}">
                    ${escapeHtml(patient_data[0]['chat_content'])}
                </li>
            `)
            $('#patient-content__request-id').val(data.from+"")
        }

        let chatContainer = document.getElementById('chat-content__msg');
        chatContainer.scrollTop = chatContainer.scrollHeight;
        //console.log(`Message from ${data.from}: ${data.message}`)
    }

    const loadPatientData = data => {
        const patient_chats = data.patient_chats
        const patient_request_id = data.patient_request_id
        $('#chat-content__text').html('')
        $('#chat-content__item-img').html(`
            <img src="${escapeHtml(patient_chats[0]?.patient_id?.img)}" alt="">
            <h6 class="mb-0 d-flex align-items-center">${escapeHtml(patient_chats[0]?.patient_id?.name)}</h6>
        `)
        for (const chat of patient_chats) {
            const created_at = convertCreatedAt(chat['created_at'])
            $('#chat-content__text').append(`
                <li class="chat-content__item" title="${escapeHtml(created_at)}"
                ${chat['user_id'] !== '' ? 'style="float:right; clear: right"': ''}
                >
                    ${escapeHtml(chat['content'])}
                </li>
            `)
        }
        $('#patient-content__id').val(patient_chats[0]?.patient_id?.patient_id)
        $('#patient-content__request-id').val(patient_request_id)
    }

    const enterMessage = () => {
        const patient_id = $('#patient-content__id').val()
        const patient_request_id = $('#patient-content__request-id').val()
        const chat_content = $('#chat-text__inp').val()
        const user_info = JSON.parse(localStorage.getItem('user_info'))
        const user_id = user_info.user_id
        if(chat_content === '') return

        let chatContainer = document.getElementById('chat-content__msg');
        chatContainer.scrollTop = chatContainer.scrollHeight;

        adminSocket.emit('message to client', {
            patient_id,
            user_id,
            patient_request_id,
            chat_content
        })

        $('#chat-text__inp').val('')
    }

    const clickPatientContact = function () {
        const patient_id = $(this).data('patient_id')
        const patient_request_id = $(this).data('patient_request_id')
        console.log({
        patient_id, patient_request_id
        })
        currentChatRequestId = patient_request_id
        patientID = patient_id
        localStorage.setItem('currentChatPatient', patient_request_id)
        adminSocket.emit('click patient chat', {
            patient_id,
            patient_request_id
        })
    }

    const loadCurrentAdminChat = data => {
        const newestChatByAdmin = data.data
        const raw_data = data.raw_data
        const created_at = convertCreatedAt('', 2)
        $('#chat-content__text').append(`
            <li class="chat-content__item" title="${escapeHtml(created_at)}" style="float:right; clear: right">
                ${escapeHtml(newestChatByAdmin['content'])}
            </li>
        `)

        $(document.getElementById(raw_data.patient_id + '-chat-content')).text(raw_data.chat_content)
        setLatestChatTime(raw_data.patient_id, newestChatByAdmin.created_at, 2)
    }
}
