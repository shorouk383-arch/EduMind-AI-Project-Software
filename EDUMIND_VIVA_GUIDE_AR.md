# EduMind AI — دليل الـ Viva والمراجعة الفنية

> **نطاق المراجعة:** هذا المستند مبني على قراءة السورس الموجود في المشروع يوم 17 ديسمبر 2026، وليس على README أو تقرير قديم. لم يتم تشغيل الاختبارات أو تعديل كود أو Database أو packages أثناء المراجعة. أرقام السطور أدناه من الملفات الحالية. لا توجد أسرار أو بيانات مستخدمين معروضة هنا.

## جدول العودة السريع: أهم 20 Function

|#|Function|المسار والسطر|دورها المختصر|
|---:|---|---|---|
|1|`register`|`backend/app/routes/auth_routes.py:25–46`|إنشاء Student/Teacher وحفظ password hash|
|2|`login`|`backend/app/routes/auth_routes.py:50–62`|التحقق من الحساب وإصدار JWT|
|3|`roles_required`|`backend/app/auth.py:19–37`|Decorator للتحقق من JWT والـrole من DB|
|4|`document_from_request`|`backend/app/routes/api.py:98–110`|تحويل file/text/document_id إلى Document|
|5|`extract_upload`|`backend/app/services/extractor.py:73–102`|فحص وقراءة PDF/DOC/DOCX/TXT|
|6|`make_analysis`|`backend/app/routes/api.py:131–156`|تحليل، detection، حفظ نتيجة وأسئلة|
|7|`analyze`|`backend/app/services/text_engine.py:58–69`|NLP محلي: summary/keywords/questions|
|8|`ai_detection`|`backend/app/services/text_engine.py:144–160`|تقدير heuristic لنمط الكتابة، ليس إثباتًا|
|9|`paraphrase_text`|`backend/app/routes/api.py:384–400`|Endpoint الـparaphrasing والتحقق من المدخلات|
|10|`paraphrase_with_ollama`|`backend/app/services/llm_provider.py:88–122`|طلب native API من Ollama/qwen3.5:4b|
|11|`generate_questions`|`backend/app/services/text_engine.py:92–126`|توليد 5 أسئلة fallback من النص|
|12|`submit_questions`|`backend/app/routes/api.py:415–444`|تصحيح الإجابات وتحديث LearningProfile|
|13|`grade_answer`|`backend/app/routes/api.py:46–60`|تصحيح deterministic للأنواع المختلفة|
|14|`build_recommendations`|`backend/app/services/recommendations.py:30–42`|ترتيب محتوى المدرسين المناسب للضعف|
|15|`score_explanation`|`backend/app/services/recommendations.py:17–27`|حساب score شفاف من 100|
|16|`upload_video`|`backend/app/routes/api.py:252–276`|رفع فيديو Teacher وربطه بـsubject/topic|
|17|`create_teacher_explanation`|`backend/app/routes/api.py:574–606`|إنشاء محتوى تعليمي/ربطه بفيديو|
|18|`own_document`|`backend/app/routes/api.py:63–68`|حماية ملكية المستند (أو admin)|
|19|`dashboard`|`backend/app/routes/api.py:545–569`|Dashboard مختلف حسب role ومن بيانات المستخدم فقط|
|20|`request`|`frontend/src/services/api.js:23–30`|Axios wrapper يوحد طلبات React وأخطاء API|

---

## 1) خريطة المشروع الفعلية

```text
EduMind-AI/
├─ backend/
│  ├─ app/
│  │  ├─ __init__.py              Flask app factory, CORS, error handlers
│  │  ├─ config.py                config: SQLite/PostgreSQL, Ollama, storage
│  │  ├─ auth.py                  current_user + role authorization decorator
│  │  ├─ models.py                SQLAlchemy ORM models
│  │  ├─ routes/
│  │  │  ├─ auth_routes.py        register/login/profile/password endpoints
│  │  │  └─ api.py                documents, AI, quizzes, teachers, dashboard
│  │  └─ services/
│  │     ├─ extractor.py          text extraction
│  │     ├─ text_engine.py        local NLP / detection / question fallback
│  │     ├─ llm_provider.py       Ollama paraphrase + optional OpenAI enrichment
│  │     ├─ recommendations.py    transparent content matching
│  │     └─ storage.py            local/S3 video and local file storage
│  ├─ migrations/                 Alembic schema migrations
│  ├─ tests/                      API وOllama-provider unit/integration-style tests
│  └─ instance/edumind.db         SQLite development database (لم تُقرأ بياناتها)
├─ frontend/src/
│  ├─ App.jsx                     React routes/auth screens/protected UI route
│  ├─ services/api.js             Axios base URL, Bearer token, request wrapper
│  ├─ pages/                      analysis, documents, study, learning, teachers…
│  └─ components/                 AppShell, metrics, progress UI
├─ database/schema.sql, seed_data.py  ملفات schema/seed إضافية
├─ uploads/                       ملفات runtime مرفوعة؛ ليست source code
└─ docs/architecture.md           وصف مساعد؛ لا يُقدَّم كدليل أعلى من الكود
```

### الـBackend وRoutes

`create_app` في `backend/app/__init__.py:27–91` ينشئ Flask، يفعّل SQLAlchemy/Migrate/JWT/CORS، ثم يسجل:

- `auth_bp` تحت `/api/auth`: register, login, profile, password reset.
- `api_bp` تحت `/api`: documents, analysis, paraphrase, quizzes, teacher videos/content, profiles, recommendations, dashboards.

### فهرس الـAPI Endpoints الفعلية

