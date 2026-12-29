# Example: checking a supplier (synthetic)

[العربية أدناه](#مثال-فحص-مورد-بيانات-مختلقة)

A buyer in an Arabic-speaking country is about to order kitchen cabinets from a Turkish factory.
The supplier agrees in writing to a check and hands over three things. Everything here is invented:
the companies, the people, the tax numbers, the orders and the invoices.

| File | What it plays |
|---|---|
| `data/supplier-statement.txt` | The supplier's statement, in Turkish: delivery in 15 days at most, no customer above 25% of sales, 200 cabinets a month |
| `data/orders.csv` | Its order list: 8 orders with the dates of each step |
| `data/invoices/*.xml` | 5 Turkish e-invoices (UBL-TR) |

```bash
REB=../../.venv/bin/reb ./run.sh     # or just ./run.sh if `reb` is on PATH
```

The run writes [`report.ar.md`](report.ar.md) and [`report.en.md`](report.en.md). They show:

- **Two gaps between what is said and what the records show.** The statement says 15 days at most; the
  median in the order list is 24. The statement says no customer is above 25%; one customer makes up 82%
  of these invoices.
- **How strong each side is.** The statement is one side's word (grade D). The order list and the invoices
  were handed over by the supplier, so they stop at C. Each invoice would reach A only after its number is
  checked with the Turkish tax authority.
- **What is still unknown.** Thirteen of the fourteen questions in the `dd-evidence` checklist have no
  evidence at all, among them who owns the company and whether it has debts. Three have a next step.
- **Names and phones are replaced** when a file is read. Look for the sales manager with
  `reb -w engagement/en read src_635cd96168df`.

What it does **not** show: that the supplier is dishonest. Five invoices can be a poor sample, and the
supplier chose them. The next step is a question, not a verdict: ask for twelve months of invoices, opened
live on the supplier's screen.

Mode `engaged` is for an organization that agreed in writing. Without that, use `public`, which
accepts public sources only. See [docs/LEGAL.md](../../docs/LEGAL.md).

<div dir="rtl">

# مثال: فحص مورد (بيانات مُختلقة)

مشترٍ في بلد عربي على وشك أن يطلب خزائن مطابخ من مصنع تركي. وافق المورد كتابةً على الفحص وسلّم ثلاثة أشياء.
كل ما هنا مُختلق: الشركات والأشخاص والأرقام الضريبية والطلبات والفواتير.

| الملف | ما يمثله |
|---|---|
| `data/supplier-statement.txt` | بيان المورد بالتركية: التسليم خلال 15 يوماً على الأكثر، ولا عميل يتجاوز 25% من المبيعات، و200 خزانة شهرياً |
| `data/orders.csv` | قائمة طلباته: 8 طلبات بتاريخ كل خطوة |
| `data/invoices/*.xml` | 5 فواتير إلكترونية تركية (UBL-TR) |

```bash
./run.sh
```

يكتب التشغيل [`report.ar.md`](report.ar.md) و[`report.en.md`](report.en.md)، وفيهما:

- **فجوتان بين المُعلَن والفعلي.** يقول البيان 15 يوماً على الأكثر، بينما الوسيط في قائمة الطلبات 24 يوماً. ويقول البيان إن حصة أي عميل لا تتجاوز 25%، بينما عميل واحد يمثل 82% من هذه الفواتير.
- **قوة كل طرف.** البيان كلام طرف واحد (درجة D). وقائمة الطلبات والفواتير سلّمها المورد نفسه، فلا تتجاوز C. ولا تبلغ الفاتورة A إلا بعد التحقق من رقمها لدى إدارة الضرائب التركية.
- **ما بقي مجهولاً.** ثلاثة عشر سؤالاً من أربعة عشر في قائمة `dd-evidence` بلا أي دليل، منها من يملك الشركة وهل عليها ديون. ولثلاثة منها خطوة تالية.
- **الأسماء والهواتف تُستبدل** عند قراءة الملف. ابحث عن مدير المبيعات بالأمر `reb -w engagement/ar read src_635cd96168df`.

ما **لا** يثبته المثال: أن المورد غير أمين. خمس فواتير قد تكون عيّنة ضعيفة، والمورد هو من اختارها.
الخطوة التالية سؤال لا حكم: اطلب فواتير اثني عشر شهراً تُفتح أمامك مباشرة على شاشة المورد.

وضع `engaged` لمنشأة وافقت كتابةً. ومن دون ذلك استخدم `public` الذي لا يقبل إلا المصادر العامة. راجع [docs/LEGAL.md](../../docs/LEGAL.md) (بالإنجليزية).

</div>
