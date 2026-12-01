import json, sys
PAIRS = [("Yo'","Йў"),("yo'","йў"),("O'","Ў"),("o'","ў"),("G'","Ғ"),("g'","ғ"),("Sh","Ш"),("sh","ш"),("Ch","Ч"),("ch","ч"),
 ("Ya","Я"),("ya","я"),("Yo","Ё"),("yo","ё"),("Yu","Ю"),("yu","ю"),("Ye","Е"),("ye","е"),("Ts","Ц"),("ts","ц"),
 *[(a,b) for a,b in zip("ABDEFGHIJKLMNOPQRSTUVXYZC","АБДЕФГҲИЖКЛМНОПҚРСТУВХЙЗС")],
 *[(a,b) for a,b in zip("abdefghijklmnopqrstuvxyzc","абдефгҳижклмнопқрстувхйзс")],("'","ъ")]
def cry(s):
    out, i = "", 0
    while i < len(s):
        if s[i] in "Ee" and (i == 0 or not s[i - 1].isalpha()):  # so'z boshida e -> э
            out += "Э" if s[i] == "E" else "э"; i += 1; continue
        for lat, cyr in PAIRS:
            if s.startswith(lat, i): out += cyr; i += len(lat); break
        else: out += s[i]; i += 1
    return out
