# رفرنس اسکیل‌ها

برای خوندن خودته. همه‌ی اسکیل‌هایی که توی ریویو استفاده می‌شن، و اینکه جداگانه چطور صداشون بزنی.

## چطور یه اسکیل رو صدا بزنم

| ابزار | روش |
|---|---|
| Claude Code | `/اسم` برای اسکیل معمولی، `/پلاگین:اسم` برای اسکیل پلاگینی. یا با جمله: «با ios-swift-style این فایل رو ریویو کن» |
| Antigravity و `agy` | با اسم توی جمله: «با اسکیل uikit-expert این سلول رو بررسی کن» |

بیشتر اسکیل‌ها خودشون هم از روی موضوع کار باز می‌شن. صدا زدن دستی وقتی به درد می‌خوره که مطمئن باشی می‌خوای استفاده بشه.

## اسکیل‌های خودت

### ios-swift-review

ریویوی MR بقیه با لحن خودت، و ریویوی برنچ خودت قبل از مرج. جزئیات توی [guide.fa.md](guide.fa.md).

- Claude: `/ios-swift-review !123`
- agy: «با اسکیل ios-swift-review ریویو کن !123»
- مخزن: <https://github.com/saeidha/ios-swift-review-skill>

### ios-swift-style

کد استایل خودت: ترتیب MARK، تزریق وابستگی، static، concurrency، چیدمان UIKit، شناسه‌ی Maestro. اسکیل ریویو همیشه می‌خوندش.

- Claude: `/ios-swift-style`
- agy: «با ios-swift-style این فایل رو ریویو کن»
- مثال: «این ViewController رو طبق ios-swift-style مرتب کن»
- مخزن: <https://github.com/saeidha/ios-swift-style-skill>

## اسکیل‌های کمکی ریویو

فقط وقتی diff به موضوعشون ربط داشته باشه باز می‌شن.

| اسکیل | کی به درد می‌خوره | صدا زدن توی Claude | مثال |
|---|---|---|---|
| [swift-concurrency](https://github.com/AvdLee/Swift-Concurrency-Agent-Skill) (AvdLee) | `Task`، actor، `@MainActor`، data race | `/swift-concurrency:swift-concurrency` | «این کد data race داره؟» |
| [swift-testing-expert](https://github.com/AvdLee/Swift-Testing-Agent-Skill) (AvdLee) | تست‌های Swift Testing | `/swift-testing-expert:swift-testing-expert` | «برای این ریپازیتوری تست بنویس» |
| [swiftui-expert-skill](https://github.com/AvdLee/SwiftUI-Agent-Skill) (AvdLee) | فایل‌های SwiftUI، کارایی view | `/swiftui-expert:swiftui-expert-skill` | «چرا این view زیاد رندر می‌شه؟» |
| [uikit-expert](https://github.com/ivan-magda/uikit-expert-skill) (ivan-magda) | lifecycle، Auto Layout، reuse سلول، نشت حافظه | `/uikit-expert:uikit-expert` | «این سلول موقع reuse مشکل داره؟» |
| [swift-security-expert](https://github.com/ivan-magda/swift-security-skill) (ivan-magda) | Keychain، توکن، biometric، رمزنگاری | `/swift-security-expert:swift-security-expert` | «ذخیره‌ی این توکن امنه؟» |
| [swift-api-design-guidelines-skill](https://github.com/Erikote04/Swift-API-Design-Guidelines-Agent-Skill) (Erikote04) | اسم تابع، label پارامتر، امضای public | `/swift-api-design-guidelines:swift-api-design-guidelines-skill` | «اسم این متدها طبق راهنمای اپله؟» |
| [code-review](https://github.com/mattpocock/skills) (mattpocock) | پاس دوم عمومی، فقط وقتی بخوای | `/mattpocock-skills:code-review` | «تغییرات این برنچ رو از develop ریویو کن» |

## ابزارهای فهمیدن کد

| اسکیل | کی به درد می‌خوره | صدا زدن توی Claude | مثال |
|---|---|---|---|
| [graphify](https://github.com/Graphify-Labs/graphify) (Graphify-Labs) | پیدا کردن caller ها و وابستگی‌ها | `/graphify` | `graphify explain "AuthCoordinator"` |
| [archify](https://github.com/tt-a1i/archify) (tt-a1i) | دیاگرام با توضیح هر گره | `/archify` | «دیاگرام !123 رو بکش» |

گراف `graphify` رو خودت می‌سازی (`/graphify .` توی ریپوی اپ). ریویو گرافی نمی‌سازه و فقط اگه باشه ازش سرنخ می‌گیره.

توی ریویو فقط دانش این‌ها استفاده می‌شه. برچسب شدت، قالب گزارش و لحنشون وارد کامنت‌ها نمی‌شه.

## اسکیل‌های دیگه‌ی روی سیستمت که ریویو استفاده نمی‌کنه

| اسکیل | کارش | چرا توی ریویو نیست |
|---|---|---|
| `mr-prep` | آماده‌سازی برنچ خودت: سناریوی تست و توضیح MR | برای نویسنده‌ی MR است |
| `merge-request` | باز کردن MR | برای نویسنده‌ی MR است |
| `caveman-review` | کامنت ریویوی فشرده | لحنش با تو فرق داره |

## نصب و به‌روزرسانی

`./install.sh` از ریپوی `ios-swift-review-skill` همه‌ی این‌ها رو نصب یا به‌روز می‌کنه. توی Claude Code پلاگین‌ها با `claude plugin update <اسم>` هم به‌روز می‌شن.