|المجموعة|Method / path|الحماية/الدور|وظيفة الكود|
|---|---|---|---|
|Auth|POST `/api/auth/register`|Public|إنشاء student/teacher|
||POST `/api/auth/login`|Public|إصدار access JWT|
||POST `/api/auth/forgot-password`|Public|طلب reset token/email إذا SMTP configured|
||POST `/api/auth/reset-password`|Public|تأكيد token وتغيير password|
||GET/PUT `/api/auth/me`|JWT|قراءة/تعديل profile بدون role|
||PUT `/api/auth/me/password`|JWT|تغيير password بعد current password|
||DELETE `/api/auth/me`|JWT|حذف الحساب بعد confirmation/password|
|Catalogue/teachers|GET `/api/subjects`|Public|subjects مع topics|
||GET `/api/teachers`, `/api/teachers/<id>`|Public|عرض profiles/content|
||GET `/api/teacher/explanations`|Teacher|محتوى المدرس الحالي|
||PUT `/api/teacher/profile`|Teacher|تعديل bio/qualifications/experience|
|Documents|POST `/api/documents/upload`|JWT|رفع وحفظ document|
||GET `/api/documents`, `/api/documents/<id>`|JWT + ownership detail|library/extracted text|
||DELETE `/api/documents/<id>`|JWT + owner/admin|حذف file والrow|
||POST `/api/analyze`, `/api/detect`|JWT|analysis أو heuristic detection|
||POST `/api/documents/compare`, `/compare/extract`|JWT|Jaccard comparison / in-memory extract|
|Writing/quiz|POST `/api/paraphrase`|JWT|Ollama rewrite|
||POST `/api/questions/generate`, `/questions/submit`|JWT + ownership|إعادة quiz أو submit/grading/profile|
|Learning|GET `/api/learning-profile`, `/recommendations`|JWT|progress وmatching|
||POST `/api/explanations/<id>/complete`|JWT|حفظ history وزيادة view|
||GET `/api/history`; POST `/api/saved-content/<id>`|JWT|عرض history / save|
|Video/content|POST `/api/videos/upload`; GET `/api/videos`|Teacher|رفع/list own videos|
||PUT `/api/videos/<id>/publication`; DELETE `/api/videos/<id>`|Teacher + owner|publish/delete own video|
||GET `/api/videos/<id>/download`|JWT + owner أو student published|protected playback|
||GET `/api/teacher-videos`|Student|published teacher videos|
||POST/PUT/DELETE `/api/teacher/explanations...`|Teacher (delete teacher/admin)|CRUD content|
|Dashboard/admin|GET `/api/dashboard`|JWT|dashboard by role|
||GET `/api/teacher/dashboard`|Teacher|teacher dashboard alias|
||GET `/api/admin/dashboard`, `/users`, `/teachers`|Admin|admin metrics/lists|
||PUT `/api/admin/teachers/<id>/approval`; DELETE `/api/admin/content/<id>`|Admin|approval/content delete|

### الـFrontend

React 18 + Vite + React Router + Axios. `frontend/src/services/api.js:3` يضبط base URL الافتراضي `http://127.0.0.1:5000/api`. الـrequest interceptor يضع `Authorization: Bearer <token>` من `localStorage` في كل request. `App.jsx:58` يحمي التنقل في الواجهة فقط؛ الحماية الحقيقية موجودة في Flask decorators والتحقق من الـDB.

### Database / ORM

الـORM هو Flask-SQLAlchemy. الـmodels المهمة: `User`, `TeacherProfile`, `Subject`, `Topic`, `Document`, `AnalysisResult`, `StudyQuestion`, `StudentAnswer`, `LearningProfile`, `TeacherExplanation`, `VideoUpload`, `LearningHistory`, `SavedContent`. افتراضيًا database هي SQLite (`backend/instance/edumind.db`)؛ يمكن تغييرها لـPostgreSQL عبر `DATABASE_URL` في `config.py:16–20`. لم يتم افتراض أن PostgreSQL مستخدمة فعليًا محليًا.

### ما المنفّذ فعلًا وما ليس كذلك

|الحالة|ما يؤيده الكود|
|---|---|
|منفذ|JWT، roles Student/Teacher/Admin، رفع واسترجاع وحذف documents، استخراج PDF/DOC/DOCX/TXT، تحليل محلي، heuristic AI detection، compare similarity، quiz وحساب Learning Profile، Teacher videos/content، recommendation scoring، Ollama paraphrase.
|موجود اختياريًا|OpenAI enrichment فقط إذا `AI_PROVIDER=openai` ومعه مفتاح؛ لا ينبغي القول إنه شغال افتراضيًا لأن default هو `ollama`، و`_enabled` في `llm_provider.py:20–21` يقصر enrichment على OpenAI.
|غير موجود/غير مكتمل|OCR للـscanned PDFs صراحة غير مفعّل (`extractor.py:98–101`). لا يوجد plagiarism/corpus matching؛ الـcomparison هو Jaccard للكلمات بين نصوص يرسلها المستخدم. لا يوجد ML model حقيقي لـAI detection. لا يوجد rating submission endpoint ظاهر. `TeacherRecommendation` model موجود لكن endpoint recommendations لا يحفظ صفوفًا فيه. واجهة Forgot Password في `App.jsx:60–64` تعرض success بعد timer ولا تستدعي `authApi.forgotPassword`، رغم أن endpoint الخلفي موجود.
|تعارض واجهة/كود|واجهة التسجيل تقول إن teacher “reviewed before publishing” (`App.jsx:78`)؛ لكن `register` ينشئه `is_approved=True` (`auth_routes.py:43–45`) و`activate_teacher_profiles` يفعّل كل teachers (`__init__.py:13–24`). إذن approval workflow ليس حاجز نشر فعليًا الآن.

---

## 2) أهم Functions — شرح عملي موثق

> **صيغة الكود أدناه مقتطفات حقيقية مختصرة من نفس الدالة، وليست إعادة كتابة كاملة.** “مين بيناديها” يتكلم عن call sites المباشرة الظاهرة في السورس.

### 1. `register` — إنشاء الحساب

- **المسار/المدى:** `backend/app/routes/auth_routes.py:25–46`.
- **Input:** JSON: `name`, `email`, `password`, `role` (student/teacher)، واختياريًا academic level/biography/qualifications.
- **Output:** JSON user بدون hash ورسالة، HTTP 201؛ أو `ValueError` يتحول 400.
- **مقتطف:**

```python
role = payload.get("role", "student").lower()
if role not in {"student", "teacher"}: raise ValueError(...)
user = User(name=name, email=email, role=role, ...)
user.set_password(password)
db.session.add(user); db.session.flush()
if role == "teacher": db.session.add(TeacherProfile(user_id=user.id, ..., is_approved=True))
db.session.commit()
```

- **بالمصري:** بيعمل validation بسيط، يمنع admin self-registration، ويحوّل الباسورد لـhash قبل الحفظ. الـ`flush()` يجيب user id قبل إنشاء TeacherProfile. React `RegisterPage` يستدعي `/auth/register` عبر `authApi.register` في `App.jsx:77`.
- **ليه بالطريقة دي؟** uniqueness على email في DB + فحص قبلها، وhash بدل تخزين password. مثال: طالبة تسجل فتتخزن `User`; مدرس يسجل فيتخزن `User` و`TeacherProfile`.

### 2. `login` — تسجيل الدخول وJWT

- **المسار/المدى:** `backend/app/routes/auth_routes.py:50–62`.
- **Input:** JSON email/password. **Output:** `access_token` وuser أو 401.
- **مقتطف:**

```python
user = User.query.filter_by(email=email).first()
if user is None or not user.verify_password(payload.get("password") or ""):
    return jsonify(...), 401
token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
return success({"access_token": token, "user": user.to_dict()})
```

