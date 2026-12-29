"""Pseudonymization: replace personal identifiers and names with stable tokens before
anything is stored.

Two parts:
- identifiers with a recognizable shape (e-mail, IBAN, phone, national id);
- person names, found with a list of common given names, titles, and names supplied by
  the user or by a chat export. This part is a heuristic and misses names.

When a bare 10 or 11 digit number could be an id or a phone, it is replaced: privacy wins.
Amounts with a currency or decimals, dates, UUIDs and document codes (INV-…) are left
alone, and `keep` lists numbers whose column or field says what they are (order no, amount).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Iterable

TOKEN_RE = re.compile(r"\[[A-Z_]{2,20}-[0-9a-f]{6}\]")

# ------------------------------------------------------------ identifiers

# Identifiers are matched on a "view" of the text: same length, but with Arabic digits,
# exotic spaces, invisible direction marks and dashes replaced by their plain forms.
_VIEW = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹０１２３４５６７８９＋٫٬"
    "\u00a0\u202f\u2007\u2009\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
    "\u2010\u2011\u2012\u2013\u2212",
    "0123456789" * 3 + "+.," + " " * 15 + "-" * 5,
)
_MASK = "\x00"

_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,8}")

IBAN_LENGTHS = {
    "TR": 26, "SA": 24, "AE": 23, "EG": 29, "SD": 18, "QA": 29, "KW": 30, "BH": 22, "OM": 23, "JO": 30,
    "LB": 28, "IQ": 23, "PS": 29, "LY": 25, "TN": 24, "MR": 27, "DJ": 27, "PK": 24, "AZ": 28, "GE": 22,
    "KZ": 20, "AT": 20, "BE": 16, "BG": 22, "CH": 21, "CY": 28, "CZ": 24, "DE": 22, "DK": 18, "EE": 20,
    "ES": 24, "FI": 18, "FR": 27, "GB": 22, "GR": 27, "HR": 21, "HU": 28, "IE": 22, "IS": 26, "IT": 27,
    "LI": 21, "LT": 20, "LU": 20, "LV": 21, "MC": 27, "MD": 24, "ME": 22, "MK": 19, "MT": 31, "NL": 18,
    "NO": 15, "PL": 28, "PT": 25, "RO": 24, "RS": 22, "RU": 33, "SE": 24, "SI": 19, "SK": 24, "SM": 27,
    "UA": 29, "XK": 20, "AL": 28, "AD": 24, "BA": 20, "BY": 28, "FO": 18, "GI": 23, "GL": 18, "VA": 22,
}
_IBAN = re.compile(
    r"(?<![0-9A-Za-z])(?:"
    + "|".join(rf"(?i:{cc})[ -]?\d{{2}}(?:[ -]?[0-9A-Za-z]){{{n - 4}}}" for cc, n in IBAN_LENGTHS.items())
    # a mistyped length is still an account number in the countries REB is mostly used for
    + r"|(?i:TR|SA|AE|EG|SD)\d{2}(?:[ -]?\d){12,25})(?![0-9A-Za-z])"
)

# Numbers that look like identifiers and are not.
_NOT_PERSONAL = re.compile("|".join([
    r"(?<![0-9A-Za-z])[0-9A-Fa-f]{8}-(?:[0-9A-Fa-f]{4}-){3}[0-9A-Fa-f]{12}(?![0-9A-Za-z])",  # UUID
    r"(?<![0-9A-Za-z])(?=\d{0,64}[a-f])[0-9a-f]{16,64}(?![0-9A-Za-z])",  # hash
    r"(?<!\d)(?:19|20)\d\d(?P<s1>[./-])\d{1,2}(?P=s1)\d{1,2}(?!\d)",  # 2026-10-16
    r"(?<!\d)(?<!\d[./-])(?:0?[1-9]|[12]\d|3[01])(?P<s2>[./-])(?:0?[1-9]|[12]\d|3[01])(?P=s2)(?:\d{4}|\d{2})"
    r"(?!\d)(?![./-]\d)",  # 16.10.2026
    r"(?<!\d)(?:19|20)\d\d(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])(?:[01]\d|2[0-3])[0-5]\d[0-5]\d(?!\d)",
    # document codes: INV-1023456789, ORD-2026-0001234567
    r"(?<![0-9A-Za-z])(?!(?:TEL|GSM|CEP|FAX|MOB|WA|TC|TCKN|ID|NO)[-_/])[A-Z]{1,6}[-_/](?:\d{2,4}[-_/])?"
    r"\d{3,16}(?![0-9A-Za-z])",
]))

_START = r"(?<![0-9A-Za-z_#+])(?<!\d[./:-])"
_INTERNATIONAL = re.compile(
    _START + r"(?:\+ ?|00)([1-9]\d{0,14}(?:[ ().-]{1,3}\d{1,14})?(?:[ ().-]{1,3}\d{2,14}){0,5})"
)
_NATIONAL = re.compile(_START + r"(?:0[1-9]\d{8,9}|0[2-9]\d{7})(?!\d)")
_NATIONAL_GROUPED = re.compile(
    _START + r"(\(?0[1-9]\d{0,3}\)?(?:[ .-]{1,2}|(?<=\)))\d{2,8}(?:[ .-]{1,2}\d{2,8}){0,4})"
)
_MOBILE_BRACKETED = re.compile(_START + r"0 ?\(?5\d{2}\)? ?\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)")
_COUNTRY_WITHOUT_PLUS = re.compile(
    _START + r"(?:90[2-5]\d{9}|966[15]\d{8}|9715\d{8}|249[19]\d{8}|201[0125]\d{8}"
    r"|90[ -]5\d{2}[ -]\d{3}[ -]\d{2}[ -]\d{2}|(?:966|971|249)[ -][159]\d[ -]\d{3}[ -]\d{4})(?!\d)"
)
_MOBILE_GROUPED = re.compile(_START + r"\(?5\d{2}\)?[ -]\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)")
_EMIRATES_ID = re.compile(_START + r"784[ -]?\d{4}[ -]?\d{7}[ -]?\d(?!\d)")
_EGYPT_ID = re.compile(_START + r"[23]\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{7}(?!\d)")
_SUDAN_ID = re.compile(_START + r"[1-9]\d{2}[ -]\d{4}[ -]\d{4}(?![ -]?\d)")
# Ambiguous: no prefix or separator says what these are.
_BARE_MOBILE = re.compile(_START + r"5\d{9}(?!\d)(?!\.\d)")
_BARE_ID = re.compile(_START + r"(?:[1-9]\d{10}|[12]\d{9})(?!\d)(?!\.\d)")  # Turkey, Sudan; Saudi Arabia

_CURRENCY = r"(?:TL|TRY|USD|EUR|SAR|SDG|EGP|AED|QAR|KWD|[$€₺£]|ريال|جنيه|درهم|دولار|ليرة|يورو)"
_CURRENCY_BEFORE = re.compile(_CURRENCY + r" ?$")
_CURRENCY_AFTER = re.compile(" ?" + _CURRENCY)

# Digits in a full number, by country code; other countries: 10 to 13.
_INTERNATIONAL_LENGTHS = {"90": {12}, "966": {12}, "971": {11, 12}, "249": {12}, "20": {11, 12}, "974": {11},
                          "965": {11}, "968": {11}, "973": {11}, "1": {11}}
# Digits in a number written with a leading 0, by the size of its first group; and the
# sizes the second group may have (so "0900 1730 10" is not taken for a phone).
_GROUPED_LENGTHS = {2: {9, 10}, 3: {10, 11}, 4: {10, 11}, 5: {10, 11}}
_SECOND_GROUP = {2: {3, 4, 7, 8}, 3: {3, 4, 7, 8}, 4: {3, 6, 7}, 5: {5, 6}}


def _prefix_with_digits(match: re.Match[str], lengths: Iterable[int]) -> int | None:
    """End of the longest run of whole digit groups holding an allowed number of digits,
    so a quantity written after a phone number is not swallowed."""
    total, end = 0, None
    for group in re.finditer(r"\d+", match.group(1)):
        total += len(group.group())
        if total in lengths:
            end = match.start(1) + group.end()
    return end


def _end_international(match: re.Match[str]) -> int | None:
    body = match.group(1)
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", body):
        return None  # +12.500.000 is an amount
    digits = re.sub(r"\D", "", body)
    for size in (3, 2, 1):
        if digits[:size] in _INTERNATIONAL_LENGTHS:
            end = _prefix_with_digits(match, _INTERNATIONAL_LENGTHS[digits[:size]])
            break
    else:
        end = _prefix_with_digits(match, range(10, 14))
    return end or (match.end() if len(digits) >= 9 else None)


def _end_national(match: re.Match[str]) -> int | None:
    groups = [len(g) for g in re.findall(r"\d+", match.group(1))]
    if groups[1] not in _SECOND_GROUP.get(groups[0], ()):
        return None
    return _prefix_with_digits(match, _GROUPED_LENGTHS[groups[0]])


def _whole(match: re.Match[str]) -> int:
    return match.end()


# (kind, pattern, where the identifier ends, ambiguous?)
_RULES: list[tuple[str, re.Pattern[str], Callable[[re.Match[str]], int | None], bool]] = [
    ("PHONE", _INTERNATIONAL, _end_international, False),
    ("PHONE", _NATIONAL, _whole, False),
    ("PHONE", _NATIONAL_GROUPED, _end_national, False),
    ("PHONE", _MOBILE_BRACKETED, _whole, False),
    ("PHONE", _COUNTRY_WITHOUT_PLUS, _whole, False),
    ("PHONE", _MOBILE_GROUPED, _whole, False),
    ("NATIONAL_ID", _EMIRATES_ID, _whole, False),
    ("NATIONAL_ID", _EGYPT_ID, _whole, False),
    ("NATIONAL_ID", _SUDAN_ID, _whole, False),
    ("PHONE", _BARE_MOBILE, _whole, True),
    ("NATIONAL_ID", _BARE_ID, _whole, True),
]


def is_ambiguous_number(value: str) -> bool:
    """A bare number that would be replaced only because it could be an id or a phone."""
    view = value.strip().translate(_VIEW)
    return bool(_BARE_MOBILE.fullmatch(view) or _BARE_ID.fullmatch(view))


def _canonical(kind: str, value: str) -> str:
    """One spelling per identifier, so 0532 111 22 33 and +90 532 111 22 33 share a token."""
    if kind == "EMAIL":
        return value.casefold()
    if kind == "IBAN":
        return re.sub(r"[^0-9A-Za-z]", "", value).upper()
    digits = re.sub(r"\D", "", value)
    if kind == "PHONE":
        digits = digits.removeprefix("00")
        for local, country in ((r"0?(5\d{9})", "90"), (r"0([19]\d{8})", "249"), (r"0(1[0125]\d{8})", "20")):
            if m := re.fullmatch(local, digits):
                return country + m.group(1)
    return digits


def find_identifiers(text: str, keep: Iterable[str] = ()) -> list[tuple[int, int, str, str]]:
    """(start, end, kind, canonical value) of every identifier, in text order."""
    view = text.translate(_VIEW)
    found: list[tuple[int, int, str, str]] = []

    def mask(spans: list[tuple[int, int]]) -> None:
        nonlocal view
        parts, last = [], 0
        for start, end in spans:
            parts += [view[last:start], _MASK * (end - start)]
            last = end
        view = "".join([*parts, view[last:]])

    def take(kind: str, spans: list[tuple[int, int]]) -> None:
        found.extend((s, e, kind, _canonical(kind, view[s:e])) for s, e in spans)
        mask(spans)

    for kind, pattern in (("EMAIL", _EMAIL), ("IBAN", _IBAN)):
        take(kind, [m.span() for m in pattern.finditer(view)])
    if not re.search(r"\d", view):
        return sorted(found)
    mask([m.span() for m in _NOT_PERSONAL.finditer(view)])
    for kind, pattern, end_of, ambiguous in _RULES:
        spans = []
        for m in pattern.finditer(view):
            end = end_of(m)
            if end is None:
                continue
            if ambiguous and (
                m.group() in keep
                or _CURRENCY_BEFORE.search(view[max(0, m.start() - 6):m.start()])
                or _CURRENCY_AFTER.match(view, end)
            ):
                continue
            spans.append((m.start(), end))
        if spans:
            take(kind, spans)
    return sorted(found)


# ------------------------------------------------------------ names

# Common given names (Turkish, Arabic, English). Heuristic: it finds most names in
# business documents, not all of them.
GIVEN_NAMES = {
    # Turkish
    "Ahmet", "Mehmet", "Mustafa", "Ali", "Hüseyin", "Hasan", "İbrahim", "İsmail",
    "Osman", "Yusuf", "Murat", "Ömer", "Ramazan", "Halil", "Süleyman", "Abdullah",
    "Mahmut", "Recep", "Salih", "Fatih", "Kemal", "Emre", "Burak", "Cem", "Serkan", "Hakan", "Volkan",
    "Onur", "Kerem", "Selim", "Tolga", "Uğur", "Erkan", "Orhan", "Yasin", "Furkan", "Enes", "Gökhan", "Cemal",
    "Fatma", "Ayşe", "Emine", "Hatice", "Zeynep", "Elif", "Meryem", "Şerife", "Zehra", "Kadir", "Bülent",
    "Hanife", "Merve", "Esra", "Özlem", "Yasemin", "Selin", "Ebru", "Derya", "Aylin", "Ece",
    "Büşra", "Gamze", "Tuğba", "Sibel", "Hülya", "Nur", "Seda", "Kerim", "Tuncay", "Levent",
    # Arabic (transliterated)
    "Mohammed", "Muhammad", "Mohamed", "Mohammad", "Ahmed", "Ahmad", "Khalid", "Khaled", "Omar", "Umar",
    "Abdulrahman", "Abdelrahman", "Hassan", "Hussein", "Hussain", "Youssef", "Yousef", "Yusef",
    "Saeed", "Said", "Sami", "Faisal", "Fahad", "Fahd", "Nasser", "Hamad", "Majid", "Tariq", "Tarek",
    "Waleed", "Walid", "Karim", "Kareem", "Mahmoud", "Mostafa", "Ziad", "Ziyad", "Bilal", "Osama", "Othman",
    "Fatima", "Fatimah", "Aisha", "Aysha", "Mariam", "Maryam", "Noura", "Nora", "Sara", "Sarah",
    "Huda", "Layla", "Leila", "Reem", "Rim", "Hind", "Amal", "Nadia", "Salma", "Rania", "Dina",
    # English
    "John", "James", "Michael", "David", "Robert", "William", "Richard", "Thomas", "Mark", "Paul",
    "Peter", "George", "Daniel", "Andrew", "Steven", "Mary", "Anna", "Emma", "Laura", "Linda",
    "Susan", "Elizabeth", "Jennifer", "Maria", "Jessica", "Karen",
    # Arabic script
    "محمد", "أحمد", "علي", "حسن", "حسين", "خالد", "عمر", "عبدالله", "إبراهيم", "يوسف", "سامي", "فيصل",
    "ناصر", "طارق", "وليد", "كريم", "محمود", "مصطفى", "فاطمة", "عائشة", "مريم", "سارة", "نورة", "هدى",
    "ليلى", "ريم", "هند", "أمل", "نادية", "سلمى", "عثمان", "بشير", "إدريس", "عبدالرحمن", "عبدالعزيز",
    "ياسر", "هشام", "معتز", "أسامة", "حمزة", "بلال", "زينب", "خديجة", "آمنة", "بدر", "سعد", "سعيد",
    "صالح", "ماجد", "جمال", "كمال", "وسام", "بسام", "حسام", "فهد", "سلطان", "تركي", "عادل", "عماد",
    "أيمن", "أشرف", "صلاح", "سليمان", "إسماعيل", "عوض", "الطيب", "مأمون", "مبارك", "نجلاء", "رانيا", "منى",
}
# Given names that are also ordinary words (cream, age, hope, on, good…). They count as a
# name only when a surname or another given name follows.
_AMBIGUOUS_GIVEN = {"كريم", "علي", "عمر", "أمل", "حسن", "هدى", "ناصر", "ريم", "منى", "سعيد", "جمال", "كمال",
                    "بدر", "سلطان", "مبارك", "عوض", "عادل", "صالح", "صلاح", "الطيب", "بشير", "تركي",
                    "Mark", "Said", "Nur", "Amal"}

_ROLES = set(  # a person's job or title: ends the name
    "Manager Director Engineer Accountant Driver Operator Supervisor Owner Foreman Chairman President "
    "Müdür Müdürü Müdürüm Yetkili Yetkilisi Müşterimiz İlgili Muhasebeci Şoför Patron Başkan Mühendis Bey Hanım "
    "المدير المديرة العام العامة المسؤول المحاسب المهندس المشرف السائق المالك الفني العامل الموظف المندوب "
    "الرئيس الوكيل النائب الوزير الدكتور الأستاذ السيد السيدة المحامي المستشار التنفيذي المالي مدير محاسب "
    "مهندس مشرف سائق مسؤول رئيس موظف عامل مندوب".split())
_THINGS = set(  # an organization, place, document or date: the word before it is not a person
    "Area Company Group Ltd Limited Inc LLC Co Corp Trading Logistics Holding Industries Invoice Paid Order Orders "
    "Total Amount Price Quantity Street Road City Bridge View Shore Hotel Hospital School University Center Centre "
    "Store Shop Factory Workshop Office Department Team Restaurant Cafe Market Bank January February March April May "
    "June July August September October November December Monday Tuesday Wednesday Thursday Friday Saturday Sunday "
    "Tekstil Ticaret Sanayi Şirketi Şirket Mobilya Gıda İnşaat Lojistik Otel Oteli Hastanesi Okulu Caddesi Cad Sokak "
    "Mahallesi Mah Ofis Muhasebe Depo Fatura Sipariş Toplam Tutar Adet Tarih Fabrika Fabrikası Atölye Atölyesi Mağazası Market "
    "المبيعات المشتريات الشركة المصنع المشروع العقد المنتج الأداء الجودة العملاء الموردين الإنتاج البطارية الجهاز "
    "المعدات المكائن الورشة الحسابات المحاسبة التوصيل الحساب الفاتورة الطلب الطلبات المخزن المستودع المكتب القسم الإدارة الموقع السوق المبنى الخدمة "
    "المادة الافتراضي المتوقع السعر الكمية الجدول التقرير النظام الموعد الشوكولاتة البشرة الشعر الترطيب الأساس "
    "شركة مصنع مشروع حساب مبلغ طلب فاتورة أساس".split())
_AFTER_NAME = set(  # verbs and function words that often follow a name
    "وافق وافقت قال قالت استلم استلمت سلم سلّم اتصل اتصلت دفع دفعت أرسل ارسل أرسلت وقع وقّع يعمل تعمل حضر غادر أكد "
    "رفض ذكر أوضح يقول تقول يدير تدير كان كانت هو هي في من على إلى الى عن مع أن ان قد لم لن لا ما هذا هذه الذي التي "
    "ثم أو او كل بعد قبل عند أمس امس اليوم غدا غداً حتى لكن بأن أنه".split())

_FOLD = str.maketrans("İIıأإآٱىؤئة", "iiiاااايويه")
_ASCII = str.maketrans("ÇĞİÖŞÜçğıöşü", "CGIOSUcgiosu")


def fold_name(name: str) -> str:
    """Spelling-insensitive key: AHMET YILMAZ = Ahmet Yılmaz, أحمد = احمد."""
    text = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", name).translate(_FOLD)
    return " ".join(text.casefold().split())


_GIVEN_FOLDED = {fold_name(n) for n in GIVEN_NAMES}
_AMBIGUOUS_FOLDED = {fold_name(n) for n in _AMBIGUOUS_GIVEN}
_ROLES_FOLDED = {fold_name(w) for w in _ROLES}
_THINGS_FOLDED = {fold_name(w) for w in _THINGS}
_AFTER_FOLDED = {fold_name(w) for w in _AFTER_NAME}
_STOP_FOLDED = _ROLES_FOLDED | _THINGS_FOLDED | _AFTER_FOLDED


def _upper_forms(word: str) -> set[str]:
    """AHMET ALİ and AHMET ALI: the Turkish and the English capital of i."""
    return {word.upper(), word.replace("i", "İ").replace("ı", "I").upper()}


def _any_of(names: set[str]) -> str:
    return "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))


_ARABIC = r"[\u0621-\u064A]"
_LETTER = "A-Za-zÇĞİÖŞÜçğıöşü"
_SPACE = r"(?:[ \t\u00a0]{1,3}|[ \t]?\r?\n[ \t]?)"  # a name may wrap onto the next line
_CAP = (rf"(?:(?:[AaEe]l|[OD])[-'’][A-ZÇĞİÖŞÜ][{_LETTER}]{{1,30}}"
        rf"|[A-ZÇĞİÖŞÜ][{_LETTER}]{{1,30}}(?:-[A-ZÇĞİÖŞÜ][{_LETTER}]{{1,30}})?|[A-ZÇĞİÖŞÜ]\.)")
_latin = {n for n in GIVEN_NAMES if n[0] < "\u0600"}
_latin |= {n.translate(_ASCII) for n in _latin}
_LATIN_GIVEN = _any_of(_latin | {u for n in _latin for u in _upper_forms(n)})
_ARABIC_GIVEN = _any_of({v for n in GIVEN_NAMES if n[0] >= "\u0600"
                         for v in (n, re.sub("[أإآ]", "ا", n))}) + rf"|عبد{_SPACE}ال{_ARABIC}{{2,20}}"
# One-letter particles are written joined to the name: ويوسف، لأحمد، بخالد، ولريم
_PARTICLE = "(?:[وف]?[بلك]|[وف])"
_LATIN_NAME_RE = re.compile(
    rf"(?<!\w)({_LATIN_GIVEN})(?!\w)((?:{_SPACE}(?:(?:bin|ibn|bint|van|de){_SPACE})?{_CAP}){{1,2}})(?![{_LETTER}])")
_LATIN_TITLE_RE = re.compile(
    rf"(?<!\w)(?:Mr|Mrs|Ms|Dr|Prof|Sn|Sayın|Bay|Bayan)\.?{_SPACE}({_CAP}(?:{_SPACE}{_CAP})?)")
_BEY_RE = re.compile(rf"(?<!\w)({_CAP}(?:{_SPACE}{_CAP})?){_SPACE}(?:Bey|Hanım|Hanim)(?!\w)")
_FOLLOWING = rf"((?:{_SPACE}{_ARABIC}{{2,20}}){{0,3}})"
# The particle is tried last, so كريم is read as one word and not as ك + ريم.
_ARABIC_NAME_RE = re.compile(rf"(?<!{_ARABIC}){_PARTICLE}??({_ARABIC_GIVEN})(?!{_ARABIC})(?={_FOLLOWING})")
_ARABIC_TITLE_RE = re.compile(
    rf"(?<!{_ARABIC})(?:[وفبك]?ال|[وف]?لل)(?:سيدة?|أستاذة?|استاذة?|دكتورة?|مهندسة?|حاج)(?!{_ARABIC}){_FOLLOWING}")


def _is_given(word: str) -> bool:
    return fold_name(word) in _GIVEN_FOLDED


def _is_arabic_surname(word: str) -> bool:
    """العتيبي (…ي), العلي (ال + a given name). Not الشوكولاتة or المصنع."""
    folded = fold_name(word)
    if folded in _STOP_FOLDED or not folded.startswith("ال"):
        return False
    return (folded.endswith("ي") and len(folded) >= 6) or folded[2:] in _GIVEN_FOLDED


def is_role_label(name: str) -> bool:
    """A chat sender saved as "Office" or "الورشة" is not a person; hiding the word would
    remove it from every document."""
    return all(fold_name(w) in _STOP_FOLDED for w in name.split())


def _latin_name(first: str, rest: str) -> str | None:
    """`first` is a given name; keep the words after it up to a job title, company or date."""
    words = [first]
    for word in rest.split():
        folded = fold_name(word)
        if folded in _STOP_FOLDED:
            if len(words) > 1:
                break
            person = folded in _ROLES_FOLDED and fold_name(first) not in _AMBIGUOUS_FOLDED
            return first if person else None
        words.append(word)
    return " ".join(words)


def _arabic_name(first: str, following: list[str], *, titled: bool = False) -> str | None:
    ambiguous = fold_name(first) in _AMBIGUOUS_FOLDED and not titled
    words = [first]
    i = 0
    while i < len(following):
        word = following[i]
        folded = fold_name(word)
        if _is_given(word):
            words.append(word)
        elif word == "عبد" and i + 1 < len(following) and following[i + 1].startswith("ال"):
            words += following[i:i + 2]
            i += 1
        elif folded[:1] == "و" and folded[1:] in _GIVEN_FOLDED:
            break  # أحمد ومحمد: two people
        elif folded in _STOP_FOLDED:
            if len(words) == 1 and (ambiguous or (folded in _THINGS_FOLDED and not titled)):
                return None
            break
        elif _is_arabic_surname(word) or (word.startswith("ال") and (len(words) > 1 or not ambiguous)):
            words.append(word)
            break
        elif len(words) == 1 and not ambiguous:
            words.append(word)  # an unknown word after one given name: probably a surname
            break
        else:
            break
        i += 1
    if len(words) == 1 and (ambiguous or not following) and not titled:
        return None
    return " ".join(words)


def detect_person_names(text: str | None) -> list[str]:
    """Person names in free text: a common given name followed by a surname or more given
    names; a name after a title (Mr, Dr, Sayın, السيد …) or before Bey/Hanım. A given name
    standing alone, or a name not in GIVEN_NAMES and without a title, is missed."""
    if not text:
        return []
    found: list[str | None] = []
    for m in _LATIN_NAME_RE.finditer(text):
        found.append(_latin_name(m.group(1), m.group(2)))
    for m in _LATIN_TITLE_RE.finditer(text):
        first, *rest = m.group(1).split()
        if fold_name(first) not in _STOP_FOLDED:
            found.append(_latin_name(first, " ".join(rest)) or first)
    for m in _BEY_RE.finditer(text):
        words = [w for w in m.group(1).split() if fold_name(w) not in _STOP_FOLDED and w not in ("Sayın", "Sn.")]
        if len(words) == 2 and _is_given(words[1]) and not _is_given(words[0]):
            words = words[1:]  # "Contact Selim Bey"
        found.append(" ".join(words))
    end = 0
    for m in _ARABIC_NAME_RE.finditer(text):
        if m.start(1) < end:
            continue  # already part of the previous name
        name = _arabic_name(m.group(1), m.group(2).split())
        if name:
            found.append(name)
            end = m.start(1) + len(name)
    for m in _ARABIC_TITLE_RE.finditer(text):
        words = m.group(1).split()
        skipped = 0
        while words and fold_name(words[0]) in _ROLES_FOLDED:  # السيد المدير العام
            words.pop(0)
            skipped += 1
        if words and fold_name(words[0]) not in _STOP_FOLDED and (not skipped or _is_given(words[0])):
            found.append(_arabic_name(words[0], words[1:], titled=True))
    return list(dict.fromkeys(" ".join(n.split()) for n in found if n and len(n) > 1))


def _name_pattern(words: list[str]) -> str:
    """The words of a name in any spelling REB treats as the same person."""
    out = []
    for word in words:
        if re.match(_ARABIC, word):
            out.append(re.sub("[اأإآ]", "[اأإآ]", re.escape(re.sub("[أإآ]", "ا", word))))
        else:
            out.append("(?:" + _any_of({word} | _upper_forms(word)) + ")")
    return r"\s{1,3}".join(out)


class Pseudonymizer:
    """Replaces identifiers with stable tokens. This is pseudonymization, not anonymization:
    the organization's originals and the local map still identify people.

    Tokens are salted per engagement, so a token in a shared report cannot be matched to
    a guessed name without the workspace. Only person names are kept in the map (they are
    needed to find the same person in later sources); identifiers found by pattern
    (e-mail, phone, IBAN, national id) are re-derived from the salt and never written down."""

    PERSISTED_KINDS = ("PERSON",)

    def __init__(self, mapping: dict[str, str] | None = None, salt: str = "", keep: Iterable[str] = ()):
        self.mapping: dict[str, str] = mapping or {}
        self.salt = salt
        self.keep = set(keep)
        self._cache: tuple[int, list] = (-1, [])

    def token(self, kind: str, value: str) -> str:
        key = f"{kind}:{value.strip()}"
        if key not in self.mapping:
            digest = hashlib.sha256((self.salt + key).encode()).hexdigest()[:6]
            self.mapping[key] = f"[{kind}-{digest}]"
        return self.mapping[key]

    def identifier(self, kind: str, value: str) -> str:
        """The token of an identifier whose kind is known (e.g. from its column)."""
        return self.token(kind, _canonical(kind, value.translate(_VIEW)))

    def persisted(self) -> dict[str, str]:
        return {k: v for k, v in self.mapping.items() if k.split(":", 1)[0] in self.PERSISTED_KINDS}

    def person(self, name: str, role: str | None = None) -> str:
        name = " ".join(name.split())
        if f"PERSON:{name}" not in self.mapping:
            same = {fold_name(n): self.mapping[f"PERSON:{n}"] for n in self.known_names()}
            if fold_name(name) in same:
                self.mapping[f"PERSON:{name}"] = same[fold_name(name)]
        tok = self.token("PERSON", name)
        return f"{role} {tok}" if role else tok

    def learn(self, names: Iterable[str]) -> list[str]:
        """Remember people. Returns the names that were not known before. "Ahmet Usta" also
        appears as plain "Ahmet" inside messages, so the first name maps to the same token."""
        added = []
        for raw in names:
            name = " ".join(TOKEN_RE.sub(" ", self.scrub_identifiers(raw)).split()).strip("~ ")
            if len(name) < 2 or not re.search(r"[^\W\d_]", name):
                continue  # a sender shown only as a phone number is covered by the PHONE rule
            if name not in self.known_names():
                added.append(name)
            token = self.person(name)
            first = name.split()[0]
            alone = first[0].isupper() or (_is_given(first) and fold_name(first) not in _AMBIGUOUS_FOLDED)
            if len(first) >= 3 and first != name and alone and fold_name(first) not in _STOP_FOLDED:
                self.mapping.setdefault(f"PERSON:{first}", token)
        return added

    def known_names(self) -> set[str]:
        return {k.split(":", 1)[1] for k in self.mapping if k.startswith("PERSON:")}

    def _matchers(self) -> list[tuple[list[str], str, str]]:
        """(strings one of which must be present, pattern, token), longest name first."""
        names = sorted(self.known_names(), key=lambda n: (-len(n), n))
        if self._cache[0] == len(names):
            return self._cache[1]
        tokens = {fold_name(n): self.mapping[f"PERSON:{n}"] for n in names}
        out = []
        for name in names:
            words = name.split()
            if not words:
                continue
            arabic = bool(re.match(_ARABIC, words[0]))
            forms = [_name_pattern(words)]
            needles = [re.sub("[أإآ]", "ا", words[0])] if arabic else [words[0], *_upper_forms(words[0])]
            # Text stored before the full name was known may hold "[PERSON-…] Yılmaz".
            for i in range(1, len(words)):
                head, tail = tokens.get(fold_name(" ".join(words[:i]))), tokens.get(fold_name(" ".join(words[i:])))
                if head:
                    forms.append(re.escape(head) + r"\s{1,3}" + _name_pattern(words[i:]))
                    needles.append(head)
                if tail:
                    forms.append(_name_pattern(words[:i]) + r"\s{1,3}" + re.escape(tail))
                    needles.append(tail)
            particle = f"({_PARTICLE}?)" if arabic else "()"
            pattern = rf"(?<!\w){particle}({'|'.join(forms)})(?!\w)"
            out.append((needles, pattern, self.mapping[f"PERSON:{name}"]))
        self._cache = (len(names), out)
        return out

    def scrub_names(self, text: str) -> str:
        """Replace every person known to this engagement, on word boundaries."""
        plain = re.sub("[أإآ]", "ا", text)
        for needles, pattern, token in self._matchers():
            if not any(n in plain for n in needles):
                continue

            def replace(m: re.Match[str], token: str = token) -> str:
                first = re.match(r"\w+", m.group(2))
                if m.group(1) and first and _is_given(m.group(1) + first.group()):
                    return m.group(0)  # كريم is not ك + ريم
                return m.group(1) + token

            replaced = re.sub(pattern, replace, text)
            if replaced != text:
                text, plain = replaced, re.sub("[أإآ]", "ا", replaced)
        return text

    def scrub_identifiers(self, text: str) -> str:
        parts, last = [], 0
        for start, end, kind, value in find_identifiers(text, self.keep):
            parts += [text[last:start], self.token(kind, value)]
            last = end
        return "".join([*parts, text[last:]])

    def scrub(self, text: str, names: list[str] | None = None) -> str:
        for name in names or []:
            if name.strip():
                self.person(name)
        # Identifiers first: the name in أحمد0501234567 or Ahmet@acme.example is only free afterwards.
        return self.scrub_names(self.scrub_identifiers(text))
