// Yo'l belgilari ro'yxati (muharrir va belgi tanlash oynasi uchun umumiy) va
// belgi rasmini yuklash yordamchilari.
import { fetchJSON, uploadFile } from '../services/api';

let signsPromise = null;

export function loadSigns() {
  if (!signsPromise) {
    signsPromise = fetchJSON('/manage/rules/signs/').catch(() => { signsPromise = null; return []; });
  }
  return signsPromise;
}

// Belgi rasmi yuklansa/o'chirilsa: keyingi ochilishda ro'yxat yangidan olinadi
export function refreshSigns() {
  signsPromise = null;
}

export const SIGN_IMAGE_EXT = ['svg', 'png', 'webp', 'jpg', 'jpeg'];
const MAX_MB = 5;

/** Fayl mos kelmasa — nima qilish kerakligini aytadigan matn, mos bo'lsa null. */
export function signFileError(file) {
  const ext = (file.name.includes('.') ? file.name.split('.').pop() : '').toLowerCase();
  if (!SIGN_IMAGE_EXT.includes(ext)) {
    return `Bu fayl turi mos emas${ext ? ` (.${ext})` : ''}. SVG, PNG, WEBP yoki JPG tanlang.`;
  }
  if (file.size > MAX_MB * 1024 * 1024) return `Fayl juda katta. ${MAX_MB} MB dan kichik rasm tanlang.`;
  return null;
}

/** Belgi rasmini yuklaydi (manba bilan birga). Xato bo'lsa tushunarli matn bilan Error. */
export async function uploadSignImage(signId, file, credit = '') {
  const err = signFileError(file);
  if (err) throw new Error(err);
  const res = await uploadFile(`/manage/rules/signs/${signId}/image/`, file, 'file', { credit: credit.trim() });
  refreshSigns();
  return res;
}

/** Bufer yoki sudrab tashlangan fayllardan birinchi rasm. */
export function firstImageFile(fileList) {
  return [...(fileList || [])].find((f) => f.type.startsWith('image/') || /\.(svg|png|webp|jpe?g)$/i.test(f.name)) || null;
}
