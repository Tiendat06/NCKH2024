# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Read the knowledge base first — mandatory

Before starting ANY task in this repo (feature, bug fix, refactor, review, or answering a question about the code), read the knowledge base in `../swt-xray-knowledge-base/` before reading or editing application code. Do this at the start of every task, not once per session.

The KB routing engine below is imported into every session. Follow its steps to decide which KB files the task needs:

1. STEP 0 — load the relevant slice of `../swt-xray-knowledge-base/_meta/manifest.yml` (line numbers come from `_meta/anchors.md`).
2. STEP 1 — read the entrypoint files in order (`03-conventions.md`, `services/xray-webapp.md`, ...).
3. STEP 2 — load the files the task-routing table lists for this kind of task, including the matching playbook in `playbooks/`.

Paths inside the routing engine are relative to `../swt-xray-knowledge-base/`. Say in one line which KB files you read before starting the work. If the KB and the code disagree, the code wins — fix the KB as part of the task.

@../swt-xray-knowledge-base/CLAUDE.local.md

## What this is

A Flask monolith for chest X-ray abnormality detection: an EfficientNet-B2 screener (Finding / No finding) followed by a YOLO26-S detector (14 VinBigData classes; the original YOLOv6-S checkpoint is kept as a fallback) plus torchxrayvision segmentation (cardio-thoracic ratio, organ contours), wrapped in a clinic workflow — staff accounts, patients, medical records, and real-time doctor↔patient chat. UI strings and many code comments are Vietnamese.

The repo is a fork of the upstream YOLOv6 project with the web app layered on top. `yolov6/`, `configs/`, `hubconf.py`, `utils/deploy/`, `utils/tools/`, `utils/docs/` and the notebooks are vendored upstream code — leave them alone unless the task is about the model itself. The web app is everything else.

## Commands

```bash
# Backing services (only MongoDB and Redis are containerised)
docker-compose up -d mongodb redis

# Dependencies (Python 3.8 virtualenv; the existing .venv was created with uv)
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt        # everything the app imports, pinned
.venv/Scripts/pip install -r requirements-dev.txt    # optional: YOLOv6 train/eval/export tools
# Reproducible install (all transitive versions pinned): uv pip sync requirements-lock-windows.txt
# (Docker/Linux: requirements-lock-linux.txt; regenerate both with uv pip compile when requirements.txt changes)
# Linux, CPU only (the Linux lock pins the CUDA build of torch, ~2.5 GB of unused nvidia wheels):
#   uv venv --python 3.8 .venv
#   uv pip install --python .venv/bin/python "torch==2.4.1+cpu" "torchvision==0.19.1+cpu" --index-url https://download.pytorch.org/whl/cpu
#   uv pip install --python .venv/bin/python -r requirements.txt
# Do not also install the standalone `thop` package: ultralytics-thop provides the same `thop` module.

# Run (Flask + SocketIO on http://127.0.0.1:5000)
python __init__.py
```

- Run from the repo root: imports (`routes`, `events`, `app.*`, `database`, `my_yolov6`, `my_yolo26`, `my_screener`) and the `static/img/...` output paths are all relative to it.
- The entry point is the root `__init__.py`, not `flask run` — it must go through `socketio.run(app, debug=True)` for chat to work.
- `requirements.txt` targets Python 3.8 and pins every runtime import (Flask 2.2.2, torch 2.4.1, torchxrayvision 1.5.5, ultralytics 8.4.216, ...); keep it in sync with `.venv` when adding a package.
- The `Dockerfile` and the `app` service in `docker-compose.yml` are fully commented out; the app runs on the host.
- There is no test suite, linter config, or CI (ad-hoc checks for the X-ray cascade live in the gitignored `tests_local/`). `.pre-commit-config.yaml` only runs whitespace/EOF/YAML/large-file hooks.

### Required local setup

