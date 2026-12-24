from copy import deepcopy
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\shoro\OneDrive\Desktop\EduMind-AI video redesign")
SOURCE = Path(r"C:\Users\shoro\OneDrive\Desktop\Report Part A (Shrouq Ahmed)(3).docx")
OUT = ROOT / "EduMind_AI_Final_Graduation_Report.docx"
ARCH = ROOT / ".report-work" / "edumind_architecture.png"

def font(size, bold=False):
    try: return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
    except: return ImageFont.load_default()

def architecture_image():
    ARCH.parent.mkdir(exist_ok=True)
    im = Image.new("RGB", (1600, 900), "white")
    d = ImageDraw.Draw(im)
    navy, blue, light, ink, green = "#082b5c", "#087df1", "#eaf5ff", "#102b50", "#dff4ee"
    def box(xy, title, lines, fill=light):
        d.rounded_rectangle(xy, radius=24, fill=fill, outline=blue, width=4)
        x1,y1,x2,y2=xy; d.text((x1+25,y1+20),title,font=font(28,True),fill=navy)
        yy=y1+70
        for line in lines:
            d.text((x1+25,yy),line,font=font(21),fill=ink); yy+=32
    def arrow(a,b):
        d.line([a,b],fill=blue,width=6); d.polygon([(b[0],b[1]),(b[0]-18,b[1]-10),(b[0]-18,b[1]+10)],fill=blue)
    d.text((420,25),"EduMind AI implementation architecture",font=font(38,True),fill=navy)
    box((70,170,430,430),"React client",["Vite single-page application","React Router, Axios and CSS","Student, teacher and admin views"])
    box((620,135,1030,470),"Flask REST API",["Blueprints: /api and /api/auth","JWT authentication and role checks","Upload, analysis, quiz and profile routes"],"#eef8ff")
    box((1190,120,1530,335),"Services",["Text-engine fallback","Ollama paraphrasing","Optional OpenAI enrichment"],green)
    box((1190,530,1530,760),"Data and storage",["SQLAlchemy ORM","SQLite local fallback / PostgreSQL","Local or S3 video storage"],"#fff6e6")
    box((620,590,1030,800),"Learning workflow",["Documents, questions and answers","Learning profiles and recommendations","Teacher explanations and history"],"#f4efff")
    arrow((430,300),(620,300)); arrow((1030,260),(1190,230)); arrow((1030,380),(1190,620)); arrow((825,470),(825,590)); arrow((620,695),(430,365))
    im.save(ARCH)

def delete_paragraph(p):
    p._element.getparent().remove(p._element)

def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); tcPr.append(shd)

def add_text(doc, text, style='Normal'):
    p=doc.add_paragraph(style=style); p.add_run(text); return p