- **مين بيستدعيها؟** HTTP `POST /api/auth/login` من `LoginPage` سطر 54. `verify_password` من model مستخدمة جواها.
- **بالمصري/السبب:** بيجيب الـuser بالإيميل، يقارن hash، وبعدها token identity فيه user id. الـrole claim موجود لتوافق client، لكن authorization لا يثق فيه وحده. مثال: React يخزن token في `edumind_token` ويرسله في Bearer header.

### 3. `roles_required` و`current_user` — Authorization الحقيقي

- **المسار/المدى:** `backend/app/auth.py:14–16` و`19–37`.
- **Input:** `roles` وقت تعريف endpoint، ثم JWT في HTTP header. **Output:** wrapper ينفذ view أو 401/403.
- **مقتطف:**

```python
verify_jwt_in_request()
user = current_user()
if user is None: return api_error(..., 401)
if user.role not in roles: return api_error(..., 403)
return view(*args, **kwargs)
```

- **مين بيستخدمها؟** teacher endpoints مثل `upload_video:251`، admin endpoints مثل `admin_users:650`، وteacher content. `current_user()` يحوّل JWT identity إلى `User` من DB.
- **بالمصري/السبب:** ده Decorator: كود يلف الدالة قبل تشغيلها. أهم نقطة للمناقشة: الـrole المعتمد عليه من DB الحالي، مش claim داخل token؛ فـtoken قديم أو claim مزور لا يحوّل student لـteacher. مثال: `GET /teacher/explanations` من student يرجع 403.

### 4. `document_from_request` و`persist_document` — توحيد مدخل المستند

- **المسار/المدى:** `backend/app/routes/api.py:84–95` و`98–110`.
- **Input:** multipart `file`، أو JSON/form `document_id`، أو `text` وname/subject/topic. **Output:** كائن `Document` غير/مُلتزم حسب caller.
- **المقتطف:**

```python
if request.files.get("file"):
    text, filename = extract_upload(upload)
    upload.stream.seek(0)
    url, _, file_type = save_upload(upload, ..., "documents", ALLOWED_DOCUMENTS)
    return persist_document(text, filename, file_type, url, ...)
if document_id: return own_document(int(document_id))
return persist_document(text, payload.get("name") or "Untitled study note", "text", None, ...)
```

- **مين بيستدعيها؟** `upload_document`, `analyze_document`. `persist_document` ينادي `infer_topic`.
- **بالمصري/السبب:** بدل ما كل endpoint يعالج file وtext لوحده، الدالة بتعمل pathway واحدة. تحفظ extracted text وmetadata في DB، والـfile في uploads. مثال: paste notes أو upload PDF الاتنين ينتهوا `Document` قابل للتحليل.

### 5. `extract_upload` / `extract_bytes` — استخراج النص

- **المسار/المدى:** `backend/app/services/extractor.py:50–70` و`73–102`.
- **Input:** Werkzeug upload وoptional max bytes. **Output:** `(text, safe_filename)` أو `ValueError`.
- **بالمصري:** بتنضف الاسم، تتحقق من extension وMIME والـmagic bytes، تقرأ بحد حجم، ثم: TXT بأكثر من encoding؛ PDF بـ`pypdf`; DOCX بـ`python-docx`; DOC بـantiword أو Microsoft Word COM على Windows. `extract_upload` تستدعي `extract_bytes`.
- **ليه؟** يمنع امتداد مزيف/ملف فارغ ويعطي errors مفهومة. لا OCR: PDF الصورة بدون selectable text مرفوض بصراحة. مثال: المقارنة تستخرج upload in-memory عند `POST /documents/compare/extract` ولا تخزنه.

### 6. `make_analysis` — قلب document analysis

- **المسار/المدى:** `backend/app/routes/api.py:131–156`.
- **Input:** `Document`, level، flag `persist_analysis`. **Output:** `(report, detection)`.
- **مقتطف:**

```python
report = analyze(document.extracted_text, level)
report = enrich_analysis(document.extracted_text, level, report)
detection = ai_detection(document.extracted_text)
db.session.add(AnalysisResult(...))
if not document.questions:
    questions = valid_study_questions(report.get("study_questions"))
    for item in questions: db.session.add(StudyQuestion(...))
db.session.commit()
```

- **مين بيستدعيها؟** `analyze_document` و`generate_questions`. تعتمد على `analyze`, `enrich_analysis`, `ai_detection`, `valid_study_questions`.
- **بالمصري/السبب:** بيبدأ local report، ثم يسمح فقط بـOpenAI enrichment الاختياري، يعمل heuristic detection، ويحفظ analysis وquestions مرة واحدة. `valid_study_questions` فلتر مهم عشان مخرجات provider malformed ما تدخلش DB. مثال: تحليل notes يطلع summary/key points/keywords/questions وAI estimate.

### 7. `analyze` — local NLP fallback

- **المسار/المدى:** `backend/app/services/text_engine.py:58–69`.
- **Input:** text وlevel. **Output:** dict فيه summary, key_points, keywords, statistics, explanation, study_questions.
- **بالمصري:** orchestrator بسيط بيعمل normalize، rank للجمل بتكرار الكلمات، ثم `explain` حسب level و`generate_questions`. مش LLM ولا model متدرّب؛ هو rule/keyword based fallback inspectable. `make_analysis` هو caller الأساسي.

### 8. `ai_detection` — تقدير كتابة AI

- **المسار/المدى:** `backend/app/services/text_engine.py:144–160`.
- **Input:** text. **Output:** `ai_probability`, `human_probability`, `confidence`, `label`, explanation.
- **المقتطف:**

```python
generic = sum(clean.lower().count(phrase) for phrase in (...))
uniformity = 1 - min(1, (max(lengths)-min(lengths)) / ...)
repetition = 1 - min(1, len(set(token_list)) / max(1, len(token_list)))
probability = round(min(94, 20 + generic*9 + uniformity*25 + repetition*22))
```

- **مين بيستدعيها؟** `make_analysis` وendpoint `detect`.
- **بالمصري/السبب:** يقيس عبارات عامة، تشابه أطوال الجمل، وتكرار الكلمات؛ ويضع cap 94. النتيجة **estimate فقط** ويكتب هذا صراحة، فلا نقول “يكشف AI بدقة” ولا plagiarism. مثال: `POST /detect` يرجع label likely_ai/mixed/likely_human.

### 9. `paraphrase_text` ثم `paraphrase_with_ollama`

- **المسارات/المدى:** endpoint `backend/app/routes/api.py:384–400`؛ provider `backend/app/services/llm_provider.py:88–122`.
- **Input:** JSON text وstyle من academic/professional/simple/natural/formal. **Output:** rewritten text/style/language أو 400/502/503.
- **المقتطف:**

