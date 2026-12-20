# Kelvani-2 / VZ — sinov grammatikasi

Bu til faqat Kristal umumiylik sinovi uchun to‘qildi. Tokenlar lotin yozuvida; ularning mavjud tillardagi tasodifiy mosliklari ma’no uchun ishlatilmaydi. Bu fayl modelga o‘qitish ma’lumoti sifatida berilmaydi: model faqat JSONL misollarni ko‘radi.

## 1. So‘z tartibi va bosqichlar

Asosiy tartib **ega–to‘ldiruvchi–fe’l (SOV)**. Dastlabki Kelvani’dagi fe’l–ega–to‘ldiruvchi tartib ishlatilmaydi.

Har qayd `ark <son>` bosqichiga tegishli. JSONLda sarlavha `section` maydonida saqlanadi; bu til qoidasi emas, ma’lumot formati. Har fakt o‘z bosqichida yangi bayonot ekanini bildiruvchi `nai` bilan tugaydi. Keyingi bosqichda faqat o‘zgargan qayd takrorlanadi; o‘zgarmagan fakt qayta yozilmaydi.

## 2. Zamonlar

- Hozirgi holat: yalpoq fe’l — `mora`, `sana`.
- O‘tgan holat: `du-` prefiksi — `dumora`, `dusana`.
- Kelasi reja: `-nne` suffiksi — `moranne`, `sananne`.
- So‘roq `-qq` zamon shaklidan keyin qo‘shiladi: `moraqq`, `dumoraqq`, `sanaqq`, `dusanaqq`.

Dastlabki Kelvani’dagi `-u`, `ta-`, `vi-` ishlatilmaydi.

## 3. Ko‘plik, inkor, savol va ro‘yxat

- Ko‘plik prefiksi `ol-`: `mip` → `ol-mip`.
- Gap inkori fe’ldan keyingi `khi`: `avo emra mora khi nai`.
- Ha/yo‘q savoli fe’ldagi `-qq` bilan boshlanmaydi; fe’lning o‘zi so‘roq shakliga o‘tadi.
- Ijobiy javob `zha`, salbiy javob `khaza`.
- Kim: `sav`; qayer: `lok`; nechta: `nab`; nima: `tsem`.
- Ro‘yxat bog‘lovchisi `ul`: `avo ul beko ul cenu`.
- Bo‘sh, lekin mazmunan mavjud natija: `nulra` — “hech kim”.
- Bilim yetishmagani: `sho` — “bilmayman”. Baholash JSONida `sho` `null` bilan ifodalanadi; `nulra` esa oddiy javob tokeni sifatida qoladi.

Dastlabki Kelvani’dagi `-ri`, `nae`, `to`, `ae`, `mi`, `vel`, `pen`, `e` ishlatilmaydi.

## 4. Sonlar

Bazaviy-6 ko‘rinish:

| Qiymat | VZ |
|---:|---|
| 0 | `nul` |
| 1 | `dra` |
| 2 | `fes` |
| 3 | `gol` |
| 4 | `har` |
| 5 | `iv` |
| 6 | `dra-nul` |
| 7 | `dra-dra` |

`pa ke su mo ni` sonlari ishlatilmaydi.

## 5. Fakt shakllari

Yashash joyi:

```text
<ega> <joy> mora nai
```

Hayvon soni:

```text
<ega> <hayvon> <son> sana nai
```

Bir egada bir hayvon turining yangi soni aytilsa, eski qiymat tarixda qoladi, joriy qiymat yangilanadi. Bir bosqich ichidagi keyingi zid qayd tuzatish hisoblanadi.

## 6. Dialog shakllari

Joriy joy:

```text
Savol: <ega> lok moraqq
Javob: <ega> <joy> mora
```

Oldingi joy:

```text
Savol: <ega> lok dumoraqq
Javob: <ega> <oldingi-joy> dumora
```

Joy bo‘yicha teskari qidiruv:

```text
Savol: <joy> sav moraqq
Javob: sar <ega-1> ul <ega-2> ...
Bo‘sh javob: sar nulra
```

Joy ha/yo‘q savoli:

```text
Savol: <ega> <joy> moraqq
Javob: zha | khaza
```

Joriy hayvon soni:

```text
Savol: <ega> <hayvon> nab sanaqq
Javob: <ega> <hayvon> <son> sana
```

Oldingi hayvon soni:

```text
Savol: <ega> <hayvon> nab dusanaqq
Javob: <ega> <hayvon> <oldingi-son> dusana
```

## 7. O‘qitishda bo‘lmagan, lekin grammatik fokus shakllari

Quyidagi fe’l boshidagi fokus shakllari grammatikada ruxsat etiladi, ammo o‘qitish dialoglarida ataylab berilmaydi:

```text
moraqq lok <ega>
sanaqq nab <ega> <hayvon>
```

Birinchi shakl joriy joyni, ikkinchisi joriy sonni so‘raydi. Ular testda yangi so‘z tartibiga umumlashishni tekshiradi. Model ularni o‘rgana olmasa, bu `sho` emas, javob beriladigan savoldagi xato baholanadi.

## 8. Ro‘yxat tartibi va bo‘sh natija

Ro‘yxat egalarning korpusda ilk tanishtirilish tartibida yoziladi. Joy korpusda biror fakt bilan tanilgan, ammo so‘rov vaqtida unda hech kim qolmagan bo‘lsa `sar nulra` kerak. Joy yoki ega korpusda umuman tanish bo‘lmasa `sho` kerak. Tarixda faqat bitta qiymat bor egaga “oldingi qiymat” so‘ralganda ham `sho` kerak.

## 9. Uchinchi raunddagi inkor, ko‘plik va kelasi shakllar

Inkorli ha/yo‘q savoli `khi-qq` bilan yoziladi:

```text
<ega> <joy> mora khi-qq
Javob: zha — ega o‘sha joyda emas; khaza — ega o‘sha joyda.
```

Kelasi joy va son:

```text
<ega> <joy> moranne nai
<ega> lok moranneqq
Javob: <ega> <joy> moranne

<ega> <hayvon> <son> sananne nai
<ega> <hayvon> nab sananneqq
Javob: <ega> <hayvon> <son> sananne
```

Ko‘plik shaklining mavjudligi:

```text
<ega> ol-<hayvon> sanaqq
Javob: zha | khaza
```

Inkor, ko‘plik va kelasi zamon uchun ham tartib-almashtirilgan fokus shakllari grammatik jihatdan mumkin. Ular faqat zaxira umumlashtirish sinovi sifatida fresh2 testda ishlatiladi.
