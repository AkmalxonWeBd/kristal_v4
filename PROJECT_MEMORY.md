# KRISTAL — loyiha xotirasi

## 0. Hujjat maqsadi va joriy holat

Bu fayl yangi sessiyadagi modelga loyihani qaytadan izohlamasdan davom ettirish uchun yozildi. Loyiha egasi **Akmalxon**. Asosiy maqsadli til **o‘zbek tili, lotin yozuvi**.

Joriy kod veb-sayt emas, tashqi paketsiz, CPU-only Python loyihasi. Kirish nuqtasi `oqim.py`. Asl `oqim.py`, Kelvani-1 korpusi, 14 ta asl savol, o‘zbek Vikipediya fayllari va oldingi 299 834 maqolalik bazalar bu sessiyada mavjud emas; ularning natijalari faqat loyiha egasi bergan tarixiy hisobot sifatida saqlanadi.

Eng so‘nggi mustaqil VZ/Kelvani-2 testi `fresh3`: 44 savol — 31 `correct`, 1 `wrong`, 9 javob beriladigan `unknown`, 3 `correct_rejection`. `wrong` deb belgilangan `f04` da kod emas, oldindan yozilgan kalit xato: ro‘yxat tartibi kalitda teskari yozilgan. 15 fallback faollashuvidan 9 to‘g‘ri javob va 6 unknown; ataylab yozilgan 12 yangi shakldan 9 to‘g‘ri va 3 unknown. Dalillar: `kelvani2/raw_fresh3.jsonl`, `kelvani2/table_fresh3.md`, `kelvani2/fresh3_summary.json`.

Oldingi fresh test: 20 qator — 13 `correct`, 1 `wrong`, 3 answerable unknown, 3 `correct_rejection`; 14 yangi jumladan 12 to‘g‘ri. Oradagi fresh2 esa 48 savolda 33 nomoslik bilan regressiya bo‘ldi va yashirilmadi.

## 1. Egasining maqsadi va asosiy g‘oyasi

Kristal quyidagi tamoyillarga intiladi:

- Oddiy CPU’da ishlash; CUDA/GPU’ga bog‘liq bo‘lmaslik.
- Biror tilning so‘z ro‘yxati, qo‘shimchasi yoki grammatikasi kodga yozilmasligi.
- Har qanday tilni misollardan, noldan o‘rganish.
- Faqat o‘qigan haqiqiy ma’lumotga tayanish; bilmasa rad etish, to‘qimaslik.
- Javobni tayyor matndan ko‘chirish emas, o‘rganilgan qolip va uyachalardan yangidan yaratish.
- Ma’lumotni kamida uch o‘tishda ko‘rish: A birliklar, B klasslar, C klasslar qayta yozilgan oqim va yana birliklar.
- Yangi ma’lumot uchun butun modelni qayta o‘qitmaslik.
- Har javobda xotiraning faqat kerakli qismini faollashtirish.
- Til bilimi va faktlarni bir xotira ichida saqlash; fakt `(qolip, ega) -> qiymat/tarix` uyachasi.
- Keyingi bosqichlar: boshqa tillar va tarjima, undan keyin dasturlash.
- Amaliy yo‘l: o‘zbekcha toza dialog, so‘ng o‘zbek Vikipediya faktlarini xuddi shu xotirada o‘qish va o‘zbekcha yangi javob yaratish.

**Maqsad va joriy realizatsiya aynan bir narsa emas.** Stream va dialog uyachalari bitta `KristalModel` obyektida, ammo fizik jihatdan alohida indekslarda. Yagona universal xotira, har qanday til va to‘liq uch o‘tishli semantik o‘rganish hali isbotlanmagan.

## 2. Qat’iy qoidalar

### Mumkin