```python
language = detect_language(text)
rewritten = paraphrase_with_ollama(text, style, language)
# provider body
{"model": current_app.config.get("OLLAMA_MODEL", "qwen3.5:4b"),
 "prompt": f"{_paraphrase_instructions(style, language)}...{text}",
 "stream": False, "think": False, "options": {"temperature": 0.55}}
```

- **مين بينادي؟** `WritingToolsPage` يستدعي `/paraphrase`; endpoint يستدعي provider؛ provider يستدعي `_is_local_ollama_url` و`_paraphrase_instructions`.
- **بالمصري/السبب:** backend هو اللي يتكلم مع Ollama، مش browser. بيمنع أي base URL غير loopback HTTP، يطلب `/api/generate` من `127.0.0.1:11434` افتراضيًا، ويقبل فقط output حقيقي ومختلف. model الافتراضي فعليًا `qwen3.5:4b` في `config.py:39–41`. مثال: نص عربي يتعرف `ar` ويأخذ prompt MSA؛ انقطاع Ollama يظهر 503 مفهوم.

### 10. `generate_questions` (local) وendpoint `generate_questions`

- **المسارات/المدى:** local `backend/app/services/text_engine.py:92–126`؛ endpoint `backend/app/routes/api.py:405–410`.
- **Input:** text وkey_terms optional؛ endpoint يأخذ owned `document_id`. **Output:** 5 short-answer prompts محلية أو persisted question list.
- **بالمصري:** local function تختار جمل/keywords وتنتج خمسة styles: definition, conceptual, analysis, critical, application بالعربي أو الإنجليزي. endpoint إن وجد questions يرجعها؛ إن لم يوجد يشغل `make_analysis(... persist_analysis=False)` والتي في أول مرة تحفظ questions لأن شرط الحفظ خاص فقط بـAnalysisResult. مثال: طالب يرجع Quiz محفوظ لنفس document بدل توليد مختلف كل مرة.

### 11. `grade_answer` و`submit_questions` — التصحيح وLearning Profile

- **المسارات/المدى:** `grade_answer` `backend/app/routes/api.py:46–60`; `submit_questions` `415–444`.
- **Input:** question/answer للدالة، و`answers: [{question_id, answer}]` للendpoint. **Output:** feedback/boolean؛ score وresults.
- **المقتطف:**

```python
correct, feedback = grade_answer(question, answer)
db.session.add(StudentAnswer(..., is_correct=correct))
profile.performance_score = ((previous_score * previous_attempts) + new_score) / (previous_attempts + 1)
profile.attempts = previous_attempts + 1
profile.weakness_score = 100 - profile.performance_score
```

- **بالمصري/السبب:** MCQ/true-false exact normalized match؛ short answer يقبل الإجابة لو exact answer داخلها أو overlap للـterms >=60%. يتحقق إن question تبع document للمستخدم، ثم يسجل answer ويحدث moving average. مثال: أول إجابة غلط في topic تعمل performance 0 وweakness 100؛ إجابة صح لاحقة تصبح average 50 وweakness 50.

### 12. `score_explanation` و`build_recommendations`

- **المسار/المدى:** `backend/app/services/recommendations.py:17–27`, `30–42`.
- **Input:** TeacherExplanation, LearningProfile, student academic level؛ وlimit. **Output:** score/desire level أو list ranked.
- **بالمصري:** algorithm شفاف: subject 30، topic 25، difficulty 20، student level 10 (أو 4 partial)، rating 10، completion 5. weak >=60 → beginner؛ >=35 → intermediate؛ غير كده advanced. endpoint `recommendations:504–511` يأخذ أضعف موضوعين للمستخدم ويعيد أعلى 5، ولا يحفظ `TeacherRecommendation` model. مثال: طالب ضعفه 80 في Variables يرشح explanation beginner لنفس subject/topic أولًا.

### 13. `upload_video` و`video_type`

- **المسار/المدى:** endpoint `backend/app/routes/api.py:252–276`; validation `backend/app/services/storage.py:13–30`.
- **Input:** teacher JWT + multipart video/subject_id/topic_id. **Output:** video metadata HTTP 201 أو error.
- **بالمصري:** يتحقق role teacher، subject/topic relationship، extension MP4/MOV/WebM وMIME وcontainer signature، ثم `VideoStorage.save_video`. default local filesystem، اختياري S3، وحجم max 200 MiB من config. transaction rollback ويحذف object لو حصل failure بعد حفظه. مثال: Teacher يرفع MP4 كـdraft ثم ينشره بـ`PUT /videos/<id>/publication`.

### 14. `create_teacher_explanation`

- **المسار/المدى:** `backend/app/routes/api.py:574–606`.
- **Input:** Teacher form: title/subject/difficulty/content type، optional video_id أو media/material uploads. **Output:** serialized `TeacherExplanation`, HTTP 201.
- **بالمصري:** content record هو اللي يربط title/description/level/subject/topic بملف media. الفيديو الموجود لازم يكون ملك teacher؛ وتتحول media URL إلى protected API download path. ده هو الجسر بين content المدرس وrecommendations. مثال: Teacher يرفع video، ثم ينشئ explanation video بـvideo_id.

### 15. `own_document` و`dashboard`

- **المسار/المدى:** `backend/app/routes/api.py:63–68`, `545–569`.
- **Input:** document id/current JWT؛ dashboard current user. **Output:** Document أو 400 عند عدم الملكية؛ dashboard role-specific JSON.
- **بالمصري:** `own_document` يمنع واحد يقرأ/يحلل doc حد تاني إلا admin. dashboard يفلتر documents/answers/profiles/videos بالـuser id، ثم يحسب metrics وactivity. مثال: `/documents/<id>` يعرض extracted text للمالك فقط، وdashboard student لا يجمع صفوف غيره.

### 16. `request` — عقد الاتصال من React

- **المسار/المدى:** `frontend/src/services/api.js:23–30` (والـinterceptor `6–10`).
- **Input:** HTTP method/url/data/config. **Output:** `response.data.data` أو `Error` برسالة API.
- **بالمصري:** بيخلي كل pages تستخدم response shape واحد. الـinterceptor يركب Bearer token تلقائي. مثال `AnalysisPage.jsx:13–14` يرسل FormData لـ`/analyze` أو JSON للنص.

---

## 3) 18 أجزاء كود مرشحة لسؤال “اشرحه سطر سطر”

