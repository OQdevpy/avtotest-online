// Qoidalar: yo'l belgilari, YHQ boblari/bandlari va shpargalkalarni to'liq boshqarish.
// Matnlar CKEditor bilan (formatlash, matn ichida rasm, 🚦 belgi qo'yish).
import { useEffect, useMemo, useState } from 'react';
import { fetchJSON, postJSON, patchJSON, deleteResource, uploadFile, mediaUrl } from '../services/api';
import RichEditor, { RichView } from '../components/RichEditor';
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

function SignsTab() {
  const [groups, setGroups] = useState([]);
  const [signs, setSigns] = useState([]);
  const [group, setGroup] = useState(null);
  const [q, setQ] = useState('');
  const [noImage, setNoImage] = useState(false);
  const [edit, setEdit] = useState(null);

  const load = async () => {
    const [g, s] = await Promise.all([fetchJSON('/manage/rules/groups/'), fetchJSON('/manage/rules/signs/')]);
    setGroups(g); setSigns(s);
    if (!group && g[0]) setGroup(g[0].id);
  };
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps, react-hooks/set-state-in-effect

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
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-2">
          {list.map((s) => (
            <button key={s.id} onClick={() => setEdit({ ...s })}
              className={`flex flex-col items-center gap-1 p-2 rounded-lg border text-white ${edit?.id === s.id ? 'border-blue-500 bg-slate-800' : 'border-slate-700 bg-slate-900/70 hover:border-slate-500'} ${s.is_active ? '' : 'opacity-50'}`}>
              {s.image_url ? <img src={s.image_url} alt={s.code} className="w-16 h-16 object-contain bg-white rounded" />
                : <span className="w-16 h-16 flex items-center justify-center rounded border-2 border-dashed border-rose-400 text-rose-300 text-sm font-bold">{s.code}</span>}
              <span className="text-xs text-blue-300 font-bold">{s.code}</span>
              <span className="text-[11px] leading-tight text-center line-clamp-2">{s.name_uz}</span>
            </button>
          ))}
        </div>
      </div>
      {edit && <SignEditor key={edit.id || 'new'} sign={edit} groups={groups} onClose={() => setEdit(null)} onSaved={(s) => { setEdit(s); load(); }} />}
    </div>
  );
}

function SignEditor({ sign, groups, onClose, onSaved }) {
  const [s, setS] = useState(sign);
  const [lang, setLang] = useState('uz');
  const [msg, setMsg] = useState('');
  const [credit, setCredit] = useState('');
  const set = (k, v) => setS((p) => ({ ...p, [k]: v }));

  const save = async () => {
    setMsg('');
    try {
      const body = { ...s }; delete body.image; delete body.image_url;
      const saved = s.id ? await patchJSON(`/manage/rules/signs/${s.id}/`, body) : await postJSON('/manage/rules/signs/', body);
      setMsg('Saqlandi ✓'); onSaved(saved);
    } catch (e) { setMsg(`Xato: ${e.message} (raqam takrorlanmasin)`); }
  };
  const upload = async (file) => {
    if (!s.id) { setMsg('Avval saqlang'); return; }
    const fd = await uploadFile(`/manage/rules/signs/${s.id}/image/`, file, 'file').catch((e) => ({ error: e.message }));
    if (fd.error) { setMsg(fd.error); return; }
    if (credit) await patchJSON(`/manage/rules/signs/${s.id}/`, { image_credit: credit });
    setMsg('Rasm yuklandi ✓'); onSaved({ ...fd, image_credit: credit || fd.image_credit });
  };
  const removeImage = async () => {
    const res = await deleteResource(`/manage/rules/signs/${s.id}/image/`); onSaved(res);
  };
  const remove = async () => {
    if (!confirm(`${s.code} belgisi o'chirilsinmi?`)) return;
    await deleteResource(`/manage/rules/signs/${s.id}/`); onClose(); onSaved(null);
  };

  return (
    <div className="w-[480px] shrink-0 sticky top-4 flex flex-col gap-2 p-4 rounded-xl bg-slate-900 border border-slate-700 text-white max-h-[calc(100vh-120px)] overflow-auto">
      <div className="flex justify-between items-center">
        <b>{s.id ? `Belgi ${s.code}` : 'Yangi belgi'}</b>
        <button onClick={onClose} className="text-slate-400">✕</button>
      </div>
      <div className="flex gap-2">
        <input className={inputCls} placeholder="Raqam (3.1)" value={s.code} onChange={(e) => set('code', e.target.value)} />
        <select className={inputCls} value={s.group} onChange={(e) => set('group', Number(e.target.value))}>
          {groups.map((g) => <option key={g.id} value={g.id}>{g.num}. {g.name_uz}</option>)}
        </select>
      </div>
      <div className="flex items-center gap-3 p-2 rounded bg-slate-800">
        {s.image_url ? <img src={s.image_url} alt="" className="w-24 h-24 object-contain bg-white rounded" />
          : <span className="w-24 h-24 flex items-center justify-center rounded border-2 border-dashed border-slate-500 text-xs text-slate-400">Rasm yo'q</span>}
        <div className="flex flex-col gap-1 text-xs flex-1">
          <input type="file" accept=".svg,.png,.webp,.jpg,.jpeg" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
          <input className={inputCls} placeholder="Rasm manbai (ixtiyoriy)" value={credit} onChange={(e) => setCredit(e.target.value)} />
          {s.image_url && <button onClick={removeImage} className="text-red-300 text-left">Rasmni o'chirish</button>}
          {s.image_credit && <span className="text-slate-400">{s.image_credit}</span>}
        </div>
      </div>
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
