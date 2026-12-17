// Qoidalar: yo'l belgilari, YHQ boblari/bandlari va shpargalkalarni to'liq boshqarish.
// Matnlar CKEditor bilan (formatlash, matn ichida rasm, 🚦 belgi qo'yish).
import { useEffect, useMemo, useRef, useState } from 'react';
import { fetchJSON, postJSON, patchJSON, deleteResource, uploadFile, mediaUrl } from '../services/api';
import RichEditor, { RichView } from '../components/RichEditor';
import { firstImageFile, refreshSigns, uploadSignImage } from '../utils/signs';
import LangTabs from '../components/LangTabs';
import { inputCls } from '../components/formStyles';

const TABS = [
  { key: 'signs', label: "🚦 Yo'l belgilari" },
  { key: 'text', label: '📖 YHQ matni' },
  { key: 'cheats', label: '⚡ Shpargalkalar' },
];

export default function Rules() {
  const [tab, setTab] = useState('signs');
  return (
    <div className="flex flex-col items-center px-4 py-6">
      <div className="w-full max-w-[1180px] flex flex-col gap-4">
        <div className="flex items-center gap-2 flex-wrap">
          <h1 className="text-xl font-bold text-white mr-4">Qoidalar</h1>
          {TABS.map((t) => (
            <button key={t.key} onClick={() => setTab(t.key)}
              className={`px-4 py-2 rounded-lg text-sm font-semibold ${tab === t.key ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'}`}>
              {t.label}
            </button>
          ))}
        </div>
        {tab === 'signs' && <SignsTab />}
        {tab === 'text' && <TextTab />}
        {tab === 'cheats' && <CheatsTab />}
      </div>
    </div>
  );
}

function Msg({ text }) {
  return text ? <span className="text-sm text-slate-300">{text}</span> : null;
}

/* ───────────────────────── Belgilar ───────────────────────── */

const hasFiles = (e) => [...(e.dataTransfer?.types || [])].includes('Files');
const imageFields = (res) => ({ image: res.image, image_url: res.image_url, image_credit: res.image_credit });