- Sarlavha, qator turi, bosqich, tinish belgisi kabi ma’lumot formatlari.
- Chastota, bashorat, siqish, taqsimotiy o‘xshashlik, anti-unification, hash-jadval, graf yoki sanash kabi umumiy usullar.
- Gipotezalarni dialog javoblarida sinab tanlash.
- Birlik va slot chegaralarini kuzatilgan farqlardan olish.
- Ma’lumotdan o‘lchangan yoki aniq asoslangan chegaralar.

### Mumkin emas

- Kelvani, VZ, o‘zbek yoki boshqa til so‘zlarini model kodiga yozish.
- Qo‘lda savol so‘zlari ro‘yxati, suffiks jadvali yoki sintaktik rol ro‘yxati.
- `len(gap) == 4` yoki “3-tokenning 0-o‘rni ega” kabi qattiq gap shakli.
- Yangi testga moslab maxsus token yoki maxsus tarmoq qo‘shish.
- Testni o‘qitish va yana shu testni yakuniy baho deb ko‘rsatish.
- Bo‘sh natijani bilmayish bilan birlashtirish.
- O‘lchanmagan yaxshilanishni e’lon qilish.

Kodga slotlar va pozitsiyalar umumiy ma’lumot strukturasi sifatida kerak; taqiq — ma’lum bir gap uzunligi yoki grammatik rolga oldindan biriktirilgan pozitsiya.

## 3. Fayl va modul arxitekturasi

| Fayl | Vazifasi |
|---|---|
| `oqim.py` | `learn`, `evaluate`, `calibrate`, `update`, `ask`, `stream-eval`, `audit` CLI buyruqlari; modelni pickle’da saqlaydi. |
| `kristal/types.py` | `Fact`, `Example`, `Prediction`, atom va token tiplari. `answerable=False` rad etilishi kerakli testni belgilaydi. |
| `kristal/io.py` | JSONL o‘qish, Unicode tokenizatsiya, JSON yozish va korpus lug‘atini olish. `answer: null` — noma’lum javob. |
| `kristal/patterns.py` | Needleman–Wunsch tekislash, ketma-ketlik anti-unification, o‘zgaruvchan slotli qoliplar, qolip qazish. |
| `kristal/history.py` | Vaqtli `Cell`, `last/previous/first/majority`, `SchemaStore`, ega/qiymat hash-indekslari, ro‘yxat tartibi va bog‘lovchi topish. |
| `kristal/dialogue.py` | Savol–javob–fakt bog‘lanishi gipotezalari, CV, choice/ha-yo‘q, javob yaratish, bo‘sh natija, rad etish, munosabat anchor-indeksi. |
| `kristal/stream.py` | A/B/C: takroriy juft birliklari, BIC taqsimotiy klasslar, klass oqimini qayta kristallash, keyingi birlik bashorati. |
| `kristal/calibration.py` | PAVA/isotonic monoton kalibratsiya va xom hamda monoton jadval. |
| `kristal/model.py` | Stream va dialogni bir modelga yig‘ish, inkremental fakt, vaqtga rioya qilgan baholash, development kalibratsiyasi. |
| `kristal/audit.py` | Haqiqiy `grep -F -w` va AST orqali token/uzunlik/indeks auditi. |
| `tests/` | Abstrakt regressiya testlari va generatorlar. |
| `tools/replay_critical.py` | Xom JSONL bashoratlar. |
| `tools/compare_key.py` | Oldindan yozilgan kalit bilan qator-ma-qator solishtirish. |
| `tools/run_abstract.py` | Abstrakt train/development/test hisobotini qayta yaratish. |
| `kelvani2/` | VZ grammatikasi, 294 qatorlik korpus, ishlatilgan va fresh testlar, modellar, xom natijalar. |
| `critical/`, `independent*/` | Oldingi abstrakt mustaqil sinovlar; ular yangi yakuniy baho uchun qayta ishlatilmaydi. |

## 4. Ma’lumot oqimi

