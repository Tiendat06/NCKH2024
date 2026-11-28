import json
import traceback
from io import BytesIO
from random import random

from flask import render_template, session, request, url_for, send_file, send_from_directory, jsonify, current_app

from app.services.XrayService import XrayService


class XrayController:
    """Lớp HTTP của /xray: đọc request và session, gọi XrayService, ghi session, render template / trả JSON."""

    def __init__(self):
        self.service = XrayService()

    # [GET, POST] /xray
    def load_data(self, app):
        ndet = 0
        body_list = self.service.body_targets()
        if request.method != "POST":
            # Nếu là GET thì hiển thị giao diện upload
            return render_template('index.html', body_list=body_list, content='index', page='xray')
        try:
            image = request.files['file']
            if not image:
                return render_template('index.html', body_list=body_list, msg='Hãy chọn file để tải lên', ndet=ndet,
                                       content='index', page='xray', result_status='empty')

            paths = self.service.upload_paths(app.root_path, image.filename)
            filename = paths['filename']
            session['relative_path_to_save_local'] = paths['path_to_save_local']
            session['image_name'] = filename
            session['relative_path_to_save'] = '/static/img/' + filename
            session['path_to_save'] = paths['path_to_save']
            # Xoá mọi kết quả của ảnh trước ngay khi nhận ảnh mới: kết luận B2 (ảnh mới lỗi thì thanh trượt
            # không được dùng lại kết luận cũ) và ảnh kết quả (saveRecord không được ghép ảnh cũ với ảnh mới).
            for key in ('img_local', 'screen_prob', 'screen_pass', 'path_to_save_local', 'path_predict'):
                session.pop(key, None)

            progress = {}
            try:
                result = self.service.analyze_upload(image, paths, progress)
            finally:
                session.update(progress)

            common = dict(body_list=body_list, origin_img=session.get('relative_path_to_save'), conf_thres=result['conf'],
                          rand=str(random()), ndet=result['ndet'], content='index', page='xray',
                          result_status=result['status'], screen_prob=result['screen_prob'],
                          screen_threshold=result['screen_threshold'])
            if result['status'] == 'detected':
                return render_template("index.html", user_image=result['user_image'],
                                       user_image_local=result['img_local'], disease_list=result['disease_list'],
                                       percentage=result['percentage'], sick_name=result['sick_name'],
                                       real_percentage=result['real_percentage'], zip_data=result['zip_data'],
                                       doctor_zip_data=result['zip_data'], msg="Tải file lên thành công",
                                       label=result['label'], **common)
            return render_template('index.html', user_image='/static/img/' + filename, msg='Không phát hiện bất thường',
                                   **common)

        except Exception as ex:
            # Lỗi xử lý (đọc ảnh, suy luận, Cloudinary...) phải báo là lỗi, không được hiển thị như "không bệnh"
            print("Error:", ex)
            return render_template('index.html', body_list=body_list, msg='Không xử lý được ảnh', content='index',
                                   page='xray', ndet=ndet, result_status='error')

    # [POST, AJAX] /xray/ajax/changeRange
    def load_data_ajax(self, app):
        ndet = 0
        if request.method != "POST":
            return None
        try:
            data = request.form
            if not data:
                return render_template('/xray/change_range.html', msg='Hãy chọn file để tải lên', ndet=ndet,
                                       content='index', page='xray', result_status='empty')

            conf = self.service.parse_conf(data.get('range'))
            upload = {key: session.get(key) for key in ('path_to_save', 'relative_path_to_save_local', 'image_name',
                                                        'screen_prob', 'screen_pass')}
            result = self.service.rerun_detection(conf, upload)
            origin_img = session.get('relative_path_to_save')
            common = dict(origin_img=origin_img, conf_thres=conf, rand=str(random()), ndet=result['ndet'],
                          content='index', page='xray', result_status=result['status'],
                          screen_prob=result['screen_prob'], screen_threshold=result['screen_threshold'])

            if result['status'] == 'screened_normal':
                return render_template('/xray/change_range.html', user_image=origin_img, user_image_local=origin_img,
                                       msg='Không phát hiện bất thường', **common)

            session['img_local'] = result['img_local']
            if result['status'] == 'detected':
                return render_template("/xray/change_range.html", user_image=result['img_local'],
                                       user_image_local=result['img_local'], percentage=result['percentage'],
                                       sick_name=result['sick_name'], real_percentage=result['real_percentage'],
                                       zip_data=result['zip_data'], doctor_zip_data=result['zip_data'],
                                       msg="Tải file lên thành công", label=result['label'], **common)
            return render_template('/xray/change_range.html', user_image=result['img_local'],
                                   user_image_local=result['img_local'], msg='Không phát hiện bất thường', **common)

        except Exception as ex:
            # Lỗi xử lý phải báo là lỗi, không được hiển thị như "không bệnh"
            print("Error:", ex)
            return render_template('/xray/change_range.html', msg='Không xử lý được ảnh', content='index', page='xray',
                                   ndet=ndet, result_status='error')

    # [GET] /xray/proxy-image
    def sendImg(self):
        """Trả ảnh cho nút Download. Chỉ phục vụ ảnh tĩnh của chính server hoặc ảnh trên Cloudinary (chống SSRF)."""
        kind, *rest = self.service.resolve_proxy_image(request.args.get('url', ''), request.host)
        if kind == 'static':
            return send_from_directory(current_app.static_folder, rest[0])
        if kind == 'remote':
            content, mimetype = rest
            return send_file(BytesIO(content), mimetype=mimetype)
        message, status = rest
        return jsonify({'error': message}), status

    # [POST, AJAX] /xray/saveRecord
    def saveRecord(self):
        return jsonify(self.service.save_record(request.get_json(), session.get("user_id"),
                                                session.get('relative_path_to_save'), session.get('path_to_save_local')))

    # [POST, AJAX] /xray/show_body_target
    def show_body_target(self):
        try:
            filename = self.service.show_body_target(request.files['file'], request.form.getlist('checkbox'))
            # Trả về URL của hình ảnh đã lưu
            return render_template('xray/body_target.html',
                                   img_after=url_for('static', filename=f'img/body_target/{filename}', _external=True))
        except Exception as e:
            traceback.print_exc()
            return str(e), 500

    # [POST, AJAX] /xray/upload_ratio
    def uploadRatio(self):
        if 'file' not in request.files:
            return jsonify({"error": "No file part"}), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No selected file"}), 400
        if file:
            return jsonify({"processed_image_url": self.service.upload_ratio(file)})

    # [POST, AJAX] /xray/upload_contours
    def uploadContours(self):
        if 'file' not in request.files:
            return 'No file part'
        file = request.files['file']
        if file.filename == '':
            return 'No selected file'
        if file:
            return jsonify({"processed_image_url": self.service.upload_contours(file)})

    # [POST, FETCH] /xray/combine_body_target
    def combine_body_target(self):
        checkboxBodyOptions = request.form.get('body-options')
        try:
            body_options = json.loads(checkboxBodyOptions)
        except (TypeError, ValueError):
            return jsonify({'error': 'body-options phải là một mảng JSON.'}), 400
        checkboxFunctionOptions = request.form['function-options']
        if 'file' not in request.files:
            return jsonify({'error': 'Không có tệp nào được gửi.'}), 400
        file = request.files['file']
        self.service.save_combine_upload(file)

        try:
            img_link_final = self.service.combine_body_target(file, checkboxBodyOptions, body_options,
                                                              checkboxFunctionOptions)
        except Exception as e:
            traceback.print_exc()
            return jsonify({'status': 'error', 'error': f'Không xử lý được ảnh: {e}'}), 500

        return jsonify({
            'status': 'success',
            'isAngle': False,
            'bodyOptions': checkboxBodyOptions,
            'functionOptions': checkboxFunctionOptions,
            'img_url': img_link_final
        })
