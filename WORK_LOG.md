# KRISTAL — bajarilgan ishlar jurnali

Sana: **2026; aniq oy va kun noma’lum**. Yozuvlar sessiya ichidagi haqiqiy ketma-ketlikda.

## 1. Muhitni tozalash

- Foydalanuvchi veb-sayt emas, boshqa loyiha ekanini aytdi.
- Eski React/Vite fayllari o‘chirildi; keyin Python/CPU-only Kristal yozildi.
- Sabab: loyiha maqsadiga mos bo‘lmagan muhitni davom ettirmaslik.

## 2. Stream va dialog yadrosi

- `patterns.py`: global alignment, anti-unification, variable-width slot va qolip qazish yozildi.
- `history.py`: vaqtli uyachalar, `last/previous/first/majority`, ro‘yxat tartibi va connector induksiyasi yozildi.
- `dialogue.py`: savol–javob–fakt gipotezalari, copy/fact manbalar, choice, LOO va javob generatori yozildi.
- `stream.py`: A/B/C birlik-klass-kristallash va sparse next-unit xotirasi yozildi.
- `model.py`, `calibration.py`, `io.py`, `audit.py`, CLI qo‘shildi.

## 3. Abstrakt regressiya va tarix funksiyalari

- Ilk abstrakt testlar joriy qiymatda `first` noto‘g‘ri tanlanishi va ro‘yxat connector’i bitta qiymat bilan ziddiyatini ko‘rsatdi.
- Bitta qiymat connector’ni cheklamaydigan qilindi.
- `last`, `previous`, `first`, `majority` farqlanadigan tarixlar qo‘shildi.
- Teng gipotezalar alifbo bilan tanlanmay, ziddiyatda `unknown` beradigan qilindi.
- Dastlabki sinov: 8/8; keyingi kengayishlardan so‘ng 10/10; slot regression qo‘shilgach 11/11.

## 4. Baholash semantikasi

- `answer: null`, `answerable=False`, `correct_rejection` va `hallucination` qo‘shildi.
- `accuracy_answered`, answerable coverage va rejection accuracy ajratildi.
- Development kalibratsiyasi model xotirasini o‘zgartirmasligi tuzatildi.
- Kalibratsiya faqat berilgan javoblarga; rad etish metrikasi alohida qilindi.

## 5. Siyrak faollashuv

- Ega komponenti va tarixiy qiymat uchun hash-indekslar qo‘shildi.
- Savol tokeni bo‘yicha munosabat indeksi yozildi.
- Umumiy belgi barcha munosabatni ochgani ko‘rinib, har qolip uchun eng kam uchraydigan literal-anchor tanlandi.
- Hash-indeks va incremental history uchun maxsus regressiya qo‘shildi.

## 6. `critical/` mustaqil sinovi

- Kalit bajarishdan oldin yozildi.
- Yangi so‘z tartibi, multi-token ega/qiymat, 4 kishilik ro‘yxat, zid yangilanish va javobsiz savollar berildi.
- Natija: 11 `correct` + 3 `correct_rejection`; `mismatches=[]`.
- Bu abstrakt test edi, Kelvani yoki o‘zbek natijasi emas.

## 7. `independent/` — haqiqiy model xatosi va kalit xatosi

- Ikki fakt qolipi va ega–buyum kombinatsiyalari sinovga qo‘shildi.
- `n11`: model savol egasini tashlab, `h {0} <= b0` choice qolipini tanladi; kalit `0`, javob `1`.
- Sabab: savol slotlarini ishlatmasdan constraint/copy qilish mumkin edi.
- Tuzatish: barcha savol slotlari constraint yoki copy’da ishlatilishi majburiy qilindi.
- `n15`: kalit xato edi; `b6 => q8` saqlanganini hisobga olmaganmiz. Model javobi `R b6` korpusga mos. Eski kalit yashirilmadi.

## 8. `independent_v2/` yangi post-fix sinovi

