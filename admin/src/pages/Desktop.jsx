import React, { useEffect, useRef, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { desktopStatus, uploadDesktopRelease, uploadDesktopBlockmap, BACKEND_URL } from '../services/api';

// Desktop ilovalar (Windows .exe) — yangi versiyani yuklash. O'rnatilgan
// ilovalar serverdagi latest.yml ni tekshirib, o'zi yangilanadi.
const fmtSize = (n) => `${(n / 1024 / 1024).toFixed(1)} MB`;
const fmtDate = (s) => (s ? new Date(s).toLocaleString('uz-UZ') : '—');

function AppCard({ row, onDone }) {
  const input = useRef(null);
  const [file, setFile] = useState(null);
  const [blockmap, setBlockmap] = useState(null);
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState('');
  const [ok, setOk] = useState('');

  const pick = (e) => {
    setError(''); setOk('');
    const files = Array.from(e.target.files || []);
    const f = files.find((x) => x.name.toLowerCase().endsWith('.exe')) || null;
    const bm = files.find((x) => x.name.toLowerCase().endsWith('.blockmap')) || null;
    setFile(f);
    setBlockmap(bm);
    if (!f) return setError('.exe faylini tanlang (yonida .blockmap ham bo\'lsa, ikkalasini birga tanlang).');
    if (!f.name.startsWith(row.product)) {
      return setError(`Bu ${row.product} fayli emasga o'xshaydi (nomi «${row.product} Setup X.Y.Z.exe» bo'lishi kerak).`);
    }
    if (bm && bm.name !== `${f.name}.blockmap`) {
      setError(`Blockmap boshqa versiyaniki: «${f.name}.blockmap» bo'lishi kerak.`);
    }
  };

  const upload = async () => {
    if (!file) return;
    setError(''); setOk(''); setProgress(0);
    try {
      const res = await uploadDesktopRelease(row.app, file, (done, total) => setProgress(done / total));
      let note = '';
      if (blockmap && blockmap.name === `${file.name}.blockmap`) {
        await uploadDesktopBlockmap(row.app, res.version, blockmap);
        note = ' Blockmap ham qo\'yildi — keyingi yangilanishlar faqat o\'zgargan qismni yuklaydi.';
      }
      setOk(`${res.version} serverga qo'yildi. Internetli kompyuterlar keyingi tekshiruvda (ochilganda yoki 4 soat ichida) yangilanadi.${note}`);
      setFile(null);
      setBlockmap(null);
      if (input.current) input.current.value = '';
      onDone();
    } catch (err) {
      setError(err.message);
    } finally {
      setProgress(null);
    }
  };

  const busy = progress !== null;
  const feed = `${BACKEND_URL || ''}${row.url}latest.yml`;

  return (
    <div className="bg-gray-800/80 border border-white/10 rounded-xl p-5 flex flex-col gap-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="text-lg font-semibold text-white">{row.label}</div>
          <div className="text-xs text-gray-400 break-all">{feed}</div>
        </div>
        <div className="text-right shrink-0">
          <div className="text-xs text-gray-400">Serverdagi versiya</div>
          <div className={`text-2xl font-bold ${row.published ? 'text-green-400' : 'text-gray-500'}`}>
            {row.published || 'yo\'q'}
          </div>
          {row.published && (
            <div className={`text-[11px] ${row.blockmap ? 'text-gray-400' : 'text-amber-400'}`}>
              {row.blockmap ? 'blockmap bor' : 'blockmap yo\'q'}
            </div>
          )}
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3 sm:items-center">
        <input ref={input} type="file" accept=".exe,.blockmap" multiple onChange={pick} disabled={busy}
               className="text-sm text-gray-300 file:mr-3 file:py-2 file:px-3 file:rounded file:border-0 file:bg-gray-700 file:text-gray-200 hover:file:bg-gray-600" />
        <button type="button" onClick={upload} disabled={!file || busy}
                className="sm:ml-auto bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white font-medium py-2 px-5 rounded">
          {busy ? `Yuklanmoqda… ${Math.round(progress * 100)}%` : 'Yuklash va e\'lon qilish'}
        </button>
      </div>
      {file && !busy && (
        <div className="text-xs text-gray-400">
          {file.name} · {fmtSize(file.size)}
          {blockmap ? ` + ${blockmap.name}` : ' · blockmap yo\'q (yangilanish to\'liq yuklanadi)'}
        </div>
      )}
      {busy && (
        <div className="h-2 bg-gray-700 rounded overflow-hidden">
          <div className="h-full bg-blue-500 transition-all" style={{ width: `${Math.round(progress * 100)}%` }} />
        </div>
      )}
      {error && <div className="bg-red-500/10 border border-red-500 text-red-400 rounded p-2 text-sm">{error}</div>}
      {ok && <div className="bg-green-500/10 border border-green-500 text-green-400 rounded p-2 text-sm">{ok}</div>}

      {row.history.length > 0 && (
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-gray-400 border-b border-white/10">
              <th className="py-1 font-normal">Versiya</th>
              <th className="py-1 font-normal">Fayl</th>
              <th className="py-1 font-normal">Hajmi</th>
              <th className="py-1 font-normal">Yuklangan</th>
            </tr>
          </thead>
          <tbody>
            {row.history.map((h) => (
              <tr key={h.version} className="border-b border-white/5 text-gray-200">
                <td className="py-1.5">{h.version}{h.version === row.published && <span className="ml-2 text-xs text-green-400">joriy</span>}</td>
                <td className="py-1.5 text-gray-400">{h.file_name}</td>
                <td className="py-1.5 text-gray-400">{fmtSize(h.size)}</td>
                <td className="py-1.5 text-gray-400">{fmtDate(h.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

export default function Desktop() {
  const { user } = useAuth();
  if (!user?.can_manage_desktop) {
    return (
      <div className="max-w-xl mx-auto px-6 py-16 text-center text-slate-300">
        <div className="text-5xl mb-4">🔒</div>
        <div className="text-lg font-semibold text-white mb-2">Bu bo'limga ruxsatingiz yo'q</div>
        Desktop versiyalarni faqat «Desktop versiyalarni boshqaradi» belgisi qo'yilgan foydalanuvchi yuklaydi.
      </div>
    );
  }
  return <DesktopPage />;
}

function DesktopPage() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState('');
  const load = () => desktopStatus().then(setRows).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  return (
    <div className="max-w-4xl mx-auto px-6 py-8 flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Desktop versiyalar</h1>
        <p className="text-sm text-gray-400 mt-1">
          Yangi «… Setup X.Y.Z.exe» faylini (yonidagi «.exe.blockmap» bilan birga) tanlang. Versiya fayl
          nomidan olinadi va serverdagisidan katta bo'lishi kerak. Internetli kompyuterlar uni fonda yuklab, dastur yopilganda o'rnatadi.
          Internetsiz kompyuterlarga shu .exe ni qo'lda o'rnating.
        </p>
      </div>
      {error && <div className="bg-red-500/10 border border-red-500 text-red-400 rounded p-3 text-sm">{error}</div>}
      {!rows && !error && <div className="text-gray-400">Yuklanmoqda…</div>}
      {rows?.map((row) => <AppCard key={row.app} row={row} onDone={load} />)}
    </div>
  );
}