function SignsTab() {
  const [groups, setGroups] = useState([]);
  const [signs, setSigns] = useState([]);
  const [group, setGroup] = useState(null);
  const [q, setQ] = useState('');
  const [noImage, setNoImage] = useState(false);
  const [edit, setEdit] = useState(null);
  // Kartaga sudrab tashlash holati: { [id]: 'over' | 'busy' | 'ok' }
  const [cards, setCards] = useState({});
  const [gridMsg, setGridMsg] = useState(null);
  const setCard = (id, v) => setCards((c) => ({ ...c, [id]: v }));

  const load = async () => {
    const [g, s] = await Promise.all([fetchJSON('/manage/rules/groups/'), fetchJSON('/manage/rules/signs/')]);
    setGroups(g); setSigns(s);
    if (!group && g[0]) setGroup(g[0].id);
  };
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps, react-hooks/set-state-in-effect

  // Fayl noto'g'ri joyga tashlansa brauzer uni ochib, sahifadan chiqib ketmasin
  useEffect(() => {
    const stop = (e) => { if (hasFiles(e)) e.preventDefault(); };
    window.addEventListener('dragover', stop);
    window.addEventListener('drop', stop);
    return () => { window.removeEventListener('dragover', stop); window.removeEventListener('drop', stop); };
  }, []);

  // Rasm yuklandi/o'chirildi: ro'yxat va ochiq muharrir darhol yangilanadi
  const applyImage = (res) => {
    setSigns((list) => list.map((x) => (x.id === res.id ? { ...x, ...imageFields(res) } : x)));
    setEdit((e) => (e?.id === res.id ? { ...e, ...imageFields(res) } : e));
  };

  const dropOnCard = async (sign, file) => {
    setGridMsg(null);
    if (!file) { setCard(sign.id, null); return; }
    setCard(sign.id, 'busy');
    try {
      const res = await uploadSignImage(sign.id, file);
      applyImage(res);
      setCard(sign.id, 'ok');
      setTimeout(() => setCard(sign.id, null), 1800);
      setGridMsg({ ok: true, text: `${sign.code} belgisiga rasm ${sign.image_url ? 'almashtirildi' : "qo'shildi"}.` });
    } catch (e) {
      setCard(sign.id, null);
      setGridMsg({ ok: false, text: `${sign.code}: ${e.message}` });
    }
  };

  const k = q.trim().toLowerCase();
  const list = useMemo(() => signs.filter((s) => (k ? (s.code.startsWith(k) || (s.name_uz || '').toLowerCase().includes(k)) : s.group === group)
    && (!noImage || !s.image_url)), [signs, k, group, noImage]);
  const missing = signs.filter((s) => !s.image_url).length;

  return (
    <div className="flex gap-4 items-start">
      <div className="flex-1 min-w-0 flex flex-col gap-3">
        <div className="flex gap-2 flex-wrap">
          {groups.map((g) => (
            <button key={g.id} onClick={() => { setGroup(g.id); setQ(''); }}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold ${group === g.id && !k ? 'bg-rose-600 text-white' : 'bg-slate-800 text-slate-300'}`}>
              {g.num}. {g.name_uz} ({g.sign_count})
            </button>
          ))}
        </div>
        <div className="flex gap-2 items-center">
          <input className={inputCls} placeholder="Qidirish: raqam yoki nom" value={q} onChange={(e) => setQ(e.target.value)} />
          <label className="flex items-center gap-1 text-xs text-slate-300 whitespace-nowrap">
            <input type="checkbox" checked={noImage} onChange={(e) => setNoImage(e.target.checked)} /> Rasmsiz ({missing})
          </label>
          <button onClick={() => setEdit({ group: group || groups[0]?.id, code: '', name_uz: '', name_ru: '', name_cry: '',
            description_uz: '', description_ru: '', description_cry: '', order: 0, is_active: true })}
            className="px-3 py-2 rounded-md bg-blue-600 text-white text-sm whitespace-nowrap">＋ Belgi</button>
        </div>
        <p className="text-xs text-slate-400">Rasm faylini kerakli belgining ustiga sudrab tashlang, shu zahoti yuklanadi.</p>
        {gridMsg && (
          <div role="status" className={`text-sm px-3 py-2 rounded-md ${gridMsg.ok ? 'bg-emerald-500/10 text-emerald-300' : 'bg-rose-500/10 text-rose-300'}`}>
            {gridMsg.ok ? '✓ ' : ''}{gridMsg.text}
          </div>
        )}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
          {list.map((s) => {
            const st = cards[s.id];
            const frame = st === 'over' ? 'border-blue-400 bg-blue-500/15 ring-2 ring-blue-400/60'
              : st === 'ok' ? 'border-emerald-400 bg-emerald-500/10'
                : edit?.id === s.id ? 'border-blue-500 bg-slate-800' : 'border-slate-700 bg-slate-900/70 hover:border-slate-500';
            return (
              <button key={s.id} onClick={() => setEdit({ ...s })}
                onDragOver={(e) => { if (!hasFiles(e)) return; e.preventDefault(); if (st !== 'over' && st !== 'busy') setCard(s.id, 'over'); }}
                onDragLeave={(e) => { if (st === 'over' && !e.currentTarget.contains(e.relatedTarget)) setCard(s.id, null); }}
                onDrop={(e) => { e.preventDefault(); if (st !== 'busy') dropOnCard(s, firstImageFile(e.dataTransfer.files) || e.dataTransfer.files[0]); }}
                className={`relative flex flex-col items-center gap-1 p-2 rounded-lg border text-white ${frame} ${s.is_active ? '' : 'opacity-50'}`}>
                {s.image_url ? <img src={s.image_url} alt={s.code} className="w-16 h-16 object-contain bg-white rounded" />
                  : <span className="w-16 h-16 flex items-center justify-center rounded border-2 border-dashed border-rose-400 text-rose-300 text-sm font-bold">{s.code}</span>}
                <span className="text-xs text-blue-300 font-bold">{s.code}</span>
                <span className="text-[11px] leading-tight text-center line-clamp-2">{s.name_uz}</span>
                {(st === 'over' || st === 'busy') && (
                  <span className="absolute inset-0 rounded-lg flex items-center justify-center bg-slate-950/75 text-sm font-semibold text-blue-100 pointer-events-none">
                    {st === 'busy' ? 'Yuklanmoqda…' : 'Qo\u2018yib yuboring'}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>
      {edit && <SignEditor key={edit.id || 'new'} sign={edit} groups={groups} onClose={() => setEdit(null)}
        onImage={applyImage} onSaved={(s) => { setEdit(s); load(); }} />}
    </div>
  );
}

/** Belgi rasmi: sudrab tashlash, Ctrl+V yoki fayl tanlash. Yuklash darhol bo'ladi. */
function SignImageField({ sign, onImage }) {
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(null);
  const [credit, setCredit] = useState('');
  const inputRef = useRef(null);
  const saved = !!sign.id;

  const handle = async (file) => {
    if (!file || busy) return;
    if (!saved) { setStatus({ ok: false, text: "Avval belgini saqlang, keyin rasm qo'shing." }); return; }
    setBusy(true); setStatus(null);
    try {
      const res = await uploadSignImage(sign.id, file, credit);
      onImage(res); setCredit('');
      setStatus({ ok: true, text: sign.image_url ? 'Rasm almashtirildi.' : "Rasm qo'shildi." });
    } catch (e) {
      setStatus({ ok: false, text: e.message });
    } finally { setBusy(false); }
  };

  const remove = async () => {
    if (!confirm(`${sign.code} belgisining rasmi o'chirilsinmi?`)) return;
    setBusy(true); setStatus(null);
    try {
      const res = await deleteResource(`/manage/rules/signs/${sign.id}/image/`);
      refreshSigns(); onImage(res);
      setStatus({ ok: true, text: "Rasm o'chirildi." });
    } catch (e) {
      setStatus({ ok: false, text: `Rasm o'chirilmadi: ${e.message}` });
    } finally { setBusy(false); }
  };

  // Ctrl+V: nusxalangan rasm shu belgiga qo'yiladi (izoh matni yoki maydon ichida emas)
  // (har renderda qayta ulanadi — doim joriy holat bilan ishlaydi)
  useEffect(() => {
    const onPaste = (e) => {
      if (e.target?.closest?.('.ck, input, textarea, select, [contenteditable="true"]')) return;
      const file = firstImageFile(e.clipboardData?.files);
      if (file) { e.preventDefault(); handle(file); }
    };
    window.addEventListener('paste', onPaste);
    return () => window.removeEventListener('paste', onPaste);
  });

  return (
    <div className="flex flex-col gap-2">
      <div
        onDragOver={(e) => { if (hasFiles(e)) { e.preventDefault(); if (!dragging) setDragging(true); } }}
        onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false); }}
        onDrop={(e) => { e.preventDefault(); setDragging(false); handle(firstImageFile(e.dataTransfer.files) || e.dataTransfer.files[0]); }}
        className={`relative flex items-center gap-4 p-3 rounded-lg border-2 border-dashed transition-colors ${dragging ? 'border-blue-400 bg-blue-500/10' : 'border-slate-600 bg-slate-800/60'}`}>
        <div className="w-28 h-28 shrink-0 rounded-md bg-white flex items-center justify-center overflow-hidden">
          {sign.image_url
            ? <img src={sign.image_url} alt={`${sign.code} belgisi`} className="w-full h-full object-contain" />
            : <span className="px-2 text-center text-xs text-slate-500">Rasm hali yo&apos;q</span>}
        </div>
        <div className="flex flex-col gap-2 min-w-0 text-sm">
          <p className="text-slate-200 leading-snug">
            {saved
              ? <>Rasmni shu yerga sudrab tashlang yoki nusxalab <kbd className="px-1 rounded bg-slate-700 text-xs">Ctrl+V</kbd> bosing.</>
              : "Rasm qo'shish uchun avval belgini saqlang."}
          </p>
          <div className="flex gap-2 flex-wrap">
            <button type="button" onClick={() => inputRef.current?.click()} disabled={!saved || busy}
              className="px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 font-semibold disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-300">
              {sign.image_url ? 'Boshqa rasm tanlash' : 'Fayl tanlash'}
            </button>
            {sign.image_url && (
              <button type="button" onClick={remove} disabled={busy}
                className="px-3 py-1.5 rounded-md text-rose-300 hover:bg-rose-500/10 disabled:opacity-50">O&apos;chirish</button>
            )}
          </div>
          <span className="text-xs text-slate-400">SVG, PNG, WEBP yoki JPG. Kvadrat, oq yoki shaffof fon.</span>
        </div>
        <input ref={inputRef} type="file" accept=".svg,.png,.webp,.jpg,.jpeg" className="hidden"
          onChange={(e) => { const f = e.target.files?.[0]; e.target.value = ''; handle(f); }} />
        {(dragging || busy) && (
          <div className="absolute inset-0 rounded-lg flex items-center justify-center bg-slate-950/80 font-semibold text-blue-100 pointer-events-none">
            {busy ? 'Yuklanmoqda…' : saved ? 'Qo\u2018yib yuboring, rasm yuklanadi' : 'Avval belgini saqlang'}
          </div>
        )}
      </div>
      <input className={inputCls} placeholder="Rasm manbai, masalan Wikimedia Commons (ixtiyoriy)" value={credit}
        onChange={(e) => setCredit(e.target.value)} disabled={!saved || busy} />
      {sign.image_credit && <span className="text-xs text-slate-400">Hozirgi rasm manbai: {sign.image_credit}</span>}
      {status && (
        <span role="status" className={`text-sm ${status.ok ? 'text-emerald-300' : 'text-rose-300'}`}>
          {status.ok ? '✓ ' : ''}{status.text}
        </span>
      )}
    </div>
  );
}

