// Maqolalar: ro'yxat va muharrir (CKEditor, matn ichida rasm, muqova, 3 til).
import { useEffect, useState } from 'react';
import { fetchJSON, postJSON, patchJSON, deleteResource, uploadFile } from '../services/api';
import RichEditor from '../components/RichEditor';
import LangTabs from '../components/LangTabs';
import { inputCls } from '../components/formStyles';

const EMPTY = {
  title_uz: '', title_ru: '', title_cry: '', excerpt_uz: '', excerpt_ru: '', excerpt_cry: '',
  body_html_uz: '', body_html_ru: '', body_html_cry: '', is_published: false, pinned: false,
};
const toLocal = (iso) => (iso ? new Date(iso).toISOString().slice(0, 16) : '');

export default function Posts() {
  const [posts, setPosts] = useState([]);
  const [edit, setEdit] = useState(null);
  const [lang, setLang] = useState('uz');
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');

  const load = () => fetchJSON('/manage/posts/').then(setPosts).catch(() => setPosts([]));
  useEffect(() => { load(); }, []);

  const save = async () => {
    setBusy(true); setMsg('');
    try {
      const body = { ...edit };
      delete body.cover; delete body.cover_url; delete body.created_at; delete body.updated_at;
      if (body.published_at) body.published_at = new Date(body.published_at).toISOString();
      const saved = edit.id ? await patchJSON(`/manage/posts/${edit.id}/`, body) : await postJSON('/manage/posts/', body);
      setEdit({ ...saved, published_at: toLocal(saved.published_at) });
      setMsg('Saqlandi ✓'); load();
    } catch (e) { setMsg(`Xato: ${e.message}`); }
    setBusy(false);
  };

  const remove = async () => {
    if (!edit?.id || !confirm("Maqola o'chirilsinmi?")) return;
    await deleteResource(`/manage/posts/${edit.id}/`); setEdit(null); load();
  };

  const cover = async (file) => {
    if (!edit?.id) { setMsg('Avval maqolani saqlang, keyin muqova yuklang'); return; }
    const res = await uploadFile(`/manage/posts/${edit.id}/cover/`, file, 'file');
    setEdit((p) => ({ ...p, cover_url: res.cover_url })); load();
  };

  if (edit) {
    return (
      <div className="flex flex-col items-center px-4 py-6">
        <div className="w-full max-w-[920px] flex flex-col gap-3">
          <div className="flex items-center justify-between gap-2 flex-wrap">
            <button onClick={() => setEdit(null)} className="text-blue-300 text-sm">← Maqolalar</button>
            <LangTabs value={lang} onChange={setLang} />
          </div>
          <input className={`${inputCls} text-lg font-bold`} placeholder="Sarlavha" value={edit[`title_${lang}`] || ''}
            onChange={(e) => setEdit((p) => ({ ...p, [`title_${lang}`]: e.target.value }))} />
          <input className={inputCls} placeholder="Qisqa matn (bo'sh qolsa matn boshidan olinadi)" value={edit[`excerpt_${lang}`] || ''}
            onChange={(e) => setEdit((p) => ({ ...p, [`excerpt_${lang}`]: e.target.value }))} />
          <RichEditor key={`${edit.id || 'new'}-${lang}`} value={edit[`body_html_${lang}`] || ''} signs minHeight={320}
            onChange={(html) => setEdit((p) => ({ ...p, [`body_html_${lang}`]: html }))} />
          <div className="flex flex-wrap items-center gap-4 p-3 rounded-lg bg-slate-900/60 border border-slate-700 text-sm text-slate-200">
            <label className="flex items-center gap-2"><input type="checkbox" checked={!!edit.is_published}
              onChange={(e) => setEdit((p) => ({ ...p, is_published: e.target.checked }))} /> E'lon qilingan</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={!!edit.pinned}
              onChange={(e) => setEdit((p) => ({ ...p, pinned: e.target.checked }))} /> Tepada</label>
            <label className="flex items-center gap-2">Sana: <input type="datetime-local" className="bg-slate-800 rounded px-2 py-1"
              value={edit.published_at || ''} onChange={(e) => setEdit((p) => ({ ...p, published_at: e.target.value }))} /></label>
            <label className="flex items-center gap-2 cursor-pointer">🖼 Muqova:
              <input type="file" accept="image/*" className="text-xs" onChange={(e) => e.target.files?.[0] && cover(e.target.files[0])} /></label>
            {edit.cover_url && <img src={edit.cover_url} alt="" className="h-14 rounded" />}
          </div>
          <div className="flex gap-2 items-center">
            <button disabled={busy} onClick={save} className="px-5 py-2 rounded-md bg-green-600 hover:bg-green-700 text-white font-semibold">💾 Saqlash</button>
            {edit.id && <button onClick={remove} className="px-4 py-2 rounded-md bg-red-700 hover:bg-red-800 text-white">🗑 O'chirish</button>}
            <span className="text-sm text-slate-300">{msg}</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col items-center px-4 py-6">
      <div className="w-full max-w-[920px] flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-bold text-white">📰 Maqolalar</h1>
          <button onClick={() => { setEdit({ ...EMPTY, published_at: toLocal(new Date().toISOString()) }); setMsg(''); }}
            className="px-4 py-2 rounded-md bg-blue-600 hover:bg-blue-700 text-white font-semibold">＋ Yangi maqola</button>
        </div>
        {posts.length === 0 && <p className="text-slate-400">Hali maqola yo'q.</p>}
        {posts.map((p) => (
          <div key={p.id} onClick={() => { setEdit({ ...p, published_at: toLocal(p.published_at) }); setMsg(''); }}
            className="flex gap-3 items-center p-3 rounded-lg bg-slate-900/70 border border-slate-700 hover:border-blue-500 cursor-pointer">
            {p.cover_url ? <img src={p.cover_url} alt="" className="w-24 h-16 object-cover rounded" /> : <div className="w-24 h-16 rounded bg-slate-800" />}
            <div className="flex-1 min-w-0">
              <div className="text-white font-semibold truncate">{p.pinned ? '📌 ' : ''}{p.title_uz}</div>
              <div className="text-xs text-slate-400 truncate">{p.excerpt_uz}</div>
            </div>
            <span className={`text-xs px-2 py-1 rounded ${p.is_published ? 'bg-green-700 text-white' : 'bg-slate-700 text-slate-300'}`}>
              {p.is_published ? "E'lon qilingan" : 'Qoralama'}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