def add_table(doc, headers, rows, caption):
    p=doc.add_paragraph(); p.style='Caption' if 'Caption' in [s.name for s in doc.styles] else 'Normal'; p.add_run(caption)
    t=doc.add_table(rows=1, cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style='Table Grid'
    for i,h in enumerate(headers):
        c=t.rows[0].cells[i]; c.text=h; shade(c,'0B4F92'); c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for r in c.paragraphs[0].runs: r.font.color.rgb=RGBColor(255,255,255); r.font.bold=True
    for row in rows:
        cells=t.add_row().cells
        for i,v in enumerate(row):
            cells[i].text=v; cells[i].vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
    return t

def add_code(doc):
    add_text(doc, 'The recommendation score is calculated by the following genuine function from backend/app/services/recommendations.py. It shows that the matching process is transparent and weighted rather than a black-box prediction.', 'Normal')
    code='''def score_explanation(explanation, profile, student_level, weights=None):\n    weights = weights or DEFAULT_WEIGHTS\n    desired_level = recommended_level(profile.weakness_score)\n    score = 0.0\n    score += weights["subject"] if explanation.subject_id == profile.subject_id else 0\n    score += weights["topic"] if explanation.topic_id == profile.topic_id else 0\n    score += weights["difficulty"] if explanation.difficulty_level == desired_level else 0\n    score += weights["student_level"] if explanation.target_student_level == student_level else weights["student_level"] * 0.4\n    score += weights["rating"] * min(1, explanation.rating / 5)\n    score += weights["engagement"] * min(1, explanation.completion_rate / 100)\n    return round(score, 1), desired_level'''
    p=doc.add_paragraph(); p.paragraph_format.left_indent=Inches(.25); p.paragraph_format.right_indent=Inches(.25)
    run=p.add_run(code); run.font.name='Consolas'; run._element.rPr.rFonts.set(qn('w:eastAsia'),'Consolas'); run.font.size=Pt(8)
    add_text(doc, 'Listing 4-1: Extract from the implemented recommendation scoring function.', 'Caption' if 'Caption' in [s.name for s in doc.styles] else 'Normal')

def add_chapter(doc, number, title):
    doc.add_page_break(); p=doc.add_paragraph(style='Heading 1'); p.add_run(f'Chapter {number}: {title}' if number else title)

def body(doc, heading, paragraphs, level=2):
    p=doc.add_paragraph(style=f'Heading {level}'); p.add_run(heading)
    for text in paragraphs: add_text(doc,text)

def count_words(doc):
    return sum(len(p.text.split()) for p in doc.paragraphs)+sum(len(c.text.split()) for t in doc.tables for row in t.rows for c in row.cells)

architecture_image()
doc=Document(SOURCE)
# Remove Part A's provisional reference section so there is exactly one final list.
reference_start = next((i for i, p in enumerate(doc.paragraphs) if i >= 590 and p.text.strip() == 'References'), None)
if reference_start is not None:
    for p in list(doc.paragraphs[reference_start:]):
        delete_paragraph(p)

add_chapter(doc,4,'Design, Implementation, and Testing')
add_text(doc,'This chapter documents the implemented EduMind AI system rather than the intended design alone. The review of the local source code confirms a browser-based React client, a Flask REST API, SQLAlchemy data models, JWT-protected routes and a mixture of local and optional external language-processing services. The chapter explains how these components are connected and how the implementation was evaluated.','Normal')
body(doc,'4.1 Detailed Design',[
'EduMind AI uses a client–server architecture. The client is a Vite-built React application organised around route-level pages and shared components. React is suitable for this project because the interface consists of stateful forms, protected views and data-driven lists; components can render the same business data in different student, teacher and administrator contexts (React, 2026). The frontend uses React Router for navigation and Axios for requests to the API. The central App component holds the authenticated user state, while the AppShell component controls protected navigation and persists the selected visual theme in local storage.',
'The backend follows the Flask application-factory pattern. The factory initialises SQLAlchemy, Flask-Migrate, Flask-JWT-Extended and cross-origin configuration before registering separate authentication and API blueprints. The authentication blueprint handles registration, login, password reset, profile updates and account deletion. The API blueprint exposes document upload, analysis, question, learning-profile, recommendation, dashboard, teacher-content and administration endpoints. This separation gives the system a clear boundary between presentation, HTTP validation, domain services and persistence. Flask is a lightweight WSGI framework that supports such route-oriented web applications and extension-based configuration (Pallets Projects, 2026).',
'The persistent model is relational. The User entity is linked to optional TeacherProfile, Document and VideoUpload records. Documents own AnalysisResult and StudyQuestion records; StudentAnswer records are aggregated into LearningProfile entries. TeacherProfile has expertise and published TeacherExplanation records, while TeacherRecommendation connects a learner, a learning profile and a matched explanation. SQLAlchemy maps these relationships and supplies the ORM operations used by the API (SQLAlchemy, 2026). In local configuration the application defaults to SQLite, while the environment can provide a PostgreSQL URL for deployment. This corrects the earlier Part A description: PostgreSQL is supported, but it is not the only verified runtime database.',
'Figure 4-1 shows the actual component flow. The browser sends authenticated requests with a bearer token. The Flask API validates the request, calls extraction, text-engine, provider, storage or recommendation services as required, and persists results through SQLAlchemy. The local text engine always provides deterministic keyword extraction, extractive summaries, question prompts, similarity and a heuristic AI-writing estimate. Optional OpenAI enrichment can replace selected analysis fields when configured, whereas paraphrasing deliberately requires a local Ollama service. Therefore, external AI availability is not assumed for every capability.'
])
p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run().add_picture(str(ARCH),width=Inches(6.1))
add_text(doc,'Figure 4-1: Implemented EduMind AI system architecture.', 'Caption' if 'Caption' in [s.name for s in doc.styles] else 'Normal')
body(doc,'4.2 Implementation',[
'Implementation is divided into interface, API, service and storage responsibilities. The React pages cover landing, role selection, login and registration, dashboard, document library, writing tools, study, teachers, recommendations, learning history and profile settings. Protected routes wrap feature pages in AppShell. The backend receives JSON or multipart requests, validates role ownership and returns a consistent JSON envelope. Media is stored by a small storage abstraction that supports a local directory or S3-compatible storage. The implementation uses CSS and theme variables for light/dark presentation rather than a separate duplicate interface.',
'The analysis route creates a Document record from entered text; upload routes extract text from PDF, DOCX or TXT input. The text-engine module tokenises English and Arabic words, filters stop words, ranks sentences for summaries and key points, constructs five document-grounded practice prompts and calculates lexical statistics. Its AI-detection output is explicitly a local writing-pattern heuristic, not evidence of authorship. This scope is important because no trained AI-detector model or benchmark accuracy result is present in the repository.'
])
body(doc,'4.2.1 Experimental Setup',[
'The verified development environment is Windows with a Python virtual environment and a Node-based frontend toolchain. The frontend package manifest specifies React 18.3.1, React DOM 18.3.1, React Router 6.28.0, Axios 1.7.7 and Vite 5.4.10. The backend requirements specify Flask 3.0.3, Flask-SQLAlchemy 3.1.1, Flask-JWT-Extended 4.6.0, Flask-Migrate 4.0.7, pypdf 4.2.0, python-docx 1.1.2, psycopg and boto3. The report therefore does not claim the Part A technologies Hugging Face, spaCy, NLTK, TensorFlow, Django or Heroku as implemented dependencies.',
'A standard development computer with a current web browser, Node.js, Python and network access is sufficient for the web application. The configured database is SQLite for local execution unless DATABASE_URL is set. Upload limits are configured at 50 MiB for document comparison and 200 MiB for video uploads. OpenAI enrichment requires AI_PROVIDER=openai and a valid API key. The paraphrasing endpoint instead expects a local Ollama endpoint at 127.0.0.1:11434 and the configured qwen3.5:4b model. These configuration values are environment-driven and should not be placed in the source code (OpenAI, 2026; Ollama, 2026).'
],3)
body(doc,'4.2.2 Description of Datasets',[
'No formal benchmark dataset is included in the repository, and no three-dataset experimental evaluation was found. The application operates on user-entered text, uploaded PDF/DOCX/TXT materials, seeded subjects/topics and teacher content, and records produced during quizzes. The automated test suite uses small synthetic strings to verify API behaviour, Arabic handling, file validation, ownership boundaries and recommendation flows. These inputs are suitable for functional verification but are not a representative corpus for measuring model accuracy or educational impact.',
'Accordingly, this report treats the testing inputs as controlled functional data rather than a research dataset. Text is normalised before tokenisation; extracted document text is stored with document metadata; quiz attempts contribute to a topic-specific learning profile. Any future empirical evaluation should define an ethically approved corpus, split it into development and held-out sets, document licences and report error analysis separately.'
],3)
body(doc,'4.2.3 User Interface',[
'The implemented interface contains the following verified screens: landing and role selection; student/teacher registration and login; a student dashboard; document analysis; writing tools for detection, paraphrasing and comparison; document library; study questions; learning progress; teacher directory and profile; recommendations; teacher dashboard; administrator dashboard; and profile settings. Each screen is rendered by a corresponding React page in the local project. The interface uses form validation, loading states, error notices, role-aware navigation and persisted light/dark theme controls.',
'Real runtime screenshots could not be included in this report because the supplied environment lacks a running browser/application capture session and the document renderer lacks LibreOffice. No mock, generated or design-only images have been substituted. During final submission, screenshots should be captured from a locally running EduMind instance and inserted after this section with captions for the login/registration, student dashboard, analysis, study, learning progress, teacher and administrator screens. This is an evidence limitation, not a claim that the interfaces do not exist.'
],3)
body(doc,'4.2.4 Application',[
'The integrated workflow begins when a visitor selects a role, registers or signs in. The client stores the issued JWT locally and Axios appends it as a bearer token to subsequent API calls. A student can upload material or enter text; the backend extracts or normalises the text, creates a document record and returns analysis. Questions are then persisted against the document. Submitting answers stores StudentAnswer records, updates the relevant LearningProfile and makes low-performing topics available to the recommendation service. The service ranks published explanations by subject, topic, difficulty, learner level, teacher rating and prior completion rate.',
'Teacher users can create a profile, upload and publish videos, and view their content list. Administrative routes provide dashboards and teacher approval management. The route layer checks current user identity and role before allowing ownership-sensitive actions such as document deletion, video publication or administration. This is complemented by explicit upload validation and local/S3 storage abstraction. Listing 4-1 gives a concise example of the implemented matching algorithm.'
],3)
add_code(doc)
add_table(doc,['Layer','Implemented responsibility','Evidence'],[
['Client','Routes, forms, role views, theme and API calls','React pages, App.jsx and AppShell.jsx'],
['API','Authentication, validation and resource routes','Flask blueprints in auth_routes.py and api.py'],
['Services','Extraction, local NLP, optional providers and matching','services/extractor.py, text_engine.py, llm_provider.py and recommendations.py'],
['Data','Users, documents, questions, learning and teacher records','SQLAlchemy models.py']], 'Table 4-1: Implemented EduMind AI component responsibilities.')
body(doc,'4.3 Testing',[
'Testing was planned at several complementary levels. Functional testing checks visible user operations such as registration, login, document upload, analysis, question generation, answer submission, recommendation retrieval, video publication and profile updates. Each case is defined by valid and invalid input, expected HTTP status, returned data and user-visible feedback. Unit testing is suitable for deterministic functions such as normalisation, local question generation, similarity and recommendation weighting. Integration testing is suitable for complete request paths crossing Flask routes, authentication, SQLAlchemy models and storage abstractions.',
'API testing should verify authentication and authorisation boundaries as well as success behaviour. Examples include ensuring that a student cannot upload a teacher video, one user cannot delete another user’s document and unpublished teacher video cannot be downloaded by a student. Security-oriented testing includes rejected invalid file types, request size checks, password verification, JWT-required routes and safe error messages. Usability testing should ask representative students and teachers to complete realistic tasks and record completion, confusion points and accessibility observations; no user-study sample or survey results are claimed here.',
'Performance testing remains a future activity. The acceptance criteria should specify realistic text lengths, concurrent users and target latency for external provider calls. It would be misleading to claim the Part A target of two to three seconds without recorded measurements. The existing automated tests can demonstrate correctness of selected endpoints, but not production scalability, AI reliability or learning outcomes.'
])
body(doc,'4.4 Summary',[
'This chapter described the implemented React–Flask system, the relational data model, local and optional AI services, role-based workflows and an evidence-based testing approach. It distinguishes the deterministic local fallback from external AI-dependent functionality and establishes the limits that guide the findings in Chapter 5.'
])

add_chapter(doc,5,'Results and Discussion')
add_text(doc,'This chapter reports only evidence available from the inspected repository and executed checks. It does not convert planned features, automated test source code or interface designs into unsupported performance claims.','Normal')
body(doc,'5.1 Findings',[
'The source review confirms that EduMind AI is implemented as an integrated web application rather than a collection of static screens. The frontend production build completed successfully, transforming 1,654 modules and producing a Vite distribution. Backend Python syntax compilation also completed successfully during the project review. The repository contains automated tests for authentication, uploads, ownership checks, teacher video publication, comparison, question generation, Arabic question handling, password reset, dashboard isolation and the Ollama provider. These tests give useful module-level evidence of intended and implemented API behaviour.',
'However, the test execution environment did not contain pytest, so the backend automated suite could not be run in this review. Also, no running Ollama service, OpenAI key or user-study evidence was available. Therefore, live paraphrasing, OpenAI enrichment, end-to-end browser workflows, external storage and usability outcomes remain unverified in this report. The distinction is material: the local text-engine and route implementations are present, while service-dependent outputs require their configured services.'
])
body(doc,'5.1.1 Experimental Results',[
'Table 5-1 records the actual checks performed for this report. Build and syntax checks were executed successfully. The pytest command did not run because the active virtual environment reported that pytest was unavailable. This is reported as an environment limitation rather than a product failure.'
],3)
add_table(doc,['Test scenario','Operation','Expected result','Actual result','Status'],[
['Frontend production build','npm run build','Vite compiles the application','Build completed; 1,654 modules transformed','Pass'],
['Backend syntax','python -m compileall','Python files compile without syntax error','Compilation completed with exit code 0','Pass'],
['Backend automated suite','python -m pytest -q','Existing tests execute','pytest module unavailable in active virtual environment','Not executed'],
['External paraphrasing','Ollama-dependent endpoint','Configured local service returns rewrite','No local Ollama service evidence available','Not verified'],
['Browser UI capture','Run/capture application','Real screen evidence available','No browser capture session/LibreOffice renderer available','Not verified']], 'Table 5-1: Evidence-based project checks performed for this report.')
body(doc,'5.1.2 Ablation Study',[
'A formal statistical ablation study is not possible because the project contains no benchmark dataset, repeated measurements or trained model variants. Instead, a module-level contribution analysis was performed from the source architecture. Removing authentication would prevent protected account, document, teacher and learning operations. Removing extraction would prevent uploaded files from becoming usable text. Removing the local text engine would remove the offline summary, keywords, questions, similarity and heuristic detection fallback. Removing quiz/profile updates would break the connection between assessment and personalised teacher recommendations. Removing the recommendation service would leave learning results without the human-support matching step.',
'The evaluation is qualitative and architectural, not numerical. It shows dependencies in the workflow, not accuracy improvements. Future work should execute controlled task datasets and compare a local-only path against provider-enriched analysis, and a recommendation path with/without individual scoring factors, while protecting learner data.'
],3)
body(doc,'5.2 Goals Achieved',[
'The main objective of an integrated academic-support platform is substantially achieved at the implementation level: the code contains a working client/server architecture, data model and role-aware routes. AI-writing estimation is partially achieved because the implementation is a heuristic estimate with an explicit non-proof warning, not a validated detector. Paraphrasing is partially achieved because it relies on a configured local Ollama service. Document analysis, extractive summaries, key points and questions are implemented through the local engine, with optional OpenAI enrichment. Document comparison is implemented using term-set similarity and keyword differences rather than semantic embedding evaluation. Learning profiles and teacher matching are implemented, but their educational effectiveness is not evaluated with real users. The objective of a user-friendly interface is implemented through the page structure and theme support, but requires formal usability testing before it can be claimed as achieved empirically.'
])
body(doc,'5.3 Further Work',[
'The architecture provides a practical basis for further development, but the next steps should address verification, deployment and educational evaluation rather than merely adding more features.'
])
body(doc,'5.3.1 Enhancements and Future Features',[
'Priority enhancements include a reproducible deployment configuration with persistent secrets and managed database/storage; a documented provider-health screen; asynchronous processing for large files; controlled semantic retrieval for teacher content; accessibility review; audit logging; and a consent-aware retention policy. A formal evaluation protocol could compare extractive and provider-enriched summaries, measure question quality with educators and investigate whether recommendation explanations improve learner choice. The existing storage abstraction makes a managed object store a realistic deployment enhancement, while the relational model can support richer reporting without replacing the core architecture.'
],3)
body(doc,'5.3.2 Limitations and Incomplete Work',[
'Several Part A aspirations are not fully verified or are broader than the code. There is no implemented Hugging Face dependency, trained detector, benchmark-dataset evaluation or measured accuracy. AI detection is heuristic and must not be used for disciplinary decisions. OpenAI enrichment is optional rather than a guaranteed service. Paraphrasing depends on a local Ollama installation and a model. The source includes video upload/publishing rather than verified audio/PDF/text teacher-content workflows described in Part A. Teacher approval is automatically activated for teacher accounts in the reviewed backend, so a strict independent approval workflow is not verified. The administrator interface provides teacher management and dashboards, but the wider moderation/analytics claims in Part A require separate verification. Finally, the unavailable pytest package prevented a live execution of the included backend test suite during this review.'
],3)
body(doc,'5.4 Social and Ethical Implications',[
'EduMind AI is intended to support learning and writing, not to replace academic judgement. The local detector already returns an explanation that its probability is a heuristic estimate and not proof of authorship. This safeguard should be retained in the interface, documentation and institutional guidance. Any educator who reviews an AI-writing estimate should use it as a prompt for conversation and corroborating evidence, not as the basis for an automatic academic-misconduct decision. Generative paraphrasing presents a related risk: it should help a learner improve their own expression while preserving citation, attribution and responsibility for submitted work.',
'Privacy and professional responsibility are equally important. The project stores user identity, documents, extracted text, quiz answers, learning profiles and teacher-content metadata. JWT protection, ownership checks and upload validation are positive implementation controls, but deployment must add persistent secrets, transport encryption, least-privilege database access, secure backups and a transparent retention/deletion policy. Users should know which text is stored, which optional external provider processes it and whether it is retained. Sensitive coursework should not be sent to a third-party AI provider without a clear lawful basis and informed consent.',
'The recommendation logic is deliberately interpretable: subject, topic, difficulty, learner level, rating and engagement contribute weighted points. This helps explain a match, but it can still disadvantage new teachers with little rating/engagement history or oversimplify a learner’s needs. Weight choices should be reviewed with educators, and recommendations should be presented as options rather than labels of ability. Copyright and licence obligations also apply to uploaded documents and teacher media. The system should process only material that users have the right to upload and must respect institutional policy and applicable data-protection law.'
])
body(doc,'5.5 Summary',[
'The available evidence supports the existence of a coherent, multi-role EduMind implementation and a successful frontend build/syntax check. It does not support claims of detector accuracy, learner outcomes, provider reliability or production performance. The chapter has therefore evaluated goals conservatively and identified concrete deployment, evaluation and governance work.'
])

add_chapter(doc,6,'Conclusions')
add_text(doc,'EduMind AI was developed to address the fragmentation of academic text support: students often need to analyse material, improve writing, practise concepts and locate appropriate human help through separate tools. The project integrates these activities in a React and Flask web application with protected accounts, document processing, local text analysis, study questions, learning profiles and teacher content. The implementation provides a credible technical foundation for the proposed workflow from academic material to practice and human support.','Normal')
body(doc,'6.1 Summary of the Work',[
'The work began from the need for an academic assistant that supports understanding without treating automated outputs as authoritative academic judgement. The completed codebase implements a single-page client, REST API, relational models and service modules. Students can manage accounts, submit text or documents, receive extractive analysis and key points, generate questions, submit answers and view topic-level learning progress. Teacher and administrator paths provide additional content and management capabilities. The local fallback engine keeps several core functions available without a remote provider, while optional OpenAI enrichment and local Ollama paraphrasing make provider boundaries explicit.',
'The final implementation review also clarified the difference between design intention and evidence. The project has successfully built a deployable application structure and verified the production frontend build and Python syntax. Existing backend tests cover important API paths, although they were not executable in the active review environment because pytest was absent. No accuracy, latency or usability claims are made beyond the available evidence. This conservative conclusion is important for an educational system that deals with student work and AI-writing estimates.'
])
body(doc,'6.2 Main Contributions',[
'The principal contribution is the integration of text processing, formative assessment, learning analytics and teacher support in one understandable workflow. Rather than only producing an analysis result, EduMind AI links document-grounded questions to learning profiles and then to transparent teacher-explanation matching. The system also contributes a local, inspectable baseline for summary, keywords, questions, similarity and AI-pattern estimation, reducing dependence on opaque external services for every action.',
'A second contribution is the explicit treatment of boundaries. AI-writing detection is represented as a heuristic estimate; provider-dependent paraphrasing is surfaced as a configured service; and recommendations are scored from visible factors. These choices make the project more defensible than unsupported claims of automated accuracy. With future evaluation, secure deployment and educator-led governance, EduMind AI can develop into a useful platform for responsible academic support.'
])

add_chapter(doc,'','References')
refs=[
'Axios (2026) Axios documentation. Available at: https://axios-http.com/docs/intro (Accessed: 13 December 2026).',
'Flask-JWT-Extended (2026) Flask-JWT-Extended documentation. Available at: https://flask-jwt-extended.readthedocs.io/ (Accessed: 13 December 2026).',
'Ollama (2026) API documentation. Available at: https://docs.ollama.com/api (Accessed: 13 December 2026).',
'OpenAI (2026) API documentation. Available at: https://platform.openai.com/docs/ (Accessed: 13 December 2026).',
'Pallets Projects (2026) Flask documentation. Available at: https://flask.palletsprojects.com/ (Accessed: 13 December 2026).',
'React (2026) React documentation. Available at: https://react.dev/learn (Accessed: 13 December 2026).',
'SQLAlchemy (2026) SQLAlchemy ORM documentation. Available at: https://docs.sqlalchemy.org/en/21/orm/ (Accessed: 13 December 2026).'
]
for ref in refs: add_text(doc,ref)
add_chapter(doc,'','الملخص العربي')
add_text(doc,'يتناول هذا المشروع تطوير نظام «إيدومايند للذكاء الاصطناعي» بوصفه منصة ويب لمساندة الطلاب في تحليل النصوص الأكاديمية والتعلّم الموجّه. تنطلق المشكلة من تشتت أدوات الكتابة والتحليل والمراجعة، وصعوبة ربط نتائج التحليل باحتياجات المتعلم الفعلية ودعم المعلمين. يعتمد النظام المنفذ على واجهة React وخدمة خلفية مبنية بإطار Flask وقاعدة بيانات علائقية عبر SQLAlchemy، مع مصادقة تعتمد على رموز JWT.', 'Normal')
add_text(doc,'يوفّر النظام إدخال النصوص ورفع الوثائق واستخراج النص، والتلخيص القائم على اختيار الجمل والكلمات المفتاحية، وتوليد أسئلة دراسية، ومقارنة الوثائق، وتتبّع الإجابات لتكوين ملف تعلم حسب الموضوع. كما يدعم أدوار الطالب والمعلم والمسؤول، ويطابق تفسيرات المعلمين المنشورة مع احتياج المتعلم بالاعتماد على الموضوع والصعوبة والمستوى والتقييم والتفاعل. وتستخدم ميزة تقدير النص المولّد بالذكاء الاصطناعي مؤشرات محلية إرشادية ولا تمثل دليلاً قاطعاً على التأليف. أما إعادة الصياغة فتتطلب خدمة Ollama محلية مضبوطة في بيئة التشغيل، مع إمكانية إثراء بعض التحليلات بخدمة OpenAI عند توافر الإعدادات المناسبة.', 'Normal')
add_text(doc,'أثبتت مراجعة المشروع نجاح بناء الواجهة الإنتاجية وفحص الصياغة البرمجية للجزء الخلفي، كما تضم الشفرة اختبارات لمسارات واجهة البرمجة والحماية والملفات والأسئلة والتوصيات. ولم تُدّعَ نتائج دقة أو أداء أو أثر تعليمي لغياب مجموعة بيانات معيارية ودراسة مستخدمين وخدمات خارجية تعمل أثناء المراجعة. ويوصي المشروع مستقبلاً بإجراء تقييم تربوي منظم، وتحسين النشر الآمن وسياسات الاحتفاظ بالبيانات، وإشراك المعلمين في مراجعة معايير التوصية والاستخدام المسؤول للذكاء الاصطناعي.', 'Normal')

for section in doc.sections:
    section.top_margin=Inches(0.9); section.bottom_margin=Inches(0.9)
doc.save(OUT)
print(OUT)
print('WORD_COUNT',count_words(doc))