1. JSONL `fact` va `qa` qaydlari ordinal vaqt bilan o‘qiladi.
2. `KristalModel.learn` fakt, savol va javob tokenlarini `ThreePassStream`ga beradi.
3. Dialog induktori faktlardan va savollardan alohida qolip nomzodlarini qaziydi.
4. Har savol qolipi ichida javob qoliplari qaziladi; turli slot chegaralari saqlanadi.
5. `(savol qolipi, javob qolipi, fakt qolipi, value_slot, constraints, sources, selector)` kombinatsiyalari sinovdan o‘tadi.
6. Tanlangan fakt qolipi `SchemaStore`ga aylanadi. Kalit — value slotdan tashqari slotlar; qiymatlar vaqtli versiyalar.
7. Yangi fakt faqat mos aktiv store’larga qo‘shiladi; merge qoidalari va qoliplar qayta o‘qitilmaydi.
8. Savolda avval eng kam uchraydigan literal-anchor orqali munosabat nomzodlari olinadi, keyin qolip to‘liq moslanadi.
9. Uyacha cheklovida ega yoki tarixiy qiymat hash-indeksi kandidatlarni toraytiradi. Kutilgan xarajat `O(1 + k)`; `k` tekshiriladigan mos kandidatlar.
10. Javob qolipi nusxa slotlari, uyacha qiymatlari va o‘rganilgan bog‘lovchi bilan to‘ldiriladi.
11. Dalil yo‘q bo‘lsa `Prediction(tokens=None)`. Testdagi `answer: null` bilan mos bo‘lsa `correct_rejection`, javob to‘qib yuborilsa `hallucination`.

## 5. Algoritm tafsilotlari

### 5.1 Qolip topish

- Ikki ketma-ketlik standart unit-cost global tekislanadi.
- Teng tokenlar literal, har almashinuv alohida slot.
- Yonma-yon slotlarni kattaroq list-slotga birlashtirish variantlari ham saqlanadi.
- Bitta misol umumiy qolip bo‘la olmaydi; kamida ikki kuzatuv kerak. Bu chastota chegarasi emas, variatsiyani ko‘rishning mantiqiy minimumi.
- Dominance faqat qo‘shimcha literal bor holatda qo‘llanadi. Teng literal, ammo turli slot chegarali qoliplar o‘chirilmaydi; bu VZ’dagi muhim tuzatish edi.
- Slotlar paydo bo‘lish tartibida qayta raqamlanadi. Eski vaqtinchalik indeks orqali ikki slotni birlashtirish xatosi tuzatilgan.

### 5.2 Tarix va hosila uyacha

- `last`: so‘rov vaqtidan oldingi eng yangi versiya.
- `previous`: undan bitta oldingi versiya; kamida ikki versiya kerak.
- `first`: eng eski versiya.
- `majority`: eng ko‘p takrorlangan qiymat; tenglikda eng yangi takror.
- `tarisu` kabi token kodda yo‘q. Javob uyachasi boshqa fakt qolipi `G` va funksiya `f` orqali hosil bo‘ladi.
- Bir bosqichdagi keyingi zid qayd yangi versiya bo‘ladi, shuning uchun tuzatish va tarix saqlanadi.

### 5.3 Savol–javob bog‘lanishi

- Constraint savol slotini fakt slotiga bog‘laydi.
- `copy` manbai savol slotini javobga nusxalaydi.
- `fact` manbai uyacha kaliti yoki tanlangan tarix qiymatini beradi.
- Har savol sloti constraint yoki copy’da ishlatilishi shart. Aks holda model ma’lumotni tashlab, spurious qolip o‘rganishi mumkin.
- Choice/ha-yo‘q javobida copy yo‘q; barcha savol slotlari cheklovda bo‘lishi kerak.

### 5.4 Ro‘yxat va bo‘sh natija