- `.env` (gitignored; an older `app/.env` is still in pushed git history — TD-003): `MONGO_URI`, `DATABASE_NAME`, `SECRET_KEY`, `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USERNAME`, `MAIL_PASSWORD`, `MAIL_TLS` (`MAIL_SSL` may be present but no code reads it).
- `routes/apis/client_secret.json` (gitignored) — Google OAuth client secrets, loaded by `routes/log.py`. The redirect URI is hardcoded to `http://127.0.0.1:5000/callback`.
- Redis host is hardcoded to `host.docker.internal:6379` in `events/chat.py`.
- MongoDB and Redis must be up before the app starts; there is no retry logic.
- `database/data/test.*.json` are exports of the `account`, `body_target`, `disease`, `medical_record`, `patient`, `role`, `user` collections for seeding a fresh database (`mongoimport --jsonArray --drop`). `body_target_id` values are the PSPNet target indices `"0"`–`"13"`: the UI posts them back and the controller uses them as mask indices.
- Model weights live in `app/controllers/weights/`: `efficientnet_b2.pt` (screener), `yolo26s_best.pt` (default detector), `best_ckpt.pt` (YOLOv6 fallback); class names in `app/controllers/data/vinbigdata.yaml`. Inference runs on CPU.
- Uploads are capped at 16 MB (`MAX_CONTENT_LENGTH` in `__init__.py`).
- Optional `.env` keys for the X-ray cascade (defaults in `xray_config()`, `app/services/XrayService.py`): `XRAY_DETECTOR=yolo26|yolov6`, `XRAY_SCREENER=on|off`, `XRAY_SCREEN_THRESHOLD=0.5`, `XRAY_CONF=0.3`.

## Architecture

### Request path

```
routes/<domain>.py  (Blueprint, URL only)
  → app/middlewares/<Domain>MiddleWare.py     one per domain; plain pass-through, no auth logic
  → app/controllers/<Domain>Controller.py     HTTP only: request, session, render_template / jsonify / redirect
  → app/services/<Domain>Service.py           business logic; plain args in, values/dicts out, no flask request/session
  → app/models/<Entity>.py                    raw pymongo queries
  → database/__init__.py  DataBaseUtils       MongoClient wrapper, .get_collection(name)
```

Blueprints are registered in `routes/__init__.py`. A new endpoint needs a route function there that instantiates the middleware per request (`return XMiddleWare().method()`), plus a forwarding method on the middleware, the HTTP handling on the controller and the logic on the service. Domains: Xray, Log, User, Account, Site, Patient, Chat (`ChatMiddleware`); `ErrorController` is called directly. `XrayService()` is created per request, but the models are process-wide singletons: `get_detector()` / `get_screener()` (`app/services/XrayService.py`) and `get_pspnet()` (BodyTarget.py) load the detector, the B2 screener and one PSPNet on first use and reuse them afterwards.

`routes/error.py` registers a catch-all `app_errorhandler(Exception)`, so any unhandled exception renders `templates/error/error.html` instead of a traceback — check the console output when debugging.

### Models

Each `app/models/<Entity>.py` holds two classes: a plain entity (`Account`, with name-mangled fields exposed through `_field` properties, e.g. `user._name`, `account._role_id`) and an `<Entity>Model(DataBaseUtils)` holding the queries via `self.__conn.get_collection(...)`. There is no ORM. `Patient` is constructed through `app/models/builder/BuilderPatient.py`.

Business IDs are generated by `AUTO_<X>_ID()` methods: find the max existing ID, increment, and format as a 3-letter prefix + 7 zero-padded digits (`ACC0000001`, `ROL0000003`). Entities reference each other by these IDs, not by Mongo `_id`.

Collections: `account`, `role`, `user`, `patient`, `disease`, `medical_record`, `body_target`, `chat`.

### Templates

Nearly every page renders `templates/index.html`, which switches on two variables: `content` (`'home'` for the public landing page, `'index'` for the staff dashboard shell) and `page` (`'index'`, `'xray'`, `'account'`, `'user'`, `'user_profile'`, `'patient'`, `'chat'`) to pick the partial to include. Adding a dashboard page means adding a `page` branch there and passing `content='index', page='<name>'` from the controller. AJAX endpoints either return `jsonify(...)` (shape varies per endpoint) or render an HTML fragment (e.g. `xray/change_range.html`, `home/home_patient_record.html`) that the page's JS module injects into the page.

Frontend assets (since 2026-11-29), all loaded from `templates/include/header.html`:
- **Libraries (CDN):** Bootstrap 4.6.2 + one jQuery 3.7.1 (full) loaded before the Bootstrap bundle, Font Awesome 6.5.1, toastr 2.1.4, Socket.IO client 4.8.1. Public pages (`content != 'index'`: home, login, error) also load the third-party `eduport` theme CSS; the staff dashboard does not.
- **JS:** `static/js/shared/utils.js` on every page; `static/js/layout.js` (sidebar, fullscreen, navbar user info) on the dashboard; one module per page under `static/js/pages/` (`xray`, `user`, `patient`, `profile`, `chat`, and `home` for the public page), chosen by the `page_js` map in `header.html`. Functions are globals because templates call them inline (`jsInXray()`, `jsInChat()`, ...). There is no `main.js` any more.
- **CSS:** `static/css/{main,base,responsive}.css` are the legacy styles shared with the public pages. The dashboard adds `static/css/dashboard/` (`tokens.css` — the "navy" design tokens, the only place colours live; `layout.css` — navbar/sidebar shell; `components.css`; `compat.css` — styles for eduport-only classes the templates still use) plus one file per page under `pages/` (`page_css` map), all scoped under `body.ui-dashboard`.
- **Page titles** come from `templates/include/page_meta.html` (used by `<title>`, the navbar and the active sidebar item). UI labels on the dashboard are Vietnamese.
- Local checks for UI changes: `tests_local/check_selectors.py` (ids/classes the JS needs are still rendered) and `tests_local/shots.py before|after` (logged-in screenshots via headless Firefox).