- Oldingi test ishlatilgan deb belgilandi.
- 18 yangi savol va kalit oldindan yozildi.
- Natija: 14 `correct` + 4 `correct_rejection`; `mismatches=[]`.
- Bu ham faqat abstrakt dalil.

## 9. VZ/Kelvani-2 grammatikasi va korpusi

- `kelvani2/GRAMMAR.md` model ishga tushishdan oldin yozildi.
- VZ: SOV, `du-`, `-nne`, `ol-`, `khi`, `-qq`, `ul`, bazaviy-6 sonlar; `nulra` bo‘sh natija, `sho` noma’lum.
- Generator 5 bosqich, 16 ega, 10 joy, joy/son o‘zgarishlari va tuzatish yaratdi.
- Korpus: **294 qator = 114 fakt + 180 dialog**.
- Dialoglar: 40 current location, 38 inverse, 30 polar, 40 current count, 16 previous location, 16 previous count.
- Test kalitlari model bajarilishidan oldin alohida JSONga yozildi.

## 10. VZ birinchi natija

- 21 savol: 0 correct, 3 wrong, 15 answerable unknown, 3 correct_rejection.
- Bo‘sh `nulra` yaratilmadi; list/current/count/polar/focus muammolari ochildi.
- Bu natija yaxshilab ko‘rsatilmadi; to‘plam “ishlatilgan” deb belgilandi.

## 11. Dominance tuzatishi

- Sabab: teng literal, kam slotli yirik qolip ikki rolli qolipni o‘chirardi.
- `{owner} {place} mora` o‘rniga faqat `{0} mora` qolib, alohida copy/fact rollari yo‘qolardi.
- Qaror: teng literal, turli slot chegarali qoliplarni saqlash.
- Natija: umumiy multi-slot nomzodlar induksiyaga qaytdi.

## 12. Bo‘sh natija va noma’lum ayrimi

- `Relation.empty_captures` qo‘shildi.
- `_fit` bo‘sh kuzatuvlarni bir xil javob tokenlari bilan o‘rganadi.
- `SchemaStore.has_evidence` tarixiy mavjudlikni tekshiradi.
- Natija: tanish bo‘sh joy `sar nulra`; noma’lum joy `null/sho`.

## 13. Slot raqamlari tuzatishi

- LOO umumiy joriy-joy qolipida 0/40 ko‘rsatdi.
- Tekislash vaqtinchalik `Slot(0)` ishlatar, `_renumber` esa ularni bir slot deb birlashtirardi.
- Javob `avo avo mora` bo‘lib chiqqan, xotirada joy to‘g‘ri turardi.
- Qaror: slotlarni occurrence tartibida alohida raqamlash.
- Yangi regression ikki slot bir-birini takrorlamasligini tekshiradi.

## 14. Generator tarixi tuzatishi

- Boshlang‘ich joy semantik tarixga ikki marta, faktga bir marta yozilgani topildi.
- Bu o‘zgarmagan egalar uchun noto‘g‘ri previous dialog yaratardi.
- Tarix bo‘sh ro‘yxatdan boshlanadigan qilindi; korpus qayta yaratildi.
- Korpus hajmi 294 qator bo‘lib qoldi, final joylar o‘zgarmadi.

## 15. VZ fresh yakuniy sinov

- 20 yangi savol va `fresh_key.json` bajarishdan oldin yozildi.
- Natija: 13 correct, 1 wrong, 3 answerable unknown, 3 correct_rejection.
- 14 yangi jumla talabidan 12 to‘g‘ri javob olindi.
- `f14`: polar ziddiyat; `f15`: noto‘g‘ri `zha`; `f19`, `f20`: yangi fokus shakli `no_supported_relation`.
- Fresh natijadan keyin model o‘zgartirilmadi.
- `python -m compileall` muvaffaqiyatli; VZ token auditida `language_token_hits=[]`.

## 16. Xotira fayllari

- `PROJECT_MEMORY.md`, `WORK_LOG.md`, `NEXT_STEPS.md`, `TEST_PROTOCOL.md`, `SESSION_START.md` yozildi.
- Maqsad: yangi model sessiyasi natijalarni, cheklovlarni va test intizomini yo‘qotmasdan davom ettirsin.

