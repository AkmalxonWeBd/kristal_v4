# KRISTAL — majburiy sinov protokoli

## 1. Test ma’lumoti va kalit

1. Har kod o‘zgarishidan keyin masala shartiga qarab yangi tanqidiy test yoziladi.
2. Test kodga qarab emas, grammatika yoki vazifa semantikasiga qarab yoziladi.
3. Kalit **model ishga tushirilishidan oldin** alohida faylga yoziladi.
4. Kalitda har savol uchun ID, kutilgan tokenlar yoki `null`, test turi va yangi jumla talabi bo‘ladi.
5. Test quyidagilarni imkon qadar qamraydi:
   - boshqa so‘z tartibi;
   - boshqa gap/ega/qiymat uzunligi;
   - ko‘rilmagan kombinatsiya;
   - 2, 3, 4 elementli ro‘yxat;
   - oldingi qiymat;
   - zid yangilanish va keyingi tuzatish;
   - oldin yangi fakt, keyin savol;
   - bo‘sh natija;
   - noma’lum obyekt;
   - ha/yo‘q;
   - o‘qitishda bo‘lmagan yangi savol shakli.
6. Yangi jumla yaratish talabi qilish uchun test javobining aynan train korpusida yo‘qligi tekshiriladi; savol-javob qatorini train/test bo‘yicha qidirish tavsiya etiladi.

## 2. Ishlatilgan to‘plam

- Model yoki heuristik test natijasiga qarab o‘zgartirilsa, o‘sha to‘plam **ishlatilgan** deb belgilanadi.
- Uni debugging uchun qayta ishlatish mumkin, ammo yakuniy baho emas.
- Tuzatishdan keyin yangi, ko‘rilmagan test va yangi kalit yoziladi.
- Eski kalitdagi xato yashirilmaydi; fayl o‘zgartirilmaydi va xato hisobotda ko‘rsatiladi.
- Korpus generatoridagi semantik xato ham hisobotga yoziladi.

## 3. Train, development, final test

- Train: qolip va uyacha o‘rganish.
- Development: gipoteza yoki kalibratsiya tanlash.
- Final test: faqat bir marta yakuniy baho.
- Gold test javoblari xotiraga qo‘shilmaydi.
- Testdagi yangi faktlar vaqt tartibida qo‘shilishi mumkin; keyingi fakt oldingi savolga oqmaydi.
- Final testda kalibratsiya o‘qitilmaydi.

## 4. Bo‘sh natija va bilmayish

- `null` yoki tilga xos test belgisi `sho`: bilim/dalil yetishmaydi.
- Masalan `sar nulra`: so‘ralgan obyekt tanish, ammo natija to‘plami bo‘sh.
- Bo‘sh natija answerable javob; `null` correct rejection.
- Noma’lum obyekt avtomatik bo‘sh to‘plam deb baholanmaydi.
- Javobsiz savolda har qanday token javobi `hallucination`.

## 5. Bajarish va xom dalil

Namuna:

```bash
python oqim.py learn --data TRAIN.jsonl --model MODEL.pkl --report INDUCTION.json
python tools/replay_critical.py MODEL.pkl TEST.jsonl > RAW.jsonl
python tools/compare_key.py RAW.jsonl KEY.json TABLE.md
python -m unittest discover -v
python -m compileall -q oqim.py kristal tools tests
```

- `RAW.jsonl` qo‘lda tahrirlanmaydi.
- `compare_key.py` model javobini o‘zgartirmaydi; faqat kalit bilan solishtiradi.
- Hisobot raqamlari xom qatorlardan sanaladi.

## 6. Yakuniy hisobot formati

Har vazifa javobida to‘liq:

### a) Korpus va savollar

- Grammatika yoki ma’lumot sharti.
- O‘qitish korpusining har bir qatori.
- Test fakt va savollarining har bir qatori.
- Fayl hajmi juda katta bo‘lsa ham saqlangan yo‘l va xom fayl ko‘rsatiladi; foydalanuvchi to‘liq matn talab qilsa qisqartirilmaydi.

### b) Kalit

- ID bo‘yicha barcha kutilgan javoblar.
- Bo‘sh natija va `null` farqi.
- Kalit oldindan yozilgani aytiladi.

### c) Xom chiqish

- Barcha stdout qatorlari o‘zgartirilmasdan.

### d) Jadval

| Savol | Kalit | Kod javobi | To‘g‘ri / noto‘g‘ri / to‘g‘ri rad etish |
|---|---|---|---|

Javob beriladigan `unknown` — noto‘g‘ri yoki alohida “javob berilmadi”, lekin correct emas. `null` kutilgan joyda `null` — to‘g‘ri rad etish.

### e) Xatolar

Har xato uchun:

- savol va kutilgan/haqiqiy javob;
- qaysi funksiya yoki qaysi ma’lumot qarori sabab;
- tuzatildi yoki tuzatilmadi;
- tuzatilgan bo‘lsa yangi mustaqil test ID’si.

### f) Sinalmaganlar

- Tillar, korpuslar, miqyos, kalibratsiya va qolgan cheklovlar ochiq yoziladi.
- Ishga tushirilmagan narsa “sinalmadi” deb belgilanadi.

### g) Fayllar

- O‘zgargan source, data va hisobot fayllari.
- Asosiy funksiyalar saqlangan yo‘llar.

## 7. Da’vo intizomi

- “Hammasi ishlaydi”, “universal”, “o‘zbek ishlaydi” kabi umumiy da’vo yo‘q.
- Raqam faqat joriy jadvaldan olinadi.
- Abstrakt test tabiiy til isboti emas.
- LOO full pattern holdout emasligi aytiladi.
- Confidence kalibrlanmagan bo‘lsa, 1.0 ehtimol sifatida talqin qilinmaydi.
- B/C yaxshilanmasa, natija yashirilmaydi.
