import React, { useEffect, useState } from 'react';
import { getPanelPassword, setPanelPassword } from '../services/api';

// Panelga login (telefon) + parol bilan kirish uchun parol qo'yish/almashtirish.
export default function PasswordModal({ onClose }) {
  const [info, setInfo] = useState(null); // {has_password, login}
  const [current, setCurrent] = useState('');
  const [password, setPassword] = useState('');
  const [repeat, setRepeat] = useState('');
  const [error, setError] = useState('');
  const [done, setDone] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    getPanelPassword().then(setInfo).catch((e) => setError(e.message));
  }, []);

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    if (password.length < 10) return setError("Parol kamida 10 belgi bo'lsin.");
    if (password !== repeat) return setError('Parollar mos kelmadi.');
    setSaving(true);
    try {
      const data = await setPanelPassword(password, info?.has_password ? current : '');
      setInfo(data);
      setDone(true);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const input = 'w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white focus:outline-none focus:border-blue-500';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 px-4" onClick={onClose}>
      <div className="w-full max-w-sm bg-gray-800 rounded-lg shadow-xl p-6" onClick={(e) => e.stopPropagation()}>
        <h3 className="text-lg font-semibold text-white mb-1">
          {info?.has_password ? 'Parolni almashtirish' : 'Parol qo\'yish'}
        </h3>
        <p className="text-xs text-gray-400 mb-4">
          Kirish oynasida login: <span className="text-gray-200">{info?.login || '…'}</span>
        </p>
        {error && <div className="bg-red-500/10 border border-red-500 text-red-400 rounded p-2 mb-3 text-sm">{error}</div>}
        {done ? (
          <div className="space-y-4">
            <div className="bg-green-500/10 border border-green-500 text-green-400 rounded p-3 text-sm">
              Parol saqlandi. Endi «Login (telefon raqam)» va shu parol bilan kirish mumkin.
            </div>
            <button type="button" onClick={onClose}
                    className="w-full bg-blue-600 hover:bg-blue-700 text-white py-2 rounded">Yopish</button>
          </div>
        ) : (
          <form onSubmit={submit} className="space-y-3">
            {info?.has_password && (
              <input type="password" autoComplete="current-password" placeholder="Joriy parol" required
                     value={current} onChange={(e) => setCurrent(e.target.value)} className={input} />
            )}
            <input type="password" autoComplete="new-password" placeholder="Yangi parol (kamida 10 belgi)" required
                   value={password} onChange={(e) => setPassword(e.target.value)} className={input} />
            <input type="password" autoComplete="new-password" placeholder="Yangi parolni takrorlang" required
                   value={repeat} onChange={(e) => setRepeat(e.target.value)} className={input} />
            <div className="flex gap-2 pt-1">
              <button type="button" onClick={onClose}
                      className="flex-1 border border-gray-600 text-gray-300 hover:bg-gray-700 py-2 rounded">Bekor qilish</button>
              <button type="submit" disabled={saving || !info}
                      className="flex-1 bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white py-2 rounded">
                {saving ? 'Saqlanmoqda…' : 'Saqlash'}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