|#|الموضع|شرح سطر-بسطر بالمصري|
|---:|---|---|
|1|`auth_routes.py:26–46`|26 يقرأ JSON بأمان؛ 27–30 ينظف المدخلات ويحدد default role؛ 31–38 validation ومنع email مكرر؛ 39 ينشئ ORM object؛ 40 يحول password إلى hash؛ 41–45 يضيف rows ثم commit؛ 46 يرجع HTTP 201 JSON موحد.
|2|`auth_routes.py:51–62`|51 payload؛ 53 lookup بالإيميل؛ 54–55 authentication fail 401؛ 56–58 compatibility activation للـteacher؛ 61 JWT identity=user id وclaim role؛ 62 response. كلمة JWT: token موقّع يثبت session، مش password.
|3|`auth.py:22–35`|22 factory للـdecorator؛ 23 `@wraps` يحافظ على metadata؛ 25 يتحقق من Bearer JWT؛ 26 يقرأ user من DB؛ 27–32 يفحص وجوده ودوره؛ 33 يشغل endpoint الحقيقي. ده Middleware-like behavior في Flask decorator.
|4|`__init__.py:27–49`|28 Flask app؛ 29 config؛ 30–31 folders؛ 33–35 initialize ORM/migration/JWT؛ 36–43 CORS؛ 45–49 register Blueprints مع URL prefixes. CORS يسمح للـfrontend origin يعمل HTTP request من browser.
|5|`api.py:98–110`|100 يتأكد file؛ 102 extraction؛ 103 يرجع stream لبدايته قبل التخزين؛ 104 يحفظ file؛ 105 يحفظ DB; 106–108 يختار document قديم بعد ownership؛ 109–110 fallback للنص المباشر.
|6|`extractor.py:73–102`|74 secure filename؛ 76–80 validate extension/MIME؛ 81 read limit؛ 86–91 magic bytes؛ 93 استخراج فعلي؛ 98–101 errors خاصة بالنص الفارغ/scanned PDF. Exception handling هنا يحول أخطاء libraries لرسالة user-friendly.
|7|`api.py:131–156`|132 local NLP؛ 133 optional enrichment؛ 134 detection؛ 136–139 row AnalysisResult؛ 141–153 generate/validate/persist StudyQuestions مرة؛ 154 commit؛ 155 serialization. فصل service عن route بيقلل تكرار business logic.
|8|`text_engine.py:28–40`|28–30 token filtering + Counter للـkeywords؛ 33–36 source sentences/empty case؛ 37 ranking map؛ 38 score sentence بجمع وزن كلماتها؛ 39–40 يختار الأعلى ثم يرتب حسب مكانها الأصلي. ده extractive summary وليس generation.
|9|`text_engine.py:144–160`|145 normalize؛ 146 tokens/sentences؛ 147–148 empty return؛ 149 generic phrases؛ 150–152 length uniformity/repetition؛ 153 formula/cap؛ 154–160 response وdisclaimer. NLP هنا rules مش classifier.
|10|`llm_provider.py:77–85`|78 parse URL؛ 80 لا يسمح غير `http`; 82–85 يقبل IP loopback أو `localhost` فقط. هدفه يمنع تحويل backend لطلب Ollama على server خارجي.
|11|`llm_provider.py:96–122`|96–102 body model/prompt/stream false/think false؛ 103–106 POST `/api/generate`; 107–115 network/HTTP errors mapped safely؛ 117–121 validates response ليس فارغًا ولا مطابقًا للنص؛ 122 يرجع rewrite فقط.
|12|`api.py:415–444`|417 answers؛ 418–419 reject empty؛ 424–426 ownership لكل question؛ 428 grading؛ 430 insert StudentAnswer؛ 431–441 create/find profile ثم weighted average وweakness؛ 443 commit؛ 444 overall score.
|13|`recommendations.py:17–42`|18 default weights؛ 19 difficulty من weakness؛ 21–26 يجمع points؛ 31 يجلب published content لنفس subject؛ 33–41 scores/reason؛ 42 sorts top limit. Algorithm explainable وليس black box.
|14|`storage.py:13–30`|15–18 name/extension؛ 19–21 MIME consistency؛ 22–23 header ثم reset stream؛ 24–29 signatures WebM/MP4/MOV؛ 30 metadata. ده defense إضافي غير extension فقط.
|15|`api.py:252–276`|254 file؛ 258–264 IDs وتبعية topic للsubject؛ 265 adapter storage؛ 267 save bytes، 268 metadata DB؛ 271–275 rollback/delete cleanup؛ 276 success. لا يعرض `storage_key` في `to_dict`.
|16|`api.py:342–358`|345 lookup؛ 346 current user؛ 347–352 owner أو student + published teacher check؛ 353 storage abstraction؛ 354–355 redirect لـS3 presigned URL أو 356–358 local `send_file`. الفيديو ليس من `/uploads` public route.
|17|`models.py:147–168`|147 table Document؛ 150 FK user/index؛ 152 storage URL؛ 154 extracted text؛ 155–156 optional taxonomy; 161–162 cascade related analysis/questions; 164–168 serializer يخفي extracted text افتراضيًا. ORM model يربط Python class بجدول SQL.
|18|`api.js:6–29`|6–10 interceptor يضيف Authorization؛ 12–21 response interceptor يعلّم 401؛ 23 wrapper؛ 25 Axios HTTP request؛ 26 يخرج inner `data`; 27–28 يحول response errors لرسالة UI. JSON هو payload text structured بين frontend/backend.

### مصطلحات مختصرة تنقال في المناقشة

- **API / Endpoint:** عقد تواصل HTTP؛ مثال `POST /api/analyze` endpoint يستقبل request ويرجع JSON.
- **HTTP Request:** method + URL + headers + body؛ multipart للملفات وJSON للنصوص.
- **Decorator:** `@jwt_required()` أو `@roles_required(...)` يضيف check قبل function endpoint.
- **ORM / Database Model:** SQLAlchemy يحول `User`/`Document` objects إلى rows وrelations بدل SQL raw غالبًا.
- **JWT:** access token موقّع يحمل identity؛ لا يغني عن DB authorization.
- **Middleware:** في Flask الدور مشابه لهنا decorators/interceptors/error handlers، مش middleware class ظاهر منفصل.
- **NLP:** معالجة نص؛ هنا tokenization, keywords, extractive summary وقواعد.
- **Exception Handling:** `try/except`, `ValueError`, rollback؛ يمنع response crash ويحافظ على consistency.

---

## 4) Architecture وData Flow حسب الكود