### Auth and roles

Session-cookie auth (Flask's default signed client-side cookie — `SESSION_TYPE='filesystem'` is set but `Session(app)` is never called, so Flask-Session is inert), two login paths that set the same session keys (`account`, `google_id`, `user_name`, `user_img`, `user_id`, `acc_id`): Google OAuth (`/log/login_gmail` → `/callback`) and email/password (`POST /log/login`). The only route-level guard is `login_is_required` on `/`, keyed on `session['google_id']` (the password login sets it to a dummy value); controllers otherwise check `'account' in session` themselves. Patients are not accounts — they identify with just their `PID` on the public home page.

Known quirks to be aware of rather than copy:
- Passwords are stored and compared in plaintext; "reset password" sets it to the account's email.
- `ROL0000003` is both the default role at registration (pending email confirmation → `ROL0000002`) and the "banned" role rejected at login.
- `PatientModel.delete_patient` is a stub although `/patient/delete` is routed.
- Cloudinary credentials are hardcoded in `__init__.py`.

### X-ray pipeline

`my_screener.py` (EfficientNet-B2) returns P(Finding); `my_yolo26.py` (YOLO26 via `ultralytics`, no NMS) and `my_yolov6.py` (vendored `yolov6/`, fallback) share one `infer()` contract returning the annotated frame plus detection count, labels, confidences, Vietnamese/English disease names and colors. `XrayController.load_data` (`/xray`, HTTP + session) calls `XrayService.analyze_upload`, which saves the upload under `static/img/`, screens it (P(Finding) ≤ 0.5 → `result_status='screened_normal'`, no detection), otherwise runs the detector at `XRAY_CONF` (0.3) → `detected` or `flagged_no_box`, writes a resized copy to `static/img/data/`, uploads the annotated image to Cloudinary, and reports the session values back through a `progress` dict that the controller copies into the session (also when a later step fails). `/xray/ajax/changeRange` re-runs only the detector on the session's saved file with a new confidence threshold, reusing the session's screening decision (`screen_prob`, `screen_pass`) — it depends on that session state. Local verification scripts live in `tests_local/` (gitignored); `tests_local/golden_routes.py` + `golden_diff.py` snapshot every route (status, body, session, DB) to diff before/after a refactor. The body-target, ratio and contour endpoints use torchxrayvision's PSPNet and write to `static/img/{body_target,new_body_target,ratio,upload_ratio,contours,upload_contours}/`; those folders and `static/img/data/` are gitignored (kept with `.gitkeep`; the 4 images referenced by `database/data/test.medical_record.json` stay tracked). The raw upload that `/xray` saves to `static/img/<filename>` is not ignored and shows up as untracked.

### Chat

`events/chat.py` registers the SocketIO handlers. Staff connect with `?user_type=admin` and join `admin_room` — only with a logged-in session (`is_staff()`; the connection is refused otherwise, and staff events emit `error`; the sender `user_id` comes from the session); patients emit `user_login` with their `PID`, and Redis stores `PID → socket sid` so staff replies can be routed to the right socket (Redis is used for nothing else). Messages persist to the `chat` collection through `ChatMiddleware → ChatController → ChatService → ChatModel`. Payloads sent to patients go through `ChatService.patient_view()` (content, created_at, user_id only). `SocketIO(app, json=flask.json)` so datetime fields serialize. Verified by `tests_local/test_chat_socket.py`. Client sides are `templates/chat/chat.html` + `static/js/pages/chat.js` (staff) and `templates/home/home.html` (patient, inline script).

## Knowledge base

`../swt-xray-knowledge-base/` (a sibling directory of this repo, not inside it) is a separate documentation set about this app with its own `CLAUDE.md` and maintenance scripts. It has the full route table (`01-architecture.md`), per-route detail (`services/xray-webapp.md`), the tech-debt list (`_meta/manifest.yml`) and step-by-step playbooks (`playbooks/`). Its rule: code is the source of truth — when they disagree, fix the KB, and follow that directory's `CLAUDE.md` when editing it.