- Bir necha uyacha qiymati o‘rganilgan connector bilan qo‘shiladi.
- Bitta qiymat connector’ni cheklamaydi.
- `first_seen`, `last_seen` va teskari tartiblar dialogda sinalanadi.
- Bo‘sh kuzatuvlar uchun javob slotlari alohida `empty_captures` sifatida o‘rganiladi.
- Bo‘sh javob faqat `SchemaStore.has_evidence` so‘ralgan obyekt o‘tmishda mavjudligini ko‘rsatsa yaratiladi.
- Shu sabab VZ’da `tiva sav moraqq -> sar nulra`, noma’lum `mezo` esa `null/sho`.

### 5.5 Tanlash va rad etish

- Nomzod avval butun guruhi javoblarini qoplashi kerak.
- Leave-one-out paytida connector/order/choice parametrlari qayta o‘rganiladi.
- Teng eng yaxshi gipotezalar saqlanadi; turli javob yoki javob/rad ziddiyati `unknown` beradi.
- Zaiflik: qoliplarning o‘zi barcha train misollardan oldin qazilgani uchun bu CV to‘liq held-out pattern selection emas.
- Confidence hali ishonchli ehtimol emas; ko‘p full-fit/CV muvaffaqiyatlarida 1.0 chiqadi.

### 5.6 Stream A/B/C

- A: eng ko‘p uchraydigan yonma-yon juftni yangi birlikka birlashtirish; bir martalik juftdan birlik yasalmaydi.
- B: keyingi birlik taqsimotlarini BIC parametr tejami va information loss bilan birlashtirish.
- C: birliklar klass ID’lariga almashtirilib, yana kristallanadi.
- `stream.evaluate` A, A+B, A+B+C aniqlik va qamrovini alohida beradi.
- Yangi stream ma’lumoti eski merge qoidalari bilan kodlanib, sanoq qo‘shadi.

## 6. Natijalar: nima o‘lchangan

| Sinov | Natija | Izoh |
|---|---|---|
| Tarixiy o‘zbek Vikipediya tizimi | 299 834 maqola, 1,45 mln fakt; 37 savolda 19 to‘g‘ri, 7 noto‘g‘ri, 11 bilmayman; 5 uydirma savolda 5 rad | Loyiha egasi bergan tarix; joriy kod natijasi emas. Yuqori ishonchda taxminan 69% to‘g‘ri, kalibratsiya yomon. |
| Tarixiy Kelvani-1 | Inson 14/14; birinchi mashina 12/14 | Mashina `tarisu`ni alohida xotira deb saqlab, `risu` tarixidan hosilni topolmagani aytilgan. |
| `critical/` abstrakt test | 11 to‘g‘ri javob + 3 to‘g‘ri rad = 14/14 behavioral | Sun’iy belgilar, tabiiy til emas. |
| `independent_v2/` abstrakt test | 14 to‘g‘ri javob + 4 to‘g‘ri rad = 18/18 behavioral | Post-fix yangi test; tabiiy til emas. |
| VZ birinchi, ishlatilgan test | 0 to‘g‘ri javob, 3 wrong, 15 answerable unknown, 3 to‘g‘ri rad | Dominance, slot raqamlari va bo‘sh natija xatolarini ochdi. |
| VZ fresh yakuniy test | 13 correct, 1 wrong, 3 answerable unknown, 3 correct_rejection | 20 qator; 14 yangi jumladan 12 tasi to‘g‘ri. |

VZ finaldagi to‘rtta nomoslik: `f14` unknown, `f15` noto‘g‘ri `zha`, `f19` unknown, `f20` unknown. Ro‘yxatlar 2/3/4 element bilan yaratildi; `sar nulra` bo‘sh javob noma’lum `null`dan farqlandi.

## 7. Isbotlanmagan narsalar va zaifliklar