```mermaid
flowchart LR
  U[Student / Teacher / Admin] --> R[React + Vite]
  R -->|Axios JSON/FormData\nAuthorization Bearer JWT| F[Flask REST API]
  F --> A[JWT + roles_required\nrole re-read from DB]
  F --> ORM[SQLAlchemy ORM]
  ORM --> DB[(SQLite default\nor PostgreSQL via DATABASE_URL)]
  F --> X[extractor.py\nPDF/DOC/DOCX/TXT]
  F --> N[text_engine.py\nlocal NLP + heuristic detection]
  F --> O[Ollama local loopback\n/api/generate\nqwen3.5:4b]
  F --> S[Local uploads or optional S3\nVideoStorage]
  N --> Q[StudyQuestion]
  Q --> SA[StudentAnswer]
  SA --> LP[LearningProfile\nperformance/weakness]
  LP --> REC[recommendations.py]
  REC --> TC[Published TeacherExplanation]
  TC --> R
```

### رحلة Login

1. React `LoginPage` يبعت JSON لـ`POST /api/auth/login`.
2. Flask ينادي `verify_password` على hash، ويصدر JWT بالـuser id.
3. React يحفظ token وuser في `localStorage` (`App.jsx:54`).
4. Axios request interceptor يحط `Bearer token`. أي endpoint protected يستخدم `jwt_required` أو `roles_required`، والـrole الحاسم يُقرأ من DB.

### رحلة Document → Analysis → نتيجة

1. React يرسل text أو multipart file إلى `/api/analyze`.
2. `document_from_request` إما يستخرج النص ويرفع الأصل، أو يصنع Document من text؛ ثم يحفظ Document.
3. `make_analysis` يشغل local `analyze` و`ai_detection`; OpenAI enrichment فقط عندما configuration يجعلها enabled.
4. يُحفظ `AnalysisResult` و`StudyQuestion` ثم JSON report يرجع مباشرة للواجهة.
5. ملحوظة: Ollama **ليس** جزءًا من document analysis الافتراضي؛ موجود في paraphrase فقط.

### رحلة Quiz → Weak Topics → Teacher Content

1. السؤال محفوظ مع Document وtopic عند توفر subject/topic.
2. `/questions/submit` يضمن ملكية السؤال، يصحح، ويحفظ `StudentAnswer`.
3. لكل topic، `LearningProfile` يحسب average من 0/100 وتكون `weakness_score = 100 - performance_score`.
4. `/recommendations` يأخذ أضعف topicين ويقارنها بـpublished `TeacherExplanation` في نفس subject.
5. matching يفضل نفس topic وlevel المناسب للضعف؛ يرجع أعلى 5. الـTeacher content يتربط بالـstudent من خلال subject/topic/profile وليس assignment مباشر للمدرس.

### رحلة Teacher Video

1. Teacher فقط يرفع MP4/MOV/WebM مع subject/topic.
2. `VideoStorage` يحفظ local أو S3، وDB يحفظ metadata/status draft.
3. Teacher ينشئ `TeacherExplanation` ويربطه بـ`video_id`، ثم ينشر الفيديو.
4. Student يرى published videos فقط ويحمّل من protected download endpoint؛ لا يوجد public raw videos path.

---

## 5) ملاحظات Audit: نقاط قوة ومخاطر/قيود فعلية

### نقاط قوة

- role authorization يعتمد DB وليس JWT role claim فقط.
- password hashing بـWerkzeug؛ email unique؛ لا admin self-registration.
- ownership checks للـdocuments/questions/videos؛ dashboard filters records by current user.
- validate file extension/MIME/signature للفيديو وmagic bytes لبعض documents؛ size limit للفيديو 200 MiB.
- transactions فيها commit/rollback وبعض cleanup للـstorage.
- AI detection مصاغ صراحة كـheuristic وليس accusation؛ recommendations explainable بالأوزان.
- يوجد tests source تغطي auth, roles, documents, videos, quiz/profile, paraphrase provider؛ **لم يتم تشغيلها في هذا audit، فلا نزعم pass.**

### نقاط تحتاج ذكرها بصراحة

1. JWT مخزن في `localStorage`، والـarchitecture doc نفسه يقترح لاحقًا short-lived access + httpOnly refresh cookie؛ XSS risk نظري مهم.
2. `SECRET_KEY` يولد عشوائيًا إذا environment غير مضبوط (`config.py:14`)؛ سيبطل sessions/reset tokens بعد restart محليًا. production لازم persistent env secret.
3. لا rate limiting / email verification / refresh-token revocation / audit logging ظاهر في source.
4. AI detection heuristic قائم على كلمات وتكرار/أطوال، لا dataset ولا evaluation metrics ولا proof. AI Detection ≠ Plagiarism Detection.
5. Summary/questions local fallback keyword-based؛ جودة short-answer grading تعتمد overlap 60% وقد تخطئ semantic paraphrases.
6. `_json_completion` يمكنه OpenAI، لكن default `AI_PROVIDER=ollama` يعني document enrichment لا يعمل افتراضيًا؛ Ollama paraphrase يفشل مع 503 إذا الخدمة/model غير متاح.
7. Document upload route يسمح `.pdf/.docx/.txt` فقط (`ALLOWED_DOCUMENTS`) بينما comparison extraction يسمح `.doc` أيضًا؛ فرق مقصود/موجود يجب معرفته.
8. `save_upload` للـdocuments لا يفرض explicit size limit خاص به غير global request `MAX_CONTENT_LENGTH` (الافتراضي مبني على max video/compare = نحو 202 MiB)، بينما extractor يقرأ أول 10 MiB حين لا max_bytes؛ upload كبير ممكن يتخزن ثم extraction يقرأ حدها فقط. ده edge case يستحق إصلاح لاحقًا.
9. Teacher approval workflow متعارض: UI تقول reviewed لكن backend auto-approves؛ admin approval endpoint موجود لكن ليس gate فعلي.
10. Forgot password backend موجود ويرسل SMTP إذا configured، لكن current Frontend forgot form mock/timer ولا تناديه.
11. `TeacherRecommendation` table/model غير مستخدم في flow recommendation الحالي؛ النتيجة computed on read فقط.
12. `text_engine.paraphrase` (`129–141`) موجود لكن endpoint لا يستخدمه؛ paraphrasing endpoint يعتمد Ollama فقط. ده كود محتمل غير مستخدم في runtime.
13. `VideoUpload.status` default draft، لكن `create_teacher_explanation` default `is_published=True`؛ وجود explanation يمكن أن يكون published بينما الفيديو نفسه لا يفتح للطالب حتى video publication. يلزم ضبط flow UX.
14. لا endpoint ظاهر للـrating أو تحديث `completion_rate` رغم وجود الحقول؛ `complete_explanation` يزيد `view_count` فقط.

---

## 6) أسئلة المناقشة المتوقعة وإجابات نموذجية (55)

### A. General Project Questions

