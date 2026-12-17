// Backend manzili (.env dagi VITE_API_URL). Bo'sh bo'lsa — admin panel bilan
// bir domen/port (nginx /api va /media ni backendga uzatadi).
export const BACKEND_URL = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '');

// Asosiy API manzili
const API_BASE = `${BACKEND_URL}/api/v1`;

// Media fayl (rasm/audio) manzili: `images/1.png` → `<backend>/media/images/1.png`
export function mediaUrl(path) {
  return `${BACKEND_URL}/media/${String(path).replace(/^\/+/, '')}`;
}

// Tokenlarni boshqarish — access xotirada (o'zgaruvchida), refresh localStorage'da
let accessToken = null;
let refreshPromise = null;

export function setTokens({ access, refresh }) {
  accessToken = access;
  if (refresh) localStorage.setItem('avtotest_refresh', refresh);
}

export function clearTokens() {
  accessToken = null;
  localStorage.removeItem('avtotest_refresh');
}

export function getRefreshToken() {
  return localStorage.getItem('avtotest_refresh');
}

export function getAccessToken() {
  return accessToken;
}

// Token yangilash (mutex bilan bir vaqtda faqat bitta so'rov ketadi)
export async function refreshAccessToken() {
  const refresh = getRefreshToken();
  if (!refresh) return false;

  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    try {
      const res = await fetch(`${API_BASE}/auth/token/refresh/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh }),
      });
      if (!res.ok) {
        clearTokens();
        return false;
      }
      const data = await res.json();
      setTokens({ access: data.access, refresh: data.refresh || refresh });
      return true;
    } catch {
      clearTokens();
      return false;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

// Asosiy fetch wrapper — JWT bearer header qo'shadi, 401 da token yangilaydi
async function apiFetch(url, options = {}) {
  // Agar access token xotirada bo'lmasa, lekin refresh token bo'lsa — oldindan yangilaymiz
  if (!accessToken && getRefreshToken()) {
    await refreshAccessToken();
  }

  const fullUrl = url.startsWith('http') ? url : `${API_BASE}${url}`;
  
  const headers = { ...options.headers };
  if (accessToken) {
    headers['Authorization'] = `Bearer ${accessToken}`;
  }
  if (!(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  let response = await fetch(fullUrl, { ...options, headers });

  // 401 — token eskirgan bo'lsa, yangilashga urinib ko'ramiz
  if (response.status === 401 && getRefreshToken()) {
    const refreshed = await refreshAccessToken();
    if (refreshed && accessToken) {
      headers['Authorization'] = `Bearer ${accessToken}`;
      response = await fetch(fullUrl, { ...options, headers });
    }
  }

  return response;
}

// --- Telegram orqali kirish (parol yo'q) -------------------------------------
// start → shef telefonida botga kontaktini yuboradi → status "verified" → claim.

async function authPost(url, body) {
  const res = await fetch(`${API_BASE}${url}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.detail || `Xato: ${res.status}`);
    err.code = data.code || (res.status === 403 ? 'device_limit' : null);
    err.status = res.status;
    throw err;
  }
  return data;
}

export function startTelegram() {
  return authPost('/auth/telegram/start/', { lang: 'uz' });
}

export async function telegramStatus(token) {
  const res = await fetch(`${API_BASE}/auth/telegram/status/${encodeURIComponent(token)}/`);
  if (!res.ok) return 'pending';
  return (await res.json()).status;
}

export async function claimTelegram(token) {
  const data = await authPost('/auth/telegram/claim/', {
    token, platform: 'web', device_label: 'Admin Panel',
  });
  setTokens(data.tokens);
  return data;
}

// --- Login (telefon) + parol bilan kirish — faqat shef va operator -----------
export async function panelLogin(login, password) {
  const data = await authPost('/auth/panel-login/', { login, password });
  setTokens(data.tokens);
  return data;
}

// Panelga kirgan shef o'z parolini qo'yadi / almashtiradi
export async function getPanelPassword() {
  const res = await apiFetch('/auth/panel-password/');
  if (!res.ok) throw new Error(`Xato: ${res.status}`);
  return res.json();
}

