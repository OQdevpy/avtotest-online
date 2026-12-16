// O‘zbek lotin → yangi lotin alifbosi (OʻRQ–1184): o‘ → ö, g‘ → ğ, sh → ş, ch → ç.
// frontend/src/utils/newLatin.js bilan bir xil qoidalar. Bazada eski lotin
// saqlanadi — admin'da ÖZ faqat ko'rish rejimi (UZ matnidan o'giriladi).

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

export function toNewLatin(text) {
  if (typeof text !== 'string' || !text) return text;
  return RULES.reduce((value, [pattern, letter]) => value.replace(pattern, letter), text);
}

// HTML'da faqat matn o'giriladi — teg, rasm yo'li va havolalar (src="…/shapka.png") tegilmaydi.
export function toNewLatinHtml(html) {
  if (typeof html !== 'string' || !html) return html;
  const doc = new DOMParser().parseFromString(`<body>${html}</body>`, 'text/html');
  const walker = doc.createTreeWalker(doc.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    node.nodeValue = toNewLatin(node.nodeValue);
  }
  return doc.body.innerHTML;
}

export const PREVIEW_LANG = 'uzn';
export const PREVIEW_NOTICE = "ÖZ — faqat ko'rish rejimi: matnlar UZ dan avtomatik o'girilgan. Tahrirlash uchun UZ ni tanlang.";