## 17. Selektor noaniqligi uchun birinchi tuzatish

- Foydalanuvchi `f15` dagi 1.0-ishonchli xatoni umumiy tamoyil bilan bartaraf etishni talab qildi.
- `_mark_selector_ambiguity` bir bog‘lanishdagi selektorlarning o‘qitish bo‘yicha output vektorlarini solishtiradigan qilindi.
- Dastlab ekvivalent selektor har doim rad etildi.
- Fresh2 natijasida bu joriy/ro‘yxat/future javoblarning ko‘pini `selector_not_identified` qildi: `last` va `majority` korpusda farqlanmagan.
- Qaror: bitta selektor tanlash o‘rniga ekvivalent variantlarni saqlash; real savolda konsensus bo‘lsa pas CV-ishonch, ziddiyatda rad.

## 18. Explaining away va fallback

- `_Inducer.induce` kichik savol guruhlaridan umumiyga o‘tadigan qilindi.
- `Pattern.unordered_matches` literal multiset va residual slot order bilan yozildi.
- Fallback faqat ordered match yo‘q bo‘lganda, CV-only confidence va `strategy=unordered_fallback` bilan qo‘shildi.
- `evaluate_events` fallback metrikalarini alohida hisoblaydi.

## 19. Fresh2 — regressiya

- `prepare_round3.py` o‘qitishga inkor, ko‘plik va kelasi zamon misollarini qo‘shdi.
- Train: 366 qator; fresh2: 48 savol, 12 ataylab yangi shakl. Kalit model ishga tushishdan oldin yozildi.
- Natija: 33 nomoslik. Asosiy sabablar: strict selector rejection va bir xil answer-shaklli kichik qoliplarning explaining away orqali umumiy dalilni o‘chirishi.
- Fresh2 ishlatilgan deb belgilandi; natija yashirilmadi.

## 20. Explaining away ikkinchi tuzatishi

- Bir xil javob strukturasi bilan kichik egaga/joyga qotgan qoliplar endi umumiy guruhdan misol chiqarmaydi.
- Turli javob strukturasini to‘liq tushuntirgan aniq qoliplar explaining away qiladi.
- Selektor variantlari uchun konsensus va CV-only confidence qo‘shildi.
- Yangi test talab qilingani uchun fresh3 yozildi.

## 21. Fresh3 — yakuniy raund natijasi

- Train `train_round3.jsonl` o‘zgarmadi; 44 yangi savol va 12 yangi shakl kaliti bajarishdan oldin yozildi.
- Natija: 31 correct, 1 wrong, 9 answerable unknown, 3 correct_rejection.
- Fallback: 15 faollashuv — 9 correct, 0 wrong, 6 unknown; ataylab 12 yangi shakldan 9 correct, 3 unknown.
- Selector consensus: 16 correct va 1 wrong; selector rejection: 4.
- `f04` tahlilida kalit xatosi topildi: ro‘yxat `gisa ul kemu` bo‘lishi kerak, kalitda `kemu ul gisa`. Kod semantik to‘g‘ri, kalit o‘zgartirilmadi.
- Qolgan xatolar: previous count slot adashuvi (`f15/f36`), inkor (`f22–f24/f43`), plural specific choice (`f26/f27/f44`).
- 11 regressiya testi o‘tdi; `compileall` muvaffaqiyatli; audit `kelvani2/audit_round3.json`ga yozildi.
- Fresh3 natijasidan keyin model o‘zgartirilmadi.

## 22. Xotira yangilanishi

- `PROJECT_MEMORY.md` ga round-3 algoritmlar, bog‘liqlik xaritasi, foydalanuvchi uslubi va fresh3 cheklovlari qo‘shildi.
- `NEXT_STEPS.md` ga qolgan inkor/plural/previous muammolari va tugash mezonlari yozildi.
- `WORK_LOG.md` ga fresh2 regressiyasi va fresh3 dalillari kiritildi.