export async function setPanelPassword(password, current) {
  const res = await apiFetch('/auth/panel-password/', {
    method: 'POST',
    body: JSON.stringify(current ? { password, current } : { password }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Xato: ${res.status}`);
  return data;
}

// --- Desktop ilova versiyalari: .exe ni bo'laklab yuklash (nginx 50 MB cheklovi) ---
async function jsonOrThrow(res) {
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `Xato: ${res.status}`);
  return data;
}

export async function desktopStatus() {
  return jsonOrThrow(await apiFetch('/manage/desktop/'));
}

/** `onProgress(yuklangan, jami)`; oxirida serverda `latest.yml` yoziladi. */
export async function uploadDesktopRelease(app, file, onProgress) {
  const start = await jsonOrThrow(await apiFetch('/manage/desktop/uploads/', {
    method: 'POST',
    body: JSON.stringify({ app, file_name: file.name, size: file.size }),
  }));
  const step = start.chunk_size;
  for (let offset = 0; offset < file.size; offset += step) {
    const form = new FormData();
    form.append('offset', String(offset));
    form.append('chunk', file.slice(offset, offset + step), 'chunk');
    let lastError;
    for (let attempt = 0; attempt < 3; attempt += 1) {   // tarmoq uzilsa bo'lak qayta yuboriladi
      try {
        await jsonOrThrow(await apiFetch(`/manage/desktop/uploads/${start.upload_id}/chunk/`, {
          method: 'POST', body: form,
        }));
        lastError = null;
        break;
      } catch (err) {
        lastError = err;
        if (/tartibi/.test(err.message)) break;
        await new Promise((r) => setTimeout(r, 2000));
      }
    }
    if (lastError) throw lastError;
    onProgress?.(Math.min(offset + step, file.size), file.size);
  }
  return jsonOrThrow(await apiFetch(`/manage/desktop/uploads/${start.upload_id}/finish/`, { method: 'POST' }));
}

export async function uploadDesktopBlockmap(app, version, file) {
  const form = new FormData();
  form.append('app', app);
  form.append('version', version);
  form.append('file', file, file.name);
  return jsonOrThrow(await apiFetch('/manage/desktop/blockmap/', { method: 'POST', body: form }));
}

export async function logout() {
  const refresh = getRefreshToken();
  if (refresh) {
    await apiFetch('/auth/logout/', {
      method: 'POST',
      body: JSON.stringify({ refresh }),
    }).catch(() => {});
  }
  clearTokens();
}

export async function fetchJSON(url) {
  const res = await apiFetch(url);
  if (!res.ok) throw new Error(`Fetch xatosi: ${res.status}`);
  return res.json();
}

export async function postJSON(url, data) {
  const res = await apiFetch(url, {
    method: 'POST',
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`Post xatosi: ${res.status}`);
  return res.json();
}

export async function patchJSON(url, data) {
  const res = await apiFetch(url, {
    method: 'PATCH',
    body: JSON.stringify(data),
  });
  if (!res.ok) throw new Error(`Patch xatosi: ${res.status}`);
  return res.json();
}

export async function deleteResource(url) {
  const res = await apiFetch(url, {
    method: 'DELETE',
  });
  if (!res.ok) throw new Error(`Delete xatosi: ${res.status}`);
  if (res.status !== 204) {
    try { return await res.json(); } catch { return null; }
  }
  return null;
}

export async function uploadFile(url, file, fieldName = 'file', extra = {}) {
  const formData = new FormData();
  formData.append(fieldName, file);
  Object.entries(extra).forEach(([k, v]) => { if (v != null && v !== '') formData.append(k, v); });
  const res = await apiFetch(url, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    // Backend sababini ko'rsatamiz (masalan, "Ruxsat etilgan: svg, png, ...")
    let detail = '';
    try {
      const data = await res.json();
      detail = data.detail || Object.values(data).flat().join(' ');
    } catch { /* javob JSON emas */ }
    throw new Error(detail || `Yuklash xatosi: ${res.status}`);
  }
  return res.json();
}
