# Qoidalar ma'lumotini lex.uz dan qayta yig'ish

Manba: Yo'l harakati qoidalari, VMQ 172-son, 12.04.2022 — https://lex.uz/docs/-5953883

1. Hujjatni yuklab olish (lotin+rus va lotin+kirill parallel ko'rinishi):
   `curl -L -o ol1.html "https://lex.uz/docs/-5953883?otherlang=1"` va `?otherlang=3` -> `ol3.html`
2. Matn qatorlarini ajratish (bs4 kerak): `lines_ru.json` (ol1), `lines_cry.json` (ol3).
3. `python build_rules_data.py <scripts papkasi> <lex papkasi> ../data` — signs.json va yhq.json.
   Qator chegaralari (1-ILOVA boshlanishi) hujjat o'zgarsa yangilanishi kerak.
4. `python build_cheatsheets.py ../data/cheatsheets.json` — shpargalkalar (qo'lda yozilgan, YHQ bandlari bilan).
5. Serverda: `python manage.py import_rules` (rasmlar saqlanib qoladi).

Rus tarjimasida 3.35, 5.8.7, 5.8.8, 7.1.3, 7.1.4 belgilari yo'q — ilovada o'zbekcha ko'rsatiladi.