def T(uz, ru): return {"uz": uz, "ru": ru, "cry": cry(uz)}
def row(value, unit, uz, ru): return {"value": value, "unit": T(unit[0], unit[1]) if unit else None, "label": T(uz, ru)}
KM = ("km/soat", "км/ч"); M = ("metr", "м")
SHEETS = [
 {"slug": "tezlik", "icon": "gauge", "title": T("Ruxsat etilgan tezlik", "Разрешённая скорость"),
  "subtitle": T("Aholi punktlarida, tashqarida va maxsus hollarda", "В населённых пунктах, вне их и в особых случаях"),
  "bands": "78–80", "sections": [
   {"title": T("Aholi punktlarida", "В населённых пунктах"), "rows": [
     row("70", KM, "Aholi punktlarida (umumiy)", "В населённых пунктах (общее)"),
     row("60", KM, "Toshkent, Nukus, viloyat va tuman markazlari, shaharlar", "Ташкент, Нукус, центры областей и районов, города"),
     row("30", KM, "Maktab va bog'chaga 300 metrdan kam masofada (belgi bo'lsa)", "Ближе 300 м к школе и детсаду (при наличии знаков)"),
     row("20", KM, "Turar joy dahalari va hovlilar", "Жилые зоны и дворовые территории")]},
   {"title": T("Aholi punktlaridan tashqarida", "Вне населённых пунктов"), "rows": [
     row("100", KM, "Yengil avtomobil, 3,5 t gacha yuk avtomobili", "Легковые, грузовые до 3,5 т"),
     row("90", KM, "Shaharlararo avtobus va mikroavtobus", "Междугородние автобусы и микроавтобусы"),
     row("80", KM, "Boshqa avtobuslar, tirkamali yengil avtomobil, mototsikl, 3,5 t dan ortiq yuk", "Прочие автобусы, легковые с прицепом, мотоциклы, грузовые свыше 3,5 т"),
     row("70", KM, "Tirkamali yuk avtomobili", "Грузовые с прицепом")]},
   {"title": T("Har qanday yo'lda", "На любых дорогах"), "rows": [
     row("60", KM, "Yukxonasida odam tashiyotgan yuk avtomobili", "Грузовые, перевозящие людей в кузове"),
     row("60", KM, "Bolalar guruhini tashiyotgan transport", "Перевозка организованных групп детей"),
     row("50", KM, "Shatakka olgan transport vositasi", "Транспорт, буксирующий механическое ТС")]}]},
 {"slug": "toxtash", "icon": "ban", "title": T("To'xtash taqiqlangan masofalar", "Где запрещена остановка"),
  "subtitle": T("Qayerdan necha metr ichida to'xtab bo'lmaydi", "За сколько метров нельзя останавливаться"),
  "bands": "91–92", "sections": [
   {"title": T("To'xtash taqiqlanadi", "Остановка запрещена"), "rows": [
     row("10", M, "Piyodalar o'tish joyidan oldin", "Перед пешеходным переходом"),
     row("10", M, "Velosiped yo'lkasi bilan kesishuvdan oldin", "Перед пересечением с велодорожкой"),
     row("15", M, "Bekat va yo'nalishli transport to'xtash joyidan (oldin va keyin)", "От остановки маршрутных ТС (до и после)"),
     row("30", M, "Kesishayotgan qatnov qismi chetigacha (chorrahada)", "До края пересекаемой проезжей части (перекрёсток)"),
     row("30", M, "Qayrilib olish joyidan (oldin va keyin)", "От места разворота (до и после)"),
     row("3", M, "To'xtagan avtomobil bilan sidirg'a chiziq orasi bundan kam bo'lsa", "Если до сплошной линии остаётся меньше"),
     row("100", M, "Ko'rinish shundan kam bo'lgan do'nglik va xavfli burilishlarda", "Видимость меньше — у переломов профиля и опасных поворотов")]},
   {"title": T("To'xtab turish taqiqlanadi", "Стоянка запрещена"), "rows": [
     row("50", M, "Temir yo'l kesishmasining ikkala tomonida", "С обеих сторон железнодорожного переезда")]}]},
 {"slug": "avariya-belgisi", "icon": "triangle", "title": T("Avariya to'xtash belgisi", "Знак аварийной остановки"),
  "subtitle": T("Belgi transportdan qancha masofaga qo'yiladi", "На каком расстоянии выставляется знак"),
  "bands": "51", "sections": [
   {"title": T("Kamida", "Не менее"), "rows": [
     row("15", M, "Aholi punktida", "В населённом пункте"),
     row("30", M, "Aholi punktidan tashqarida", "Вне населённого пункта")]}]},
 {"slug": "shatakka-olish", "icon": "link", "title": T("Shatakka olish", "Буксировка"),
  "subtitle": T("Ulagich uzunligi, umumiy chegara va tezlik", "Длина сцепки, общая длина и скорость"),
  "bands": "80, 144–145", "sections": [
   {"title": T("Masofa va chegaralar", "Расстояния и ограничения"), "rows": [
     row("4–6", M, "Egiluvchan ulagich bilan avtomobillar orasidagi masofa", "Расстояние при гибкой сцепке"),
     row("≤ 4", M, "Qattiq ulagich bilan", "При жёсткой сцепке"),
     row("≤ 20", M, "Ikki avtomobil va ulagichning umumiy uzunligi", "Общая длина двух ТС со сцепкой"),
     row("50", KM, "Shatakka olgandagi eng yuqori tezlik", "Максимальная скорость при буксировке")]}]},
 {"slug": "yuk-gabarit", "icon": "box", "title": T("Yuk va gabarit o'lchamlari", "Груз и габариты"),
  "subtitle": T("Qachon belgi va kelishuv kerak bo'ladi", "Когда нужны знак и согласование"),
  "bands": "163–164", "sections": [
   {"title": T("\"Katta o'lchamli yuk\" belgisi kerak, agar yuk chiqib tursa", "Знак «Крупногабаритный груз», если груз выступает"), "rows": [
     row("> 1", M, "Old yoki orqa tomonga", "Вперёд или назад"),
     row("> 0,4", M, "Yon tomonga (gabarit chetidan)", "В сторону (от края габарита)")]},
   {"title": T("DYHXX bilan kelishish kerak, agar", "Нужно согласование с ГБДД, если"), "rows": [
     row("> 2,55", M, "Eni (refrijerator va izotermik kuzov — 2,6 m)", "Ширина (рефрижератор и изотерм. кузов — 2,6 м)"),
     row("> 4", M, "Balandligi (yo'l sathidan)", "Высота (от дороги)"),
     row("> 12", M, "Yakka avtomobil uzunligi", "Длина одиночного ТС"),
     row("> 20", M, "Avtopoyezd uzunligi", "Длина автопоезда"),
     row("> 2", M, "Yuk old yoki orqa nuqtadan chiqib tursa", "Груз выступает спереди или сзади")]}]},
]
for i, s in enumerate(SHEETS): s["order"] = i + 1
json.dump({"source": "Yo'l harakati qoidalari (VMQ 172, 12.04.2022) — bandlar har shpargalkada ko'rsatilgan", "sheets": SHEETS},
          open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
print(len(SHEETS), "shpargalka;", cry("Ruxsat etilgan tezlik, o'tish joyi"))