1. **إيه مشكلة EduMind؟** يحول material أكاديمي لنص مُحلل وأسئلة ومتابعة ضعف، ثم يرشح content من مدرسين حسب subject/topic/level.
2. **إيه الفرق بين AI وHuman support هنا؟** AI/local NLP يستخرج insight/questions؛ المحتوى التعليمي نفسه `TeacherExplanation` منشأ من teacher.
3. **هل كل claim في landing page مدعوم؟** لا؛ أرقام مثل 10K+ students/500+ teachers/95% satisfaction في `App.jsx` هي UI copy ولا يوجد مصدر بيانات/backend يثبتها.
4. **إيه الـMVP الحقيقي؟** Auth، documents، analysis، quizzes، profiles، recommendations، teacher video/content.
5. **إيه بيانات user الأساسية؟** name/email/password_hash/role/academic_level/preferences؛ password plaintext غير مخزن.
6. **إزاي تمنع user يشوف بيانات غيره؟** JWT identity → `current_user`; filters by `user_id`; `own_document`; ownership check questions/videos.

### B. Python & Flask

7. **ليه Flask؟** مناسب REST API خفيف وواضح، Blueprints وdecorators وSQLAlchemy integration؛ مناسب حجم MVP. مش ادعاء إنه الأفضل لكل scale.
8. **يعني إيه Blueprint؟** مجموعة endpoints منظمة؛ auth منفصل عن باقي API ثم registered بprefix.
9. **يعني إيه app factory؟** `create_app` ينشئ app/config/extensions عند التشغيل، فيسهل اختبارها بـtest config منفصل.
10. **ازاي error handling شغال؟** `ValueError` يتحول JSON 400، 413 لحجم الملف، 404، وJWT callbacks لـ401.
11. **إيه فايدة `db.session.flush()`؟** يرسل insert pending لكي يتوفر `user.id`/`document.id` قبل commit النهائي.
12. **ليه rollback مع video upload؟** حتى metadata في DB ما تبقاش موجودة لو storage فشل، ويحاول حذف object اللي اتخزن.

### C. Frontend & Backend

13. **إزاي React بيتصل؟** Axios base URL + `request()`؛ backend يرجع `{success,data}` والwrapper يرجع `data` فقط.
14. **ليه FormData؟** الملفات binary وmetadata معًا في multipart، بخلاف paste text الذي JSON.
15. **إيه دور Axios interceptor؟** يضيف Bearer JWT تلقائيًا لكل request ويرصد 401 للـUI.
16. **هل Protected route في React كفاية؟** لا، ده UI guard فقط؛ Flask guards هي security boundary.
17. **هل Forgot Password UI شغالة end-to-end؟** لا في current frontend؛ تعرض confirmation محلي بعد timeout ولا تستدعي endpoint رغم وجوده.
18. **إزاي الفيديو protected في frontend؟** `fetchProtectedMedia` يطلب blob بالـJWT ثم `URL.createObjectURL` للـvideo tag.

### D. Database & SQL

19. **إيه ORM؟** طبقة تربط classes Python بجداول SQL؛ `User.query` و`db.session` بدل queries raw في أغلب الكود.
20. **ما العلاقة بين Document وQuestion؟** Document واحد له `questions` relationship وFK `StudyQuestion.document_id` مع cascade delete.
21. **ليه UniqueConstraint في LearningProfile؟** profile واحد لكل user+subject+topic، فلا تتكرر حسابات الضعف لنفس scope.
22. **هل database SQLite ولا PostgreSQL؟** الافتراضي الموجود في config SQLite file؛ PostgreSQL مدعوم بالـ`DATABASE_URL` و`psycopg`، لا نقول إنه active بدون environment.
23. **إيه cascade delete؟** عند حذف user/document، rows التابعة المعرّفة cascade مثل documents/questions/analysis تمسح؛ وفي delete account في explicit deletion لبعض models أيضًا.
24. **هل `TeacherRecommendation` مستخدم؟** model موجود، لكن endpoint الحالي يحسب recommendation live ولا يضيف rows له.

### E. Authentication & Security

25. **إزاي password آمن؟** `generate_password_hash` عند registration/change/reset و`check_password_hash` عند login.
26. **هل JWT role claim مصدر القرار؟** لا؛ `roles_required` يعيد user من DB ويقارن `user.role` الحالي.
27. **إزاي تمنع role escalation؟** register يقبل student/teacher فقط، update profile لا يعالج role، وauthorization DB-backed.
28. **ليه response forgot password واحد للحساب وغير الحساب؟** لمنع account enumeration؛ لا يكشف هل email مسجل.
29. **إيه مشكلة localStorage token؟** أسهل demo لكن تعرضه لـXSS؛ improvement: httpOnly secure cookies + refresh rotation/CSP.
30. **هل admin يقدر يشوف كل docs؟** `own_document` يسمح admin؛ لكن documents listing العادي يفلتر current user. لا يوجد endpoint admin documents list ظاهر.

### F. AI, NLP & Ollama

31. **ليه Ollama؟** local inference للـparaphrase: privacy/تحكم، لا key في frontend، URL loopback فقط؛ trade-off يحتاج runtime/model وموارد محلية.
32. **هل qwen3.5:4b مستخدم فعلًا؟** هو default config ويُرسل في request body؛ يمكن override env، فلا ندعي أنه محمّل/شغال على الجهاز دون تشغيل.
33. **إيه endpoint Ollama؟** `/api/generate`, POST JSON، stream false/think false، timeout default 60 ثانية.
34. **هل analysis يستخدم Ollama؟** لا في المسار الافتراضي؛ analysis محلي + optional OpenAI enrichment فقط عند config محدد.
35. **ما معنى NLP هنا؟** tokenization، stop words، keyword frequency، extractive summary، simple language detection، question scaffolding.
36. **إزاي system يتعامل مع Ollama unavailable؟** provider يرفع `ParaphraseProviderError` ويظهر endpoint 503/502 برسالة مفهومة، لا fallback local paraphrase في هذا endpoint.

### G. Quiz Generation

37. **الأسئلة بتتولد إزاي؟** local `generate_questions` يبني 5 prompt templates من contexts/keywords؛ optional OpenAI enrichment لو enabled ثم validation.
38. **هل Quiz AI-generated دائمًا؟** لا. الافتراضي local rule-based fallback، وليس LLM بالضرورة.
39. **إزاي تمنع أسئلة AI المكسورة؟** `valid_study_questions` يتأكد النوع/question/answer/options، ويرجع local set لو provider output غير صالح.
40. **إزاي تصحح short answer؟** normalize ثم exact substring أو >=60% overlap بين expected terms والanswer terms؛ limitation أنها ليست semantic grading.
41. **هل correct answer يظهر قبل الحل؟** `StudyQuestion.to_dict` لا يظهره افتراضيًا؛ submit response يرجعه داخل results بعد الإجابة.