function SignEditor({ sign, groups, onClose, onSaved, onImage }) {
  const [s, setS] = useState(sign);
  const [lang, setLang] = useState('uz');
  const [msg, setMsg] = useState('');
  const set = (k, v) => setS((p) => ({ ...p, [k]: v }));

  const save = async () => {
    setMsg('');
    try {
      // Rasm va uning manbai alohida (darhol) saqlanadi — bu yerda yuborilmaydi
      const body = { ...s }; delete body.image; delete body.image_url; delete body.image_credit;
      const saved = s.id ? await patchJSON(`/manage/rules/signs/${s.id}/`, body) : await postJSON('/manage/rules/signs/', body);
      refreshSigns();
      setMsg('Saqlandi ✓'); onSaved(saved);
    } catch (e) { setMsg(`Xato: ${e.message} (raqam takrorlanmasin)`); }
  };
  const remove = async () => {
    if (!confirm(`${s.code} belgisi o'chirilsinmi?`)) return;
    await deleteResource(`/manage/rules/signs/${s.id}/`); onClose(); onSaved(null);
  };

  return (
    <div className="w-[480px] shrink-0 sticky top-4 flex flex-col gap-2 p-4 rounded-xl bg-slate-900 border border-slate-700 text-white max-h-[calc(100vh-120px)] overflow-auto">
      <div className="flex justify-between items-center">
        <b>{s.id ? `Belgi ${s.code}` : 'Yangi belgi'}</b>
        <button onClick={onClose} className="text-slate-400" aria-label="Yopish">✕</button>
      </div>
      <div className="flex gap-2">
        <input className={inputCls} placeholder="Raqam (3.1)" value={s.code} onChange={(e) => set('code', e.target.value)} />
        <select className={inputCls} value={s.group} onChange={(e) => set('group', Number(e.target.value))}>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.num}. {g.name_uz}</option>)}
        </select>
      </div>
      {/* Rasm har doim ro'yxatdagi joriy holatdan olinadi (kartaga tashlansa ham yangilanadi) */}
      <SignImageField sign={{ ...s, ...imageFields(sign) }} onImage={onImage} />
      <LangTabs value={lang} onChange={setLang} />
      <input className={inputCls} placeholder="Nomi" value={s[`name_${lang}`] || ''} onChange={(e) => set(`name_${lang}`, e.target.value)} />
      <RichEditor key={`${s.id}-${lang}`} value={s[`description_${lang}`] || ''} signs
        onChange={(html) => set(`description_${lang}`, html)} placeholder="Belgining izohi..." />
      <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={!!s.is_active} onChange={(e) => set('is_active', e.target.checked)} /> Ilovada ko'rinadi</label>
      <div className="flex gap-2 items-center">
        <button onClick={save} className="px-4 py-2 rounded-md bg-green-600 text-white font-semibold">💾 Saqlash</button>
        {s.id && <button onClick={remove} className="px-3 py-2 rounded-md bg-red-700 text-white">🗑</button>}
        <Msg text={msg} />
      </div>
    </div>
  );
}

