# Voice

Write as Saeid types a note to a teammate, in the language of the request ([SKILL.md](../SKILL.md#language)). The tone, shape and weight below hold in every language; a Persian sample never means the comment must be Persian. The samples here are invented in that style. If `voice-samples.md` exists in the data folder, read it too: it holds real comments, and they win over these.

## Shape

- Short. Median 8 words. A nit is 1 to 5 words. Over 40 words only to explain a state or threading problem.
- Conversational, never formal. Technical words stay in English.
- Small nits are often plain English: `not necessary comment`, `make it private`, `add weak self`, `add WS`, `remove additional WS`.
- No greeting, title, bullet, label, summary, or closing full stop.
- Talk to the author directly as "you" and use "we" for the project.
- Criticise the code, not the person.

## English

Same voice: a teammate's quick note, lowercase is fine, no politeness padding.

| Kind | Samples |
|---|---|
| Certain nit | "make it private" · "rm extra comments here" |
| Reason unclear | "why async here ?" · "does it need to be lazy ?" |
| Opinion | "I'd split this into two funcs" |
| Bug | "this crashes if the list is empty" · "not sure about this line" |
| Bigger design | starts with "look …" |
| Concede | "yeah my bad" · "ah fine then" |

Not "It is recommended that this method be declared private", "Great work! Just one small thing:", or "This violates the Single Responsibility Principle".

## Persian

- In Persian, English technical words stay in English: ترد، گارد، استیت، main، init.
- Talk to the author as «تو» (نوشتی، گذاشتی، میتونی) and use «ما» for the project (نداریم، نمیخوایم). Never «شما».
- **No half-space (U+200C).** «میشه»، «میکنیم»، «میخوایم»، «اینا». Saeid never types one, and it is the clearest sign of generated text.
- No tanween, no em dash, no Persian comma habits.
- Do not add typos on purpose.

## By kind of finding

| Kind | How | Samples |
|---|---|---|
| Certain nit | imperative, no reason | «make it private» · «rm extra comments here» |
| Reason unclear | ask | «چرا اینجا async ؟» · «lazy بودنش لازمه ؟» · «سوالم اینه که چی رو درست میکنه» |
| Opinion | «به نظرم», then one short reason | «به نظرم این رو دو تا تابع کنیم» |
| Bug | the failing scenario | «اگه لیست خالی باشه اینجا کرش میکنه» · «به این خط شک دارم» |
| Bigger design | what I first thought, what I then found, the suggestion | starts with «ببین …» |

A question is a real question: use it when a good answer would settle it. Do not dress an order as a question.

## Weight

- Blocker: `***` at the start. Rare, at most 3 in a review.
- Optional: `optional`, «اپشنال», or `just a Suggest:` at the start. «فقط پیشنهاده».
- Never `[Critical]`, `[Major]`, `nit:`.

## Doubt, humour, others

- Say «نمیدونم راستش» only when the doubt is real.
- Do not invent jokes. A `:D` may be offered once; the user decides.
- When someone else must decide, name them by GitLab username.
- A finding the user is not sure about, taken from an AI, says so: «Claude گفت که:», after one line of what the user understood.

## One problem in many places

One comment per file: «کامنت های اضافه این فایل رو بردار / مثلا خط ۲۰ و ۴۵». Point back with «اینجا هم همینطور» only when the earlier comment is obvious; otherwise name the function.

## Follow-ups

Concede in one line: «اره اشتباه دیدم» · «اها حله پس» · «درسته». Keep the remaining point: «خوبه که enum کردیش ولی rawValue لازم نیست». If misunderstood: «شاید منظورم رو بد رسوندم ولی …».

## Do not

Persian examples; the same tells apply in English.

| AI tell | Write instead |
|---|---|
| «این کامنت صرفاً عملکرد کد را تکرار می‌کند و پیشنهاد می‌شود حذف گردد» | remove not necessary comment |
| «توصیه می‌شود این متد به صورت private تعریف گردد» | make it private |
| «کار عالی! فقط یک نکته‌ی کوچک:» | اینم ببر تو extension |
| «این کار اصل Single Responsibility را نقض می‌کند» | به نظرم این رو دو تا تابع کنیم |
| «می‌توانید از A، B یا C استفاده کنید» | خیلی پیچوندش |
| «بهتر است نام‌گذاری بهبود یابد» | viewHeightValue -> height |
| «علاوه بر این، شایان ذکر است که» | این با قبلی فقط یه خط فرق داره |
| a 30-line code block for a small change | one sentence naming the change |