- Har qanday tilni noldan o‘rganish isbotlanmagan.
- O‘zbekcha dialog va Vikipediya joriy koddan o‘tmagan.
- VZ’da bir xil `moraqq` shaklidagi polar va wh savollari aralashadi; umumiy `Pattern`/mutual binding clustering yetarli emas.
- O‘qitishda bo‘lmagan fokus tartibiga avtomatik umumlashish yo‘q: `no_supported_relation`.
- `last` va `majority` ba’zi korpuslarda farqlanmaydi; teng gipotezalar `unknown` qaytaradi. Bu xavfsiz, ammo qamrov pasayadi.
- Qolip qazish juftliklar bo‘yicha `O(n²)`; 1,45 mln faktga to‘g‘ridan-to‘g‘ri mos emas.
- Oldingi abstrakt stream o‘lchovlarida B/C A’dan yaxshilanish bermadi; klass umumlashtirish ochiq muammo. VZ’da alohida A/B/C ablatсiya qilinmadi.
- Confidence kalibrlanmagan; PAVA vositasi bor, ammo yetarli mustaqil development bilan sozlanmagan.
- Pattern-level CV sızıntısı mavjud; LOO faqat parametrlar uchun.
- Bo‘sh natija hozir faqat o‘rganilgan `empty_captures` va history evidence bilan; barcha “nol/hech narsa” semantikasini qamramaydi.
- Pickle xavfsizligi: faqat ishonchli lokal model fayllari ochilishi kerak.
- Korpus generatori va testlar sun’iy; ularning yuqori natijalari tabiiy til sifati emas.

## 8. Audit va takrorlash

VZ korpus tokenlari `kristal/` Python kodidan `grep -R -n -F -w` bilan qidirildi: `language_token_hits=[]`. Strukturaviy AST topilmalari `kelvani2/audit.json`da ochiq saqlangan; ular konteyner/indeks amallarini ham ko‘rsatadi, hammasi gap qoidasi emas.

Asosiy komandalar:

```bash
python kelvani2/generate_corpus.py
python oqim.py learn --data kelvani2/train.jsonl --model kelvani2/model_fresh.pkl --report kelvani2/induction_fresh.json
python tools/replay_critical.py kelvani2/model_fresh.pkl kelvani2/fresh_test.jsonl > kelvani2/raw_fresh.jsonl
python tools/compare_key.py kelvani2/raw_fresh.jsonl kelvani2/fresh_key.json kelvani2/table_fresh.md
python -m unittest discover -v
python -m compileall -q oqim.py kristal tools tests kelvani2/generate_corpus.py
```

Fresh testdan keyin model o‘zgartirilmadi. Yangi tuzatish kiritilsa, `fresh_test` ham ishlatilgan bo‘ladi va yana yangi test kaliti kerak.

## 9. Uchinchi raund: selektor, explaining away va fallback

### Selektor konsensusi

`_mark_selector_ambiguity` bir xil savol/javob/fakt bog‘lanishidagi selektorlarning butun o‘qitish guruhi bo‘yicha xatti-harakat vektorini solishtiradi. Vektorlar teng bo‘lsa, bitta selektor tanlanmaydi; `Relation.selector_variants` saqlanadi. Javob vaqtida variantlar turli javob yoki javob/rad bersa `selector_not_identified`. Konsensus bo‘lsa javob `generated_selector_consensus` va ishonch `cv_correct / (support + cv_total)`; full-fit qo‘shimcha ishonch bermaydi. Fresh3’da 16 correct va kalit xatoli 1 wrong konsensus qatori; 4 `selector_not_identified` qaydi bor.

### Explaining away

`_Inducer.induce` savol qoliplarini kichik/aniq guruhlardan umumiyga qarab ko‘radi. Mukammal CV bilan tushuntirilgan, **boshqa javob strukturasi**ga ega aniq qolip misollari umumiy guruhdan chiqariladi. Birinchi fresh2 varianti bir xil bir-tokenli javobli kichik qoliplarni ham chiqarib, umumiy polar/plural dalilni yo‘q qildi. Fresh3 oldidagi tuzatish: bir xil javob qolipidagi kichik nusxalar explaining away qilmaydi. Bu `moraqq` polar/wh aralashuvini qisman yechdi, ammo spurious specific choice qoliplari qolgan.

