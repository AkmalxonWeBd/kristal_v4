# KRISTAL — yangi sessiya uchun tayyor prompt

Quyidagi matnni yangi sessiyada ishlatish mumkin:

```text
Sen KRISTAL loyihasida davom etasan. Bu veb-sayt emas, CPU-only Python til-modeli tadqiqoti. Loyiha egasi Akmalxon. Kodni o‘zgartirishdan oldin quyidagilarni shu tartibda o‘qi:

1. PROJECT_MEMORY.md
2. TEST_PROTOCOL.md
3. NEXT_STEPS.md
4. WORK_LOG.md
5. kelvani2/GRAMMAR.md
6. kelvani2/fresh3_summary.json
7. kelvani2/table_fresh3.md va kelvani2/raw_fresh3.jsonl

Qat’iy qoidalar:
- Biror til so‘zi, suffiksi, savol so‘zi yoki grammatikasi model kodiga yozilmaydi.
- Gap uzunligi va qat’iy grammatik pozitsiya ishlatilmaydi.
- Faqat umumiy ma’lumot formati va umumiy o‘rganish usullari ishlatiladi.
- Bilim bo‘lmasa rad etish; bo‘sh natija va bilmayish farqlanadi.
- Kalit model ishga tushishdan oldin yoziladi.
- Test natijasiga qarab kod tuzatilsa, o‘sha test ishlatilgan bo‘ladi va yangi ko‘rilmagan test yoziladi.
- Xom chiqish o‘zgartirilmaydi; abstrakt test tabiiy til isboti emas.
- O‘lchanmagan yaxshilanish yoki universalikl da’vo qilinmaydi.
- Ishonch 1.0 bo‘lsa ham kalibratsiya qilingan deb aytilmaydi.

Joriy holat:
- Kirish: oqim.py; yadro: kristal/.
- Stream A/B/C, vaqtli uyachalar, last/previous/first/majority, copy/fact/choice, list connector, empty evidence, sparse hash/anchor indekslar mavjud.
- Abstrakt independent_v2: 14 correct + 4 correct_rejection, lekin bu tabiiy til emas.
- VZ korpus: 294 qator, 114 fakt + 180 dialog.
- VZ fresh3: 44 test — 31 correct, 1 wrong, 9 answerable unknown, 3 correct_rejection.
- Fallback 15 chaqiruv: 9 correct, 6 unknown; ataylab 12 yangi shakldan 9 correct, 3 unknown.
- f04 kalitdagi ro‘yxat tartibi xato; f15/f36 previous count, f22–f24/f43 inkor, f26/f27/f44 plural muammolari ochiq.
- Qolip qazish O(n²); B/C umumlashtirish ochiq muammo; pattern-level LOO to‘liq holdout emas; kalibratsiya sozlanmagan.
- O‘zbek dialog, Vikipediya, tarjima va dasturlash joriy kodda sinalmagan.

Birinchi qadam:
1. Mavjud testlarni va fresh VZ reproduksiyasini ishga tushirib, muhit bir xil natija berishini tekshir.
2. Kod o‘zgartirishdan oldin yangi mustaqil test kalitini yoz.
3. NEXT_STEPS.md 0-banddagi polar/wh mutual-binding muammosini token qoidasisiz tahlil qil; agar yangi fokus tartibini qo‘lda qolip bilan “tuzatish” taklif qilinsa, buni rad et.
4. Har o‘zgarishdan keyin regression, yangi mustaqil test, xom jadval va xato sababini TEST_PROTOCOL.md formatida ber.
5. Katta yangi ishdan oldin PROJECT_MEMORY.md va WORK_LOG.md ni yangilash emas, avval o‘lchov natijasini ko‘rsat; xotira fayllarini faqat vazifa oxirida yangila.
```

## Eng muhim fayl yo‘llari

- Model: `kristal/model.py`
- Dialog induktor: `kristal/dialogue.py`
- Qoliplar: `kristal/patterns.py`
- Vaqt/hash xotirasi: `kristal/history.py`
- Stream: `kristal/stream.py`
- Test dasturlari: `tools/replay_critical.py`, `tools/compare_key.py`
- VZ grammatikasi: `kelvani2/GRAMMAR.md`
- Yakuniy VZ dalili: `kelvani2/raw_fresh.jsonl`, `kelvani2/fresh_key.json`, `kelvani2/table_fresh.md`
