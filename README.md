# استدراك | Istidrak
**فرز بلاغات تعثّر التوصيل | Triage for Delayed and Failed Delivery Reports**

خدمة API صغيرة تستقبل بلاغ تعثّر توصيل، وتعيد **توصية** بمسار المراجعة: `normal` (المراجعة المعتادة) أو `high` (المراجعة المبكرة).
مشروع تحدٍّ اختياري ضمن دورة «ممارسات هندسة البرمجيات لأنظمة الذكاء الاصطناعي» (أكاديمية سدايا).

| | |
|---|---|
| الإصدار | `v1.0.0` · النموذج `istidrak-lr-1.0.0` |
| Pull Request المراجَع | [#1 CI: quality gate, Docker image release and verification](https://github.com/Sultan-Ayed/istidrak-sultan/pull/1) |
| تشغيل الإصدار النهائي (CI and release) | [CI and release - checks of the release commit](https://github.com/Sultan-Ayed/istidrak-sultan/commit/bbf172a90d86f318fa6ee56c45c0c41b13c4d791/checks) |
| Commit الإصدار النهائي | `bbf172a90d86f318fa6ee56c45c0c41b13c4d791` (الوسم `v1.0.0`) |
| أدلة التحدي الختامي | [`docs/evidence/challenge.md`](docs/evidence/challenge.md) |

---

## 1. المشكلة والمستخدمون

شركة توصيل افتراضية يراجع فريق عملياتها البلاغات **بترتيب وصولها**. فقد ينتظر بلاغ متأخر أيامًا وتعثّر فيه التسليم أكثر من مرة خلف بلاغ أقل إلحاحًا يتوفر له بديل للتسليم، وقد يختلف قرار التصعيد من مناوبة لأخرى.

| المستخدم | كيف يستفيد |
|---|---|
| **موظف العمليات** | يرى أولوية البلاغ ويبدأ بالأهم، و**القرار النهائي له**: الخدمة توصي ولا تقرر |
| **مشرف المناوبة** | يضبط حد الفرز `PRIORITY_THRESHOLD` (مثلًا 0.50 في مناوبة التدخل المبكر)، ويرى الحد المطبَّق فعلًا في `threshold_used` |
| **فريق التكامل / المراجع الفني** | يستدعي الواجهة، ويفهم أخطاء 422 و503، ويعيد تشغيل الإصدار نفسه |

### كيف تساعد التوصية في ترتيب العمل؟
تعطي كل بلاغ درجة `score` من 0 إلى 1 بقاعدة واحدة ثابتة، ثم تقارنها بحد معلن. فيُرتَّب العمل بحسب الإلحاح بدل ترتيب الوصول، ويُطبَّق المعيار نفسه في كل المناوبات.

### ماذا لو صُنّف بلاغ عاجل على أنه عادي؟ (False Negative)
ينتظر العميل أطول، وقد تتكرر محاولات توصيل فاشلة مكلفة أو تُلغى الشحنة، ويثق الموظف بالتوصية فلا يلتفت للحالة. لذلك يبقى القرار للموظف، وتُوثَّق حدود النموذج أدناه.

### ماذا لو أُرسل عدد كبير من البلاغات إلى المسار العاجل؟ (False Positives)
يزدحم المسار المبكر فتضيع الحالات الحرجة فعلًا بين حالات عادية، ويتعب الفريق ويفقد ثقته بالتوصيات (alert fatigue). خفض الحد يلتقط حالات عاجلة أكثر مقابل إنذارات خاطئة أكثر، ولهذا الحد إعداد تشغيلي يقرره المشرف بحسب طاقة الفريق.

### خارج النطاق
لا تطبيق جوال، ولا لوحة تحكم، ولا قاعدة بيانات، ولا ربط بشركة حقيقية، ولا مفاتيح API أو خدمات مدفوعة أو GPU.

---

## 2. المعمارية وتدفق الطلب

```mermaid
flowchart LR
    A[Reporting system] -->|POST /v1/predict| B[api.py route]
    B --> C{schemas.py<br/>Pydantic validation}
    C -->|invalid| E1[422]
    C -->|valid| D{model loaded?}
    D -->|no| E2[503 - no default priority]
    D -->|yes| F[predictor.py<br/>predict_proba -> score]
    F --> G{decision.py<br/>score >= threshold?}
    S[(config.py<br/>PRIORITY_THRESHOLD<br/>from environment)] -->|read once at startup| G
    G -->|yes| H[high]
    G -->|no| N[normal]
    H --> R[200: priority, score,<br/>model_version, threshold_used]
    N --> R
```

**أين تُقرأ الإعدادات؟** في `app/config.py` مرة واحدة عند بدء التشغيل (`lifespan` في `app/main.py`)، وتُحفظ في `app.state.settings`. لذلك تغيير الحد يتطلب **إعادة إنشاء** الحاوية، لا إعادة بنائها.

### فصل المسؤوليات (`app/`)
| الملف | المسؤولية |
|---|---|
| `main.py` | إنشاء التطبيق، وقراءة الإعدادات وتحميل النموذج عند البدء |
| `api.py` | المسارات `/health` و`/ready` و`/v1/predict` |
| `schemas.py` | عقد الطلب والاستجابة (Pydantic، الوضع الصارم) |
| `config.py` | قراءة `PRIORITY_THRESHOLD` و`MODEL_PATH` والتحقق منهما |
| `model_loader.py` | تحميل حزمة النموذج والتحقق منها |
| `predictor.py` | تحويل المدخلات إلى `score` |
| `decision.py` | قاعدة القرار: `score >= threshold` ← `high` (لا يعرف شيئًا عن FastAPI أو النموذج) |

### هيكل المستودع
~~~text
istidrak-sultan/
├── app/                      # خدمة FastAPI (يفحصها mypy)
├── data/istidrak_reports.csv # البيانات الاصطناعية
├── models/                   # istidrak_model.joblib + metrics.json
├── scripts/                  # generate_data.py, train_model.py, challenge.sh
├── tests/                    # pytest: unit, integration, model behaviour
├── docs/                     # data_card.md, model_card.md, evaluation.md, evidence/
├── .github/workflows/        # ci.yml, docker-smoke.yml, challenge.yml
├── Dockerfile · compose.yaml · .dockerignore
├── requirements.txt · requirements-dev.txt · pyproject.toml · .env.example
└── README.md
~~~

### التقنيات
Python 3.13 · FastAPI · Pydantic · Uvicorn · scikit-learn 1.6.1 (Logistic Regression) · pandas · joblib · pytest · Ruff · mypy · Docker / Docker Compose · GitHub Actions. الإصدارات مثبّتة في `requirements.txt` و`requirements-dev.txt`.

---

## 3. البيانات

بيانات **اصطناعية** يولّدها `scripts/generate_data.py` (seed = 42، 1000 صف). لا أسماء ولا هواتف ولا عناوين ولا أرقام شحنات حقيقية، وكل المدخلات معروفة **وقت الفرز**.

| الحقل | النطاق |
|---|---|
| `delay_hours` | 0 إلى 168، ويقبل الكسور |
| `failed_delivery_attempts` | عدد صحيح من 0 إلى 10 |
| `alternative_available` | `true` / `false` |
| `priority_label` | `normal` / `high`، للتدريب فقط، ولا يُرسل إلى واجهة التنبؤ |

**طريقة التسمية:**
~~~text
urgency_points = delay_hours / 24 + 1.5 * failed_delivery_attempts - 2.0 * alternative_available
priority_label = "high" if urgency_points >= 6.0 else "normal"
~~~
ثم تُقلب 5% من التسميات عشوائيًا لمحاكاة اختلاف قرارات التصعيد بين المناوبات.

**توزيع الفئات:** normal = **559** (55.9%) · high = **441** (44.1%).
**إعادة الإنتاج:** `python scripts/generate_data.py` يعيد الملف نفسه حرفيًا (SHA-256 يبدأ بـ `824e8170c617`). التفاصيل في [`docs/data_card.md`](docs/data_card.md).

---

## 4. النموذج والتقييم

`StandardScaler` + `LogisticRegression` داخل `Pipeline`. التدريب: `python scripts/train_model.py`.

1. قراءة البيانات والتحقق منها (`validate_dataset`).
2. التقسيم **قبل** التدريب: 750 للتدريب و250 للتقييم (`stratify`، `random_state=42`).
3. الـ Scaler داخل الـ Pipeline يتعلم من بيانات التدريب فقط (منع التسرب).
4. `score` = عمود الفئة `high` من `predict_proba`، ويُحدد موقعه من `model.classes_` لا افتراضًا.
5. الحفظ كحزمة فيها النموذج، والإصدار `istidrak-lr-1.0.0`، وترتيب المدخلات، وبصمة البيانات.

| الحد | Accuracy | Precision | Recall | F1 | TN | FP | FN | TP |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.50 | 0.916 | 0.941 | 0.864 | 0.901 | 134 | 6 | 15 | 95 |
| 0.70 | 0.824 | 0.923 | 0.655 | 0.766 | 134 | 6 | 38 | 72 |

**مصفوفة الالتباس عند الحد الافتراضي 0.70** (الصفوف: الفعلي، والأعمدة: المتوقَّع):

| | normal | high |
|---|---:|---:|
| **normal** | 134 | 6 |
| **high** | 38 | 72 |

**القراءة:** رفع الحد من 0.50 إلى 0.70 جعل 23 بلاغًا عاجلًا إضافيًا يُصنَّف `normal`، بينما بقيت الإنذارات الخاطئة 6. اختيار الحد قرار تشغيلي، ولذلك هو إعداد لا رقم في الكود.

**حالة خطأ:** (109.6 ساعة، 3 محاولات، بديل متاح) تسميتها `high`، ودرجتها **0.6411** فصُنّفت `normal` عند 0.70. وجود البديل خفّض الدرجة رغم التأخير الطويل والمحاولات الثلاث، فهي حالة حدّية بين الحدين. التحليل الكامل في [`docs/model_card.md`](docs/model_card.md).

### حدود النموذج والمخاطر
- لا توجد نسبة دقة مطلوبة، والنتائج على بيانات اصطناعية **لا تثبت** الأداء على بلاغات حقيقية: النموذج يتعلم قاعدة صمّمناها.
- ثلاثة مدخلات فقط، فلا يعرف النموذج نوع الشحنة أو حساسيتها أو ظروف العميل.
- الحالات الحدّية (درجة قريبة من الحد) هي الأكثر عرضة للخطأ.
- ملف النموذج يُحمَّل بـ joblib (pickle)، فلا يُحمَّل إلا ملف بنيناه بأنفسنا.

---

## 5. واجهة API

| المسار | الحالات |
|---|---|
| `GET /health` | **200** ما دامت الواجهة تعمل، حتى بلا نموذج |
| `GET /ready` | **200** إذا كان النموذج جاهزًا، و**503** إذا لم يكن |
| `POST /v1/predict` | **200** للطلب الصحيح مع نموذج جاهز، و**422** للمدخل غير الصالح، و**503** لطلب صحيح بلا نموذج (دون أي تصنيف افتراضي) |

**طلب صحيح:**
~~~json
{"delay_hours": 109.6, "failed_delivery_attempts": 3, "alternative_available": true}
~~~
**الاستجابة (200):**
~~~json
{"priority": "normal", "score": 0.6410651615243429, "model_version": "istidrak-lr-1.0.0", "threshold_used": 0.7}
~~~

**أمثلة تُرفض بـ 422:** `failed_delivery_attempts: 2.5` (كسري)، و`delay_hours: -5` أو `200`، و`failed_delivery_attempts: 11`، و`alternative_available: "yes"`، و`delay_hours: "10"` (نص)، وإرسال `priority_label`، وحقل ناقص.

**بلا نموذج (503):**
~~~json
{"detail": "Model is not loaded; the service cannot score requests."}
~~~

Swagger UI متاح على `/docs` عند تشغيل الخدمة.

---

## 6. الإعدادات

| المتغير | الافتراضي | الوصف |
|---|---|---|
| `PRIORITY_THRESHOLD` | `0.70` | `score >= threshold` يعني `high`. يجب أن يكون رقمًا بين 0 و1 |
| `MODEL_PATH` | `models/istidrak_model.joblib` (وفي الصورة `/app/models/istidrak_model.joblib`) | مسار النموذج |

انظر [`.env.example`](.env.example). القيمة غير الرقمية أو خارج [0, 1] (مثل `1.20`) **توقف التشغيل** برسالة `ConfigError` واضحة، ولا رجوع صامت إلى 0.70.

---

## 7. التشغيل

### بايثون (Colab أو Linux أو Windows)
~~~bash
python -m pip install -r requirements-dev.txt
python scripts/generate_data.py      # اختياري: يعيد توليد البيانات نفسها
python scripts/train_model.py        # اختياري: النموذج المدرَّب موجود في models/
uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

**الاختبار من الطرفية (Linux / Colab):**
~~~bash
curl -s http://127.0.0.1:8000/health
curl -s http://127.0.0.1:8000/ready
curl -s -X POST http://127.0.0.1:8000/v1/predict -H "Content-Type: application/json" \
  -d '{"delay_hours": 109.6, "failed_delivery_attempts": 3, "alternative_available": true}'
~~~

**من PowerShell (Windows):**
~~~powershell
Invoke-RestMethod -Uri http://localhost:8000/health
Invoke-RestMethod -Uri http://localhost:8000/v1/predict -Method Post -ContentType "application/json" `
  -Body '{"delay_hours": 109.6, "failed_delivery_attempts": 3, "alternative_available": true}'
~~~

### Docker Compose
الصورة تضم الكود والنموذج المدرَّب فقط (`/app/models/istidrak_model.joblib`)، ولا تحتوي `data/` أو `scripts/`، فلا تدريب عند البدء. فحص الجاهزية في `compose.yaml` يستدعي `/ready`.
~~~bash
docker compose build
docker compose up -d --wait                 # ينتظر healthcheck /ready
docker compose logs                         # Istidrak ready | model_version=... | priority_threshold=0.7
docker image inspect istidrak:local --format '{{.Id}}'
docker compose down
~~~
تغيير الحد **دون إعادة بناء**:
~~~bash
PRIORITY_THRESHOLD=0.50 docker compose up -d --no-build --force-recreate --wait
~~~
(في PowerShell: `$env:PRIORITY_THRESHOLD = "0.50"` ثم الأمر نفسه دون البادئة.) **لا تستخدم `docker compose restart`**، فهو يبقي الإعداد القديم.

> بُني هذا المشروع وشُغّل دون Docker محلي: كل تشغيلات Docker موثّقة في GitHub Actions (القسم 9).

---

## 8. الاختبارات والجودة

~~~bash
ruff check .            # فحص الكود
ruff format --check .   # التنسيق
mypy                    # الأنواع في app/ (strict)
pytest -v               # 49 اختبارًا
~~~

| النوع | الملف | يتحقق من |
|---|---|---|
| Unit | `tests/test_decision.py` | قاعدة القرار: 0.60/0.70 ← normal، و0.60/0.50 ← high، و0.70/0.70 ← high، والأطراف |
| Unit | `tests/test_config.py` | الافتراضي 0.70، ورفض 1.20 برسالة واضحة، ورفض غير الرقمي والسالب، وإيقاف البدء |
| Integration | `tests/test_api.py` | العقد، و422 لكل مدخل غير صالح، و`/health` 200 و`/ready` 503 و`/predict` 503 بلا نموذج |
| Model behaviour | `tests/test_model_behavior.py` | النموذج الحقيقي على مدخلات ثابتة: درجات محددة، وحتمية، واتجاه منطقي، وتغيّر الأولوية مع الحد |

تأكدنا أن الاختبارات حقيقية: تغيير `>=` إلى `>` في `decision.py` أفشل 3 اختبارات.

---

## 9. CI/CD والمراجعة

`.github/workflows/ci.yml` يعمل عند فتح Pull Request أو تحديثه، وعند الدفع إلى `main`:

1. **quality-and-tests:** ‏Ruff check، وRuff format --check، وmypy، وpytest. أي فشل يوقف ما بعده.
2. **build-image:** يبني الصورة **مرة واحدة**، ثم `docker save`، ثم يرفع الأرشيف كـ **Actions artifact**.
3. **verify-release:** على جهاز جديد: تنزيل الأرشيف، ثم `docker load`، ثم **مقارنة Image ID**، ثم تشغيل **الصورة نفسها** بـ Compose (`--no-build --pull never`)، ثم `/ready`، ثم `POST /v1/predict` = 200، ثم مدخل غير صالح = 422، ثم التحقق من `model_version`. النتائج تُكتب في Job Summary.

**المراجعة:** [PR #1](https://github.com/Sultan-Ayed/istidrak-sultan/pull/1) فيه مراجعة ذاتية موثقة على `ci.yml` السطر 139 (التحقق من المسار السعيد فقط)، وعولجت في الـ commit `12cacc6` بإضافة فحص 422 وإصدار النموذج على الصورة المُصدَرة، ثم أُغلقت بعد نجاح الفحوص ودُمج الـ PR.

| الدليل | الرابط / القيمة |
|---|---|
| Docker Compose smoke test (`9d98a78`) | [run 49371349804](https://github.com/Sultan-Ayed/istidrak-sultan/actions/runs/49371349804): Healthy، و`/predict` 200 |
| CI and release على الـ PR (`12cacc6`) | Image ID (built) = (loaded and run) = `sha256:b43f134eac51…` |
| CI and release على `main` بعد الدمج (`28b1c3a`) | Image ID (built) = (loaded and run) = `sha256:ffb6ad781da8…` |
| **الإصدار النهائي** | [CI and release - checks of the release commit](https://github.com/Sultan-Ayed/istidrak-sultan/commit/bbf172a90d86f318fa6ee56c45c0c41b13c4d791/checks) على `bbf172a90d86f318fa6ee56c45c0c41b13c4d791` |

---

## 10. التحدي الختامي | لماذا لم تتغيّر الأولوية؟

الصورة نفسها بُنيت **مرة واحدة**، وشُغّلت بحدّين بإعادة إنشاء الحاوية فقط ([run 49382886401](https://github.com/Sultan-Ayed/istidrak-sultan/actions/runs/49382886401)، `scripts/challenge.sh`):

| Threshold Setting | Score | Threshold Used | Priority | Image ID |
|---|---|---|---|---|
| 0.70 | 0.6410651615243429 | 0.7 | normal | `sha256:c279701343eb5d6dc1f1992c45104d9d306d6da54add8a4a66b4f6576aadfc0d` |
| 0.50 | 0.6410651615243429 | 0.5 | high | `sha256:c279701343eb5d6dc1f1992c45104d9d306d6da54add8a4a66b4f6576aadfc0d` |

**التشخيص باختصار:** `threshold_used` في الاستجابة هو الدليل على الحد المطبَّق فعلًا.
- بعد `docker compose restart` فقط: `/health` = 200 لكن `threshold_used` = 0.7، أي أن **الإعداد لم يصل**، لأن متغيرات البيئة تُثبَّت عند إنشاء الحاوية.
- بعد `--force-recreate`: `threshold_used` = 0.5. طلب منخفض الخطورة (score 0.0014) بقي `normal`، أي أن **الإعداد وصل لكن الدرجة لم تعبر الحد**.
- `/health` يرجع 200 لأنه يفحص حياة العملية فقط، ولا يقرأ الإعدادات.
- `PRIORITY_THRESHOLD=1.20`: الحاوية توقفت (exit code 3) برسالة `ConfigError ... got '1.20'`.

الأدلة الكاملة وفقرة التشخيص: [`docs/evidence/challenge.md`](docs/evidence/challenge.md). لإعادة التشغيل: Actions ← *Final challenge (two thresholds, same image)* ← **Run workflow**.

---

## 11. المصادر والأصالة

- دليل المشروع: «استدراك | فرز بلاغات تعثّر التوصيل»، دورة ممارسات هندسة البرمجيات لأنظمة الذكاء الاصطناعي، إعداد المدربة ميعاد المري.
- التوثيق الرسمي: FastAPI (Testing)، وPydantic، وscikit-learn، وDocker و Docker Compose (environment variables, healthcheck)، وGitHub Actions (workflow artifacts)، و`docker save` / `docker load`.
- البيانات اصطناعية بالكامل ومولَّدة داخل المستودع، ولا مصدر خارجي لها.
- **المساعدة من أدوات الذكاء الاصطناعي:** استُخدم Claude (Anthropic) مدرّبًا خلال التنفيذ: شرح المفاهيم، واقترح هيكل المشروع ومسودات الكود والاختبارات وملفات CI، وساعد في تشخيص الأخطاء. نفّذتُ كل خطوة بنفسي في Colab وGitHub، وتحققت من مخرجاتها، وكل النتائج والمعرّفات في هذا الملف منسوخة من تشغيلات فعلية.
- المشروع تنفيذ مستقل لمشكلة «استدراك»، وليس نسخة من معامل «أولوية».
