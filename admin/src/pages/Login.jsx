import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { QRCodeSVG } from 'qrcode.react';
import { useAuth } from '../context/AuthContext';
import { startTelegram, telegramStatus } from '../services/api';

const POLL_MS = 2000;

// Shef paneli — asosiy kirish: login (telefon raqam) + parol. Parol serverda
// `python manage.py panel_password <telefon>` bilan qo'yiladi. Zaxira yo'l —
// Telegram: havola (yoki QR) botni ochadi, shef kontaktini yuboradi.
export default function Login() {
  const [login, setLogin] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const { loginWithPassword } = useAuth();
  const [session, setSession] = useState(null); // {token, link}
  const [status, setStatus] = useState('idle'); // idle | pending | verified | expired | mismatch
  const [error, setError] = useState('');
  const { loginWithTelegram } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const done = useRef(false);

  const begin = async () => {
    setError('');
    done.current = false;
    try {
      const data = await startTelegram();
      setSession({ token: data.token, link: data.link });
      setStatus('pending');
      window.open(data.link, '_blank', 'noopener');
    } catch (err) {
      setError(err.status === 429 ? "Juda ko'p urinish. Birozdan so'ng qayta urinib ko'ring."
        : err.message);
    }
  };

  const check = useCallback(async () => {
    if (!session || done.current) return;
    const next = await telegramStatus(session.token).catch(() => 'pending');
    if (next !== 'verified') {
      if (next !== 'pending') setStatus(next);
      return;
    }
    done.current = true;
    setStatus('verified');
    try {
      await loginWithTelegram(session.token);
      const from = location.state?.from?.pathname || '/';
      navigate(from, { replace: true });
    } catch (err) {
      setStatus('expired');
      if (err.code === 'blocked') setError('Hisob bloklangan.');
      else if (err.code === 'device_limit') setError('Ushbu hisob boshqa qurilmada ochiq. Avval u qurilmadan chiqing.');
      else setError(err.message);
    }
  }, [session, loginWithTelegram, location, navigate]);

  useEffect(() => {
    if (status !== 'pending') return undefined;
    const id = setInterval(check, POLL_MS);
    return () => clearInterval(id);
  }, [status, check]);

  const waiting = status === 'pending' || status === 'verified';

  const submit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    setError('');
    setStatus('idle');
    setSubmitting(true);
    try {
      await loginWithPassword(login.trim(), password);
      const from = location.state?.from?.pathname || '/';
      navigate(from, { replace: true });
    } catch (err) {
      if (err.code === 'device_limit') setError('Ushbu hisob boshqa qurilmada ochiq. Avval u qurilmadan chiqing.');
      else setError(err.message);
      setPassword('');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-900 px-4">
      <div className="max-w-md w-full bg-gray-800 rounded-lg shadow-lg p-8">
        <h2 className="text-3xl font-bold text-center text-white mb-8">Admin Panel</h2>
        {error && (
          <div className="bg-red-500/10 border border-red-500 text-red-500 rounded p-3 mb-6 text-sm text-center">
            {error}
          </div>
        )}
        {status === 'mismatch' && !error && (
          <div className="bg-red-500/10 border border-red-500 text-red-500 rounded p-3 mb-6 text-sm text-center">
            Faqat O'zbekiston raqami (+998) bilan kirish mumkin.
          </div>
        )}
        {status === 'expired' && !error && (
          <div className="bg-red-500/10 border border-red-500 text-red-500 rounded p-3 mb-6 text-sm text-center">
            Vaqt tugadi. Qaytadan urinib ko'ring.
          </div>
        )}

        {waiting && session ? (
          <div className="space-y-5 text-center">
            <p className="text-gray-300 text-sm">
              Telefoningizda QR kodni skanerlang yoki havolani oching va botda
              «Kontaktni ulashish» tugmasini bosing.
            </p>
            <div className="bg-white p-4 rounded inline-block">
              <QRCodeSVG value={session.link} size={200} />
            </div>
            <a href={session.link} target="_blank" rel="noopener noreferrer"
               className="block text-blue-400 hover:text-blue-300 text-sm break-all">
              {session.link}
            </a>
            <p className="text-gray-400 text-sm">
              {status === 'verified' ? 'Tasdiqlandi, kirilmoqda…' : 'Telegram tasdig\'i kutilmoqda…'}
            </p>
            <button type="button" onClick={() => { setSession(null); setStatus('idle'); }}
                    className="text-gray-400 hover:text-white text-sm">
              Bekor qilish
            </button>
          </div>
        ) : (
          <>
            <form onSubmit={submit} className="space-y-4">
              <div>
                <label htmlFor="login" className="block text-sm text-gray-300 mb-1">Login (telefon raqam)</label>
                <input
                  id="login" name="username" type="tel" inputMode="tel" autoComplete="username"
                  placeholder="+998 90 123 45 67" required autoFocus
                  value={login} onChange={(e) => setLogin(e.target.value)}
                  className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 text-white placeholder-gray-500 focus:outline-none focus:border-blue-500"
                />
              </div>
              <div>
                <label htmlFor="password" className="block text-sm text-gray-300 mb-1">Parol</label>
                <div className="relative">
                  <input
                    id="password" name="password" type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password" required
                    value={password} onChange={(e) => setPassword(e.target.value)}
                    className="w-full bg-gray-700 border border-gray-600 rounded px-3 py-2 pr-20 text-white focus:outline-none focus:border-blue-500"
                  />
                  <button type="button" onClick={() => setShowPassword((v) => !v)}
                          className="absolute inset-y-0 right-0 px-3 text-xs text-gray-400 hover:text-white">
                    {showPassword ? 'Yashirish' : "Ko'rsatish"}
                  </button>
                </div>
              </div>
              <button
                type="submit" disabled={submitting}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-medium py-2 px-4 rounded transition-colors"
              >
                {submitting ? 'Kirilmoqda…' : 'Kirish'}
              </button>
            </form>
            <div className="flex items-center gap-3 my-6 text-gray-500 text-xs">
              <div className="flex-1 h-px bg-gray-700" />yoki<div className="flex-1 h-px bg-gray-700" />
            </div>
            <button
              type="button"
              onClick={begin}
              className="w-full border border-gray-600 hover:bg-gray-700 text-gray-200 font-medium py-2 px-4 rounded transition-colors"
            >
              {status === 'idle' ? 'Telegram orqali kirish' : 'Telegram orqali qaytadan urinish'}
            </button>
          </>
        )}
      </div>
    </div>
  );
}