### H. Text Analysis & Paraphrasing

42. **AI detection ولا plagiarism؟** detection هنا heuristic لأسلوب writing؛ plagiarism يحتاج مقارنة بمصادر/corpus وإثبات similarity attribution، وده غير موجود.
43. **إزاي similarity compare؟** Jaccard: intersection/union لمجموعات words بعد stop words، فيرجع percentage؛ لا semantic embeddings ولا plagiarism verdict.
44. **إيه limitations للـsummary؟** extractive keyword scoring، فيلتقط جمل من النص ولا يفهم السياق كـLLM وقد يضعف بالعربية/النصوص الخاصة.
45. **كيف تحافظ paraphrasing على اللغة؟** `detect_language` يقارن عدد Arabic/Latin letters ثم instructions تختلف؛ لكن mixed language edge cases ممكنة.
46. **هل paraphrasing يضمن صحة 100%؟** لا؛ prompt يطلب preserve facts ومخرج مختلف، لكن LLM قد يخطئ، لذلك يحتاج human review.

### I. System Design

47. **إزاي weak topics تتحسب؟** لكل user/topic، score moving average من quiz answers (صح=100، غلط=0)، weakness=100-score.
48. **ليه recommendation explainable؟** weights ثابتة وreason text؛ تقدر تقول score جه من subject/topic/difficulty/level/rating/engagement.
49. **إزاي teacher content يرتبط بالاحتياج؟** Student profile → weak topic/subject → published explanations في نفس subject ثم ranking يفضل topic/level.
50. **إزاي storage قابل للتغيير؟** `VideoStorage` abstraction تختار local أو S3 من config؛ download يرجع local file أو S3 presigned URL.
51. **ليه videos لا تتخدم من `/uploads`؟** route يقفل paths تبدأ `videos/`، والحصول عليها من protected endpoint فقط.

### J. Testing, Limitations & Future Work

52. **هل الاختبارات نجحت؟** لا أدّعي نتيجة؛ السورس يحتوي tests، لكن audit لم يشغّلها حسب scope read-only/no installs.
53. **إيه أهم tests المكتوبة؟** roles DB-backed، analysis authenticated، video validation/publication, paraphrase provider mocked, quizzes/profile, document ownership/delete، dashboard isolation، reset password.
54. **إيه أول improvements؟** أصلح forgot password frontend/approval flow، rate limits، httpOnly refresh, OCR، robust document size validation، async jobs للملفات/LLM، semantic grading/evaluation.
55. **إيه trade-off في local Ollama؟** خصوصية وتكلفة/API independence مقابل setup/latency/model availability/CPU-GPU dependence.

---

## 7) أسئلة ربط الـPresentation بالكود

|سؤال قد يجي من الدكتور|إجابة لا تتجاوز الدليل|
|---|---|
|ليه استخدمتوا Ollama؟|الكود يقصر paraphrase على local loopback Ollama ويستخدم model default qwen3.5:4b؛ السبب التقني الظاهر privacy/local control. لا ندعي benchmark أو تكلفة فعلية لأنها غير موجودة.
|ليه Flask بدل Django/FastAPI؟|المشروع فعلًا Flask Blueprint/SQLAlchemy/JWT؛ مناسب MVP REST بسيط. لا يوجد مقارنة performance في code تثبت أنه أفضل مطلقًا.
|إزاي weak topics بتتحدد؟|من `LearningProfile`: moving average للصح/الغلط، ثم weakness=100-performance، مش من AI prediction model.
|AI Detection vs Plagiarism؟|الأول heuristic patterns محلية؛ الثاني يحتاج source comparison ومش منفذ. document comparison فقط Jaccard بين inputs user.
|إزاي كل user يشوف بياناته بس؟|JWT identity ثم DB filters/ownership checks؛ وroles decorator للدور. اذكر أن admin استثناء مقصود في `own_document`.
|هل teacher approval موجود؟|endpoint/model موجودين، لكن register/app startup/login تجعل teacher approved فعليًا؛ فلا نصفه manual approval workflow مكتمل.
|هل users/teachers counts في Landing حقيقية؟|لا يوجد query أو analytics يربطها بالـUI؛ هي static copy.
|هل system بيستخدم OpenAI؟|الكود يملك optional function فقط إذا config=OpenAI ومفتاح موجود؛ default Ollama، فلا نقول deployed/active.
|هل videos recommendation تعمل؟|content matching يعمل لأي published TeacherExplanation؛ player يظهر فيديو لو media URL وcontent type video، لكن content/rating/completion update flows ناقصة جزئيًا.

---

## أهم 20 نقطة لازم أكون فاهمها قبل مناقشة EduMind AI.

1. المشروع React frontend + Flask REST API + SQLAlchemy، SQLite default وPostgreSQL option.
2. الـAPI prefixes هما `/api` و`/api/auth`، وJSON response غالبًا envelope `{success, data}`.
3. login يصدر JWT identity=user id، وAxios يرسله Bearer token.
4. React protected route UX فقط؛ Flask هو حارس الأمان الحقيقي.
5. `roles_required` يقرأ الـrole من DB، فلا يثق في JWT role claim وحده.
6. password لا يتخزن plain text؛ hash/verify بـWerkzeug.
7. Student وTeacher فقط يقدروا يسجلوا؛ admin لا self-register.
8. documents ممكن text مباشر أو PDF/DOCX/TXT، وتتحفظ extracted text في DB.
9. `.doc` متاح للمقارنة فقط، مش normal document upload.
10. scanned PDF OCR غير منفذ؛ لازم selectable text.
11. analysis المحلي keyword/extractive وليس model توليدي افتراضيًا.
12. AI detection heuristic، لا يثبت authorship ولا plagiarism.
13. plagiarism detection غير موجود؛ comparison هو Jaccard keyword similarity بين texts supplied.
14. Ollama/qwen3.5:4b مخصص فعليًا لـparaphrasing في default path، local loopback فقط.
15. لو Ollama أو model مش شغال، paraphrase يرجع error؛ لا يوجد fallback endpoint local.
16. quizzes تتحفظ مع document، والتصحيح short answer rule-based محدود.
17. weak topic = `100 - moving average performance` لكل user/subject/topic.
18. recommendations transparent (30/25/20/10/10/5) ولا تحفظ حاليًا في `TeacherRecommendation`.
19. Teacher يرفع video draft، ينشئ explanation، والطالب لا يشاهد إلا published video عبر protected endpoint.
20. أهم صراحة في المناقشة: forgot-password UI mock، approval flow ليس manual gate، localStorage JWT وOCR/rating/semantic grading/rate limiting فرص تطوير حقيقية.
