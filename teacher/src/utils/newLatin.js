// O‘zbek lotin → yangi lotin alifbosi (OʻRQ–1184-son Qonun, 21.10.2026):
// o‘ → ö, g‘ → ğ, sh → ş, ch → ç. "ng" o‘zgarmaydi (n va g alohida yoziladi),
// tutuq belgisi (’) saqlanadi. "Is’hoq" kabi so‘zlarda s va h orasida tutuq bor —
// ular ş ga aylanmaydi. Bazada eski lotin saqlanadi, ilova ko‘rsatishda o‘giradi.

const MARK = "[‘'ʻ`’ʼ´]";
const RULES = [
    [new RegExp(`O${MARK}`, 'g'), 'Ö'],
    [new RegExp(`o${MARK}`, 'g'), 'ö'],
    [new RegExp(`G${MARK}`, 'g'), 'Ğ'],
    [new RegExp(`g${MARK}`, 'g'), 'ğ'],
    [/S[hH]/g, 'Ş'],
    [/sh/g, 'ş'],
    [/C[hH]/g, 'Ç'],
    [/ch/g, 'ç'],
];

const cache = new Map();

export function toNewLatin(text) {
    if (typeof text !== 'string' || !text) return text;
    let out = cache.get(text);
    if (out === undefined) {
        out = RULES.reduce((value, [pattern, letter]) => value.replace(pattern, letter), text);
        if (cache.size > 20000) cache.clear();
        cache.set(text, out);
    }
    return out;
}

// Til tugmalari: kod → ko‘rinadigan nom
export const LANG_LABELS = { uz: 'UZ', uzn: 'UZ yangi', ru: 'RU', cry: 'CRY' };