### Tartib fallback

`Pattern.unordered_matches` pattern literallarini multiset sifatida ayiradi; qolgan tokenlarni slotlarga nisbiy tartibni saqlab, barcha bo‘linish variantlarida joylaydi. `DialogueModel.answer` faqat ordered match umuman bo‘lmaganda fallbackga o‘tadi. Turli capture turli javob bersa rad etadi. Fallback ishonchi ham faqat CV dalilidan; `Prediction.strategy=unordered_fallback` va `evaluation.fallback` alohida hisoblanadi.

Fresh3 fallback: 15 chaqiruv — 9 correct, 0 wrong, 6 unknown. Ataylab yangi 12 shakl: 9 correct, 3 unknown. Fallback barcha yangi shaklni hal qilmaydi.

## 10. Bog‘liqlik xaritasi

```text
JSONL -> kristal/io.py -> Fact/Example -> KristalModel.learn
                                      |-> ThreePassStream (A/B/C)
                                      `-> _Inducer
                                            -> mine_patterns/generalize
                                            -> explaining-away residual groups
                                            -> SchemaStore + Cell history
                                            -> selector equivalence families
                                            -> Relation list + literal anchors

question -> relation anchor -> Pattern.match
                              |-> ordered relations
                              `-> no match: Pattern.unordered_matches
                                                   -> residual slot allocations
relations -> selector variants -> consensus or selector_not_identified
          -> constraints/hash indexes -> rows -> copy/fact/choice/list/empty
          -> Prediction(strategy, confidence, reason)
          -> evaluate_events -> raw rows + fallback/calibration/rejection metrics

tools/replay_critical.py -> raw JSONL
prepared key + raw JSONL -> tools/compare_key.py -> table/mismatches
```

`stream.py` dialog javoblarini hozir boshqarmaydi; u alohida next-unit o‘lchov yo‘li. `calibration.py` faqat `fit_calibrator` chaqirilsa ishlaydi. `audit.py` model semantikasiga ta’sir qilmaydi.

## 11. Foydalanuvchi bilan ishlash uslubi

- Asosiy til: o‘zbek, lotin yozuvi; texnik atamalar zarur joyda inglizcha qoladi.
- Veb-sayt yaratilmaydi; CPU-only Python loyihasi davom ettiriladi.
- Foydalanuvchi halol raqam, xom chiqish, alohida kalit va xato sababini talab qiladi.
- “Hammasi ishlaydi”, “universal”, “yaxshi chiqdi” kabi dalilsiz jumla ishlatilmaydi.
- Kod o‘zgartirilgach yangi tanqidiy test va oldindan kalit; ishlatilgan test final baho emas.
- Kalit xatosi ham model xatosi kabi ochiq yoziladi; eski kalit tahrirlanmaydi.
- VZ yoki o‘zbek tokenlariga maxsus tarmoq qo‘shish taqiqlanadi.
- Foydalanuvchi umumiy tamoyil, bog‘liqlik xaritasi, keyingi mezonlar va saqlangan fayl yo‘llarini kutadi.

## 12. Fresh3 qolgan ochiq muammolar

- `f04`: kalit ro‘yxat tartibi xato; kod `gisa ul kemu`, kalit `kemu ul gisa`. Model xatosi emas, kalit o‘zgartirilmadi.
- `f15/f36`: previous count uchun hayvon/ega slotini almashtiruvchi specific munosabatlar; ordered va fallback ikkalasi ham selector ziddiyatida rad etdi.
- `f22–f24/f43`: inkor va inkorli so‘roq munosabati umumiy shaklda o‘rganilmadi; `no_supported_relation`.
- `f26/f27/f44`: plural presence’da ziddiyatli specific choice qoliplar.
- Demak, fresh3’dagi 31 correct va 3 correct_rejection universal yoki barqaror plural/negation qobiliyatini isbotlamaydi.
