# KRISTAL — tartiblangan keyingi ishlar

Har band uchun “tugadi” mezoni oldindan belgilangan. Test qoidasi `TEST_PROTOCOL.md` da; yangi tuzatishdan keyin yangi ko‘rilmagan to‘plam shart.

## 0. Fresh3’dan qolgan specific-choice va inkor muammolari

**Holat:** explaining away va unordered fallback qo‘shildi, ammo fresh3’da `f15/f36` previous count, `f22–f24/f43` inkor, `f26/f27/f44` plural presence xato yoki unknown. `f04` kalit xatosi alohida.

**Ish:** munosabat tanlashda savol slotlarini aynan qanday ishlatishi va answer/fact binding sifatini kuchaytirish; inkor faktlarini positive store’dan ajratib, dialogdagi ha/yo‘q xatti-harakati bilan bog‘lash; plural uchun literal-animalga qotgan spurious store’larni umumiy evidence bilan explaining away qilish. VZ tokenlariga maxsus tarmoq qo‘shmang.

**Tugadi:** fresh3’dan farqli, kamida 40 savollik fresh4 kaliti oldindan yoziladi. Unda ordered/unordered inkor, plural, previous count, polar, empty/unknown bo‘ladi. Har xato funksiya bilan izohlanadi; fallback correct/wrong/unknown alohida. Eski fresh3 final dalil sifatida qayta ishlatilmaydi.

## 0.1. Selektor konsensusining statistik kalibratsiyasi

**Ish:** selector variantlari konsensus bergan javoblarni alohida development’da baholash; CV-only formula’ni kalibrlangan ehtimol deb atamaslik.

**Tugadi:** consensus, unique-selector va unordered fallback uchun alohida confidence bin, coverage va xato jadvali. Development final test bilan aralashmaydi.

## 0.2. Fresh2 regressiyasini unit-testga aylantirish

**Ish:** kichik abstrakt korpusda bir xil answer-shaklli specific qoliplar umumiy dalilni o‘chirmasligi va selector konsensus/ziddiyat holatlarini regression bilan mahkamlash.

**Tugadi:** kamida uch test: different-answer explaining away, same-answer evidence preservation, selector disagreement rejection. Testlar oldindan kutilgan output bilan va VZ tokensiz.

## 1. O‘zbekcha toza dialog korpusida sinov

**Ish:** kichik, tekshirilgan o‘zbekcha dialog+fakt korpusi yaratish; o‘zbekcha kalitni grammatik mutaxassis yoki ikki mustaqil o‘quvchi bilan tekshirish; kodga so‘z/suffiks ro‘yxati kiritmaslik.

**Tugadi:** alohida train/development/test; kamida joriy holat, oldingi holat, teskari qidiruv, ro‘yxat, bo‘sh natija, ha/yo‘q, noma’lum va incremental fakt turlari bor. Xom javoblar, xato tahlili va kalibratsiya jadvali saqlanadi. “O‘zbek ishlaydi” faqat shu ko‘rilmagan jadval bilan aytiladi.

## 2. `O(n²)` qolip qazishni masshtablash

**Ish:** barcha juftlarni solishtirish o‘rniga rare-token inverted index, LSH yoki MDL asoslangan kandidat guruhi; bir xil natijani kichik korpusda brute-force bilan solishtirish.

**Tugadi:** katta sintetik korpusda vaqt/xotira grafigi; kichik korpusda brute-force va tez yo‘lning qoliplari ekvivalentligi yoki farqi hisobot qilinadi; millionlar fakt uchun barcha juftlik sikli yo‘q. Sun’iy tezlik da’vosi o‘lchovsiz yozilmaydi.

## 3. Ishonch kalibratsiyasi

**Ish:** pattern selection’ni ham fold ichiga olish; development’ni train va final testdan ajratish; PAVA’ni faqat development’da o‘qitish; answered va rejection kalibratsiyasini ajratish.

**Tugadi:** ko‘rilmagan testda confidence bin, `n`, observed accuracy, monoton fit, Brier/ECE va coverage-risk grafigi bor. 1.0 confidence avtomatik “ishonchli” deb atalmaydi. Kalibratsiya final testda o‘qitilmaydi.

## 4. Klass umumlashtirishni o‘lchash

**Ish:** A, A+B, A+B+C uchun bir xil held-out stream; class soni, class entropy, coverage, accuracy va fallback chastotasi; BIC alternativalarini development’da solishtirish.

**Tugadi:** kamida ikki to‘qima tartibli korpus va bir o‘zbek korpusda jadval bor. B/C yaxshilanmasa ham bu natija saqlanadi; faqat yaxshi korpus tanlab olinmaydi.

## 5. Bo‘sh natija va bilim qo‘shish semantikasini kengaytirish

**Ish:** empty/none/zero/not-known holatlarini umumiy evidence modeliga kiritish; yangi qolip eski qolipga zid bo‘lganida history va correction saqlanishi; qo‘shimcha birlik qazish talab qiladigan yangi tokenlar.

**Tugadi:** yangi kunfaktlari qo‘shilganda qayta o‘qitishsiz joriy/previous/inverse/empty/unknown testlar; noma’lum obyekt empty deb qaytmaydi; xotiradagi versiyalar va yangi merge qoidalari hisobotlanadi.

## 6. Vikipediya faktlarini shu xotiraga o‘tkazish

**Ish:** avval kichik o‘zbek maqola to‘plami, so‘ng bosqichma-bosqich katta dump; xom matn saqlanmasdan strukturaviy indeks hajmi va so‘rov vaqti o‘lchanadi.

**Tugadi:** ma’lum maqola to‘plamidan chiqarilgan fakt soni, yangi/konflikt versiyalar, ko‘rilmagan o‘zbek savollarda to‘g‘ri/noto‘g‘ri/rad jadvali va kalibratsiya mavjud. Eski 19/7/11 natija yangi kodniki deb yozilmaydi.

## 7. Tarjima

**Ish:** juft til korpusida birlik/klass va uyacha moslashuvi; tarjima uchun alohida qat’iy grammatika yozmaslik; avval kichik sun’iy juft til, keyin o‘zbek–boshqa til.

**Tugadi:** ko‘rilmagan gaplarda qiyosiy baseline va Kristal natijasi, qat’iy kalit yoki inson bahosi, xato turlari saqlanadi. Fakt-savol modeli tarjima qobiliyati bor deb oldindan da’vo qilinmaydi.

## 8. Dasturlash bilimi

**Ish:** dastur–xatti-harakat–test misollari; kodni qiymat/emir oqimi sifatida o‘rganish; xavfsiz sandbox; avval juda kichik sun’iy dasturlar.

**Tugadi:** ko‘rilmagan dastur testlari bajariladi, noto‘g‘ri bajariladigan javob to‘g‘ri deb belgilanmaydi, resurs cheklovi va xavfsizlik hisobotlanadi. Bu bosqich tarjima va masshtab muammolaridan keyin.