/* ───────────────────────── YHQ matni ───────────────────────── */

function TextTab() {
  const [chapters, setChapters] = useState([]);
  const [cur, setCur] = useState(null);
  const loadCh = () => fetchJSON('/manage/rules/chapters/').then((c) => { setChapters(c); if (!cur && c[0]) setCur(c[0]); });
  useEffect(() => { loadCh(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className="flex gap-4 items-start">
      <div className="w-[300px] shrink-0 flex flex-col gap-1 max-h-[calc(100vh-140px)] overflow-auto">
        {chapters.map((c) => (
          <button key={c.id} onClick={() => setCur(c)}
            className={`text-left px-3 py-2 rounded-md text-sm ${cur?.id === c.id ? 'bg-blue-600 text-white' : 'bg-slate-900/70 text-slate-200 hover:bg-slate-800'}`}>
            <b>{c.num}.</b> {c.title_uz} <span className="text-xs opacity-60">({c.item_count})</span>
            {(c.guide_uz || '').length > 0 && <span className="ml-1 text-amber-300">★</span>}
          </button>
        ))}
      </div>
      {cur && <ChapterEditor key={cur.id} chapter={cur} onSaved={loadCh} />}
    </div>
  );
}

function ChapterEditor({ chapter, onSaved }) {
  const [c, setC] = useState(chapter);
  const [lang, setLang] = useState('uz');
  const [items, setItems] = useState([]);
  const [editItem, setEditItem] = useState(null);
  const [msg, setMsg] = useState('');
  const loadItems = () => fetchJSON(`/manage/rules/items/?chapter=${chapter.id}`).then(setItems);
  useEffect(() => { loadItems(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const saveChapter = async () => {
    const body = { title_uz: c.title_uz, title_ru: c.title_ru, title_cry: c.title_cry, guide_uz: c.guide_uz, guide_ru: c.guide_ru, guide_cry: c.guide_cry };
    await patchJSON(`/manage/rules/chapters/${c.id}/`, body); setMsg('Bob saqlandi ✓'); onSaved();
  };
  const saveItem = async () => {
    const it = editItem;
    const body = { chapter: c.id, num: it.num, text_uz: it.text_uz, text_ru: it.text_ru, text_cry: it.text_cry, order: it.order ?? items.length + 1 };
    if (it.id) await patchJSON(`/manage/rules/items/${it.id}/`, body); else await postJSON('/manage/rules/items/', body);
    setEditItem(null); loadItems(); setMsg('Band saqlandi ✓');
  };
  const move = async (idx, dir) => {
    const ids = items.map((i) => i.id); const j = idx + dir;
    if (j < 0 || j >= ids.length) return;
    [ids[idx], ids[j]] = [ids[j], ids[idx]];
    await postJSON('/manage/rules/items/reorder/', { ids }); loadItems();
  };
  const del = async (it) => { if (confirm(`${it.num}-band o'chirilsinmi?`)) { await deleteResource(`/manage/rules/items/${it.id}/`); loadItems(); } };

  return (
    <div className="flex-1 min-w-0 flex flex-col gap-3 text-white">
      <div className="flex justify-between items-center gap-2 flex-wrap">
        <b className="text-lg">{c.num}-bob</b>
        <LangTabs value={lang} onChange={setLang} />
      </div>
      <input className={inputCls} value={c[`title_${lang}`] || ''} onChange={(e) => setC((p) => ({ ...p, [`title_${lang}`]: e.target.value }))} />
      <div className="p-3 rounded-lg bg-amber-950/20 border border-amber-600/40">
        <div className="text-sm font-semibold text-amber-300 mb-2">★ Tushuntirish (kontent menejer matni — rasmiy bandlardan oldin ko'rsatiladi)</div>
        <RichEditor key={`g-${c.id}-${lang}`} value={c[`guide_${lang}`] || ''} signs minHeight={220}
          onChange={(html) => setC((p) => ({ ...p, [`guide_${lang}`]: html }))} placeholder="Sodda tilda tushuntiring, belgi va rasmlar qo'shing..." />
      </div>
      <div className="flex gap-2 items-center">
        <button onClick={saveChapter} className="px-4 py-2 rounded-md bg-green-600 font-semibold">💾 Bobni saqlash</button>
        <Msg text={msg} />
      </div>
      <div className="flex justify-between items-center mt-2">
        <b>Rasmiy bandlar (lex.uz)</b>
        <button onClick={() => setEditItem({ num: '', text_uz: '', text_ru: '', text_cry: '' })} className="px-3 py-1.5 rounded-md bg-blue-600 text-sm">＋ Band</button>
      </div>
      {items.map((it, idx) => (
        <div key={it.id} className="p-3 rounded-lg bg-slate-900/70 border border-slate-700">
          {editItem?.id === it.id ? null : (
            <div className="flex gap-3">
              <span className="text-blue-300 font-bold min-w-[32px]">{it.num}</span>
              <div className="flex-1 min-w-0 text-sm">
                {(it[`text_${lang}`] || '').includes('<') ? <RichView html={it[`text_${lang}`]} /> : <p className="whitespace-pre-wrap text-slate-200">{it[`text_${lang}`]}</p>}
              </div>
              <div className="flex flex-col gap-1 text-xs">
                <button onClick={() => setEditItem({ ...it })} className="px-2 py-1 rounded bg-slate-700">✏️</button>
                <button onClick={() => move(idx, -1)} className="px-2 py-1 rounded bg-slate-700">↑</button>
                <button onClick={() => move(idx, 1)} className="px-2 py-1 rounded bg-slate-700">↓</button>
                <button onClick={() => del(it)} className="px-2 py-1 rounded bg-red-800">🗑</button>
              </div>
            </div>
          )}
          {editItem?.id === it.id && <ItemForm item={editItem} setItem={setEditItem} lang={lang} onSave={saveItem} />}
        </div>
      ))}
      {editItem && !editItem.id && (
        <div className="p-3 rounded-lg bg-slate-900 border border-blue-600">
          <ItemForm item={editItem} setItem={setEditItem} lang={lang} onSave={saveItem} />
        </div>
      )}
    </div>
  );
}

function ItemForm({ item, setItem, lang, onSave }) {
  const plain = item[`text_${lang}`] || '';
  const html = plain.includes('<') ? plain : plain.split('\n').filter(Boolean).map((p) => `<p>${p.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</p>`).join('');
  return (
    <div className="flex flex-col gap-2">
      <input className={inputCls} placeholder="Band raqami" value={item.num} onChange={(e) => setItem((p) => ({ ...p, num: e.target.value }))} />
      <RichEditor key={`i-${item.id || 'new'}-${lang}`} value={html} signs onChange={(h) => setItem((p) => ({ ...p, [`text_${lang}`]: h }))} />
      <div className="flex gap-2">
        <button onClick={onSave} className="px-4 py-2 rounded-md bg-green-600 font-semibold">💾 Saqlash</button>
        <button onClick={() => setItem(null)} className="px-4 py-2 rounded-md bg-slate-700">Bekor</button>
      </div>
    </div>
  );
}

/* ───────────────────────── Shpargalkalar ───────────────────────── */

const L3 = (v) => (v && typeof v === 'object' ? v : { uz: v || '', ru: '', cry: '' });

function CheatsTab() {
  const [list, setList] = useState([]);
  const [cur, setCur] = useState(null);
  const load = () => fetchJSON('/manage/rules/cheatsheets/').then(setList);
  useEffect(() => { load(); }, []);
  return (
    <div className="flex gap-4 items-start">
      <div className="w-[280px] shrink-0 flex flex-col gap-1">
        {list.map((c) => (
          <button key={c.id} onClick={() => setCur(c)}
            className={`text-left px-3 py-2 rounded-md text-sm ${cur?.id === c.id ? 'bg-blue-600 text-white' : 'bg-slate-900/70 text-slate-200 hover:bg-slate-800'}`}>
            {c.title_uz} {c.is_active ? '' : '(yashirin)'}
          </button>
        ))}
        <button onClick={() => setCur({ slug: `shpargalka-${Date.now()}`, title_uz: 'Yangi shpargalka', title_ru: '', title_cry: '',
          subtitle_uz: '', subtitle_ru: '', subtitle_cry: '', bands: '', icon: 'gauge', sections: [], order: list.length + 1, is_active: true })}
          className="px-3 py-2 rounded-md bg-blue-600 text-white text-sm mt-2">＋ Shpargalka</button>
      </div>
      {cur && <CheatEditor key={cur.id || cur.slug} sheet={cur} onSaved={(s) => { setCur(s); load(); }} />}
    </div>
  );
}

/** Qator izoh rasmlari: yuklangan rasm yoki mavjud belgi/chiziqqa havola (sign:5.16.1, marking:1.14.1).
 *  Mobil ilovada qatorning o'ng tomonida ko'rinadi, bosilganda rasmlar surib ko'riladi. */
function RowImages({ images, onChange }) {
  const [busy, setBusy] = useState(false);
  const list = images || [];
  const add = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setBusy(true);
    try {
      const r = await uploadFile('/manage/rules/cheatsheets/upload/', file);
      onChange([...list, { src: r.src, credit: '' }]);
    } catch (err) { alert(err.message); } finally { setBusy(false); }
  };
  const addRef = () => {
    const v = (prompt("Belgi yoki chiziq: sign:5.16.1 yoki marking:1.14.1") || '').trim();
    if (/^(sign|marking):[0-9.]+$/.test(v)) onChange([...list, v]);
    else if (v) alert("Format: sign:5.16.1 yoki marking:1.14.1");
  };
  return (
    <div className="flex flex-wrap items-center gap-2 pl-1 -mt-1 mb-1">
      {list.map((it, i) => {
        const ref = typeof it === 'string' && /^(sign|marking):/.test(it);
        const src = typeof it === 'string' ? it : it.src;
        return (
          <span key={i} className="relative inline-flex items-center gap-1 rounded bg-slate-800 border border-slate-600 pr-5">
            {ref
              ? <span className="px-2 py-1 text-xs">{it.startsWith('sign:') ? '🚦' : '〰️'} {it.split(':')[1]}</span>
              : <img src={mediaUrl(src)} alt="" className="h-10 w-10 object-contain bg-white rounded-l" />}
            <button onClick={() => onChange(list.filter((_, j) => j !== i))} title="Olib tashlash"
              className="absolute right-0.5 top-0 text-xs text-slate-300 hover:text-white">✕</button>
          </span>
        );
      })}
      <label className={`px-2 py-1 rounded bg-slate-700 text-xs cursor-pointer ${busy ? 'opacity-50' : ''}`}>
        {busy ? 'Yuklanmoqda…' : '＋ Rasm'}
        <input type="file" accept="image/*" className="hidden" onChange={add} disabled={busy} />
      </label>
      <button onClick={addRef} className="px-2 py-1 rounded bg-slate-700 text-xs">＋ Belgi/chiziq</button>
    </div>
  );
}

function CheatEditor({ sheet, onSaved }) {
  const [s, setS] = useState(sheet);
  const [lang, setLang] = useState('uz');
  const [msg, setMsg] = useState('');
  const set = (k, v) => setS((p) => ({ ...p, [k]: v }));
  const secs = s.sections || [];
  const setSecs = (fn) => setS((p) => ({ ...p, sections: fn(p.sections || []) }));
  const upd = (si, ri, field, value) => setSecs((ss) => ss.map((sec, i) => {
    if (i !== si) return sec;
    if (ri === null) return { ...sec, title: { ...L3(sec.title), [lang]: value } };
    return { ...sec, rows: sec.rows.map((r, j) => {
      if (j !== ri) return r;
      if (field === 'value') return { ...r, value };
      return { ...r, [field]: { ...L3(r[field]), [lang]: value } };
    }) };
  }));
  const save = async () => {
    try {
      const saved = s.id ? await patchJSON(`/manage/rules/cheatsheets/${s.id}/`, s) : await postJSON('/manage/rules/cheatsheets/', s);
      setMsg('Saqlandi ✓'); onSaved(saved);
    } catch (e) { setMsg(`Xato: ${e.message}`); }
  };
  const remove = async () => { if (s.id && confirm("O'chirilsinmi?")) { await deleteResource(`/manage/rules/cheatsheets/${s.id}/`); onSaved(null); } };

  return (
    <div className="flex-1 min-w-0 flex flex-col gap-2 text-white">
      <div className="flex justify-between items-center"><b>Shpargalka</b><LangTabs value={lang} onChange={setLang} /></div>
      <input className={inputCls} placeholder="Nomi" value={s[`title_${lang}`] || ''} onChange={(e) => set(`title_${lang}`, e.target.value)} />
      <input className={inputCls} placeholder="Qisqa izoh" value={s[`subtitle_${lang}`] || ''} onChange={(e) => set(`subtitle_${lang}`, e.target.value)} />
      <div className="flex gap-2">
        <input className={inputCls} placeholder="YHQ bandlari (masalan 78–80)" value={s.bands || ''} onChange={(e) => set('bands', e.target.value)} />
        <select className={inputCls} value={s.icon || ''} onChange={(e) => set('icon', e.target.value)}>
          {['gauge', 'ban', 'triangle', 'link', 'box'].map((i) => <option key={i} value={i}>{i}</option>)}
        </select>
        <label className="flex items-center gap-1 text-sm whitespace-nowrap"><input type="checkbox" checked={!!s.is_active} onChange={(e) => set('is_active', e.target.checked)} /> Faol</label>
      </div>
      {secs.map((sec, si) => (
        <div key={si} className="p-3 rounded-lg bg-slate-900/70 border border-slate-700 flex flex-col gap-2">
          <div className="flex gap-2">
            <input className={`${inputCls} font-semibold`} placeholder="Bo'lim nomi" value={L3(sec.title)[lang] || ''} onChange={(e) => upd(si, null, null, e.target.value)} />
            <button onClick={() => setSecs((ss) => ss.filter((_, i) => i !== si))} className="px-2 rounded bg-red-800">🗑</button>
          </div>
          {(sec.rows || []).map((r, ri) => (
            <div key={ri} className="flex gap-2">
              <input className={`${inputCls} w-24`} placeholder="Qiymat" value={r.value || ''} onChange={(e) => upd(si, ri, 'value', e.target.value)} />
              <input className={`${inputCls} w-28`} placeholder="Birlik" value={L3(r.unit)[lang] || ''} onChange={(e) => upd(si, ri, 'unit', e.target.value)} />
              <input className={inputCls} placeholder="Izoh" value={L3(r.label)[lang] || ''} onChange={(e) => upd(si, ri, 'label', e.target.value)} />
              <button onClick={() => setSecs((ss) => ss.map((x, i) => (i === si ? { ...x, rows: x.rows.filter((_, j) => j !== ri) } : x)))} className="px-2 rounded bg-slate-700">✕</button>
            </div>
          )).flatMap((rowEl, ri) => [rowEl, (
            <RowImages key={`img-${ri}`} images={(sec.rows || [])[ri]?.images}
              onChange={(imgs) => setSecs((ss) => ss.map((x, i) => (i === si ? { ...x, rows: x.rows.map((r, j) => (j === ri ? { ...r, images: imgs } : r)) } : x)))} />
          )])}
          <button onClick={() => setSecs((ss) => ss.map((x, i) => (i === si ? { ...x, rows: [...(x.rows || []), { value: '', unit: { uz: '', ru: '', cry: '' }, label: { uz: '', ru: '', cry: '' } }] } : x)))}
            className="self-start px-3 py-1 rounded bg-slate-700 text-xs">＋ Qator</button>
        </div>
      ))}
      <button onClick={() => setSecs((ss) => [...ss, { title: { uz: '', ru: '', cry: '' }, rows: [] }])} className="self-start px-3 py-1.5 rounded bg-blue-700 text-sm">＋ Bo'lim</button>
      <div className="flex gap-2 items-center mt-2">
        <button onClick={save} className="px-4 py-2 rounded-md bg-green-600 font-semibold">💾 Saqlash</button>
        {s.id && <button onClick={remove} className="px-3 py-2 rounded-md bg-red-700">🗑</button>}
        <Msg text={msg} />
      </div>
    </div>
  );
}
