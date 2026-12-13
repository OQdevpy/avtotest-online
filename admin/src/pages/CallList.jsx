// Operatorlar uchun qo'ng'iroq ro'yxati (Dashboard → Foydalanuvchilar). Backend: manage/call-list/.
import { useCallback, useEffect, useRef, useState } from 'react';
import { fetchJSON } from '../services/api';

const C = {
  s1: '#3987e5', good: '#0ca30c', warn: '#fab219', crit: '#d03b3b',
  ink: '#e2e8f0', sub: '#94a3b8', muted: '#64748b',
};
const SEGMENTS = [
  { key: 'abandoned', label: "💸 Yarim qolgan to'lovlar", hint: "So'nggi 30 kunda to'lov oynasini ochib, to'lamagan va keyin ham sotib olmaganlar — eng issiq mijozlar." },
  { key: 'expiring', label: '⏳ PRO tugayotganlar', hint: "PRO muddati 7 kun ichida tugaydi — uzaytirishni taklif qiling." },
  { key: 'new_unpaid', label: "🆕 Yangi, to'lamaganlar", hint: "So'nggi 14 kunda ro'yxatdan o'tgan, hali PRO sotib olmaganlar." },
  { key: 'expired', label: '🔁 PRO tugaganlar', hint: "Ilgari PRO sotib olgan, endi muddati tugagan — qaytarish uchun." },
  { key: 'all', label: '👥 Hammasi', hint: "Ro'yxatdan o'tgan barcha foydalanuvchilar (mehmonlarsiz)." },
];
const ORDER_STATUS = {
  paid: { label: "To'langan", color: C.good, icon: '✓' },
  pending: { label: "To'lanmagan", color: C.warn, icon: '◷' },
  cancelled: { label: 'Bekor', color: C.muted, icon: '✕' },
  refunded: { label: 'Qaytarilgan', color: C.crit, icon: '↺' },
};
const LANG = { uz: 'UZ', kr: 'КР', ru: 'RU' };

const fmt = (n) => Math.round(n || 0).toLocaleString('ru-RU').replace(/,/g, ' ');
const date = (iso) => (iso ? new Date(iso).toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: '2-digit' }) : '—');
function ago(iso) {
  if (!iso) return '';
  const d = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
  return d <= 0 ? 'bugun' : d === 1 ? 'kecha' : `${d} kun oldin`;
}
// +998901234567 → +998 90 123 45 67
const prettyPhone = (p) => (/^\+998\d{9}$/.test(p) ? `${p.slice(0, 4)} ${p.slice(4, 6)} ${p.slice(6, 9)} ${p.slice(9, 11)} ${p.slice(11)}` : p);

function Chip({ color, icon, children }) {
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium whitespace-nowrap"
      style={{ color, background: `${color}1f` }}>
      {icon && <span aria-hidden="true">{icon}</span>}{children}
    </span>
  );
}

function ProStatus({ u }) {
  if (u.pro_active && u.pro_until) return <Chip color={C.good} icon="★">PRO · {date(u.pro_until)} gacha</Chip>;
  if (u.pro_until) return <Chip color={C.muted} icon="○">PRO tugagan · {date(u.pro_until)}</Chip>;
  return <Chip color={C.muted}>PRO yo'q</Chip>;
}

function CallButtons({ phone }) {
  const [copied, setCopied] = useState(false);
  const copy = () => {
    navigator.clipboard?.writeText(phone).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); }).catch(() => {});
  };
  return (
    <div className="flex items-center gap-2">
      <a href={`tel:${phone}`}
        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-semibold text-white whitespace-nowrap transition-transform hover:-translate-y-0.5"
        style={{ background: 'linear-gradient(135deg, #16a34a, #15803d)' }}>
        📞 Qo'ng'iroq
      </a>
      <button onClick={copy} title="Raqamni nusxalash"
        className="px-2.5 py-1.5 rounded-lg text-sm cursor-pointer border transition-colors hover:bg-white/5"
        style={{ borderColor: 'rgba(148,163,184,0.25)', color: copied ? C.good : C.sub }}>
        {copied ? '✓' : '⧉'}
      </button>
    </div>
  );
}

export default function CallList() {
  const [segment, setSegment] = useState('abandoned');
  const [q, setQ] = useState('');
  const [query, setQuery] = useState('');
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const timer = useRef(null);

  // Qidiruv — yozish to'xtagach 350 ms dan keyin
  const onSearch = (v) => {
    setQ(v);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => { setQuery(v.trim()); setPage(1); }, 350);
  };

  // Yuklanmoqda = javob hali joriy so'rovga (guruh/sahifa/qidiruv) tegishli emas
  const key = `${segment}|${page}|${query}`;
  const load = useCallback(() => {
    const params = new URLSearchParams({ segment, page: String(page) });
    if (query) params.set('q', query);
    fetchJSON(`/manage/call-list/?${params}`)
      .then((d) => { setData({ ...d, key: `${segment}|${page}|${query}` }); setError(''); })
      .catch(() => setError("Ro'yxat yuklanmadi. Operator yoki shef hisobi bilan kirganingizni tekshiring."));
  }, [segment, page, query]);

  useEffect(() => { load(); }, [load]);
  const loading = !error && data?.key !== key;

  const seg = SEGMENTS.find((x) => x.key === segment);
  const rows = data?.results ?? [];

  return (
    <div className="px-4 sm:px-8 py-6 max-w-[1400px] mx-auto">
      <div className="flex flex-wrap items-end justify-between gap-4 mb-5">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: C.ink }}>📞 Foydalanuvchilar</h1>
          <p className="text-sm mt-1" style={{ color: C.sub }}>Qo'ng'iroq ro'yxati — kimga qo'ng'iroq qilish kerakligi tayyor guruhlarda</p>
        </div>
        <input value={q} onChange={(e) => onSearch(e.target.value)} placeholder="🔍  Ism yoki raqam bo'yicha qidirish"
          className="w-full sm:w-80 px-4 py-2.5 rounded-xl text-sm outline-none focus:ring-2 focus:ring-blue-500/50"
          style={{ background: 'rgba(15,23,42,0.82)', border: '1px solid rgba(148,163,184,0.18)', color: C.ink }} />
      </div>

      {/* guruhlar */}
      <div className="flex flex-wrap gap-2 mb-3">
        {SEGMENTS.map((s) => {
          const n = s.key === 'all' ? null : data?.counts?.[s.key];
          const active = segment === s.key;
          return (
            <button key={s.key} onClick={() => { setSegment(s.key); setPage(1); }}
              className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl text-sm font-medium cursor-pointer transition-colors"
              style={active
                ? { background: C.s1, color: '#fff' }
                : { background: 'rgba(15,23,42,0.82)', border: '1px solid rgba(148,163,184,0.15)', color: C.sub }}>
              {s.label}
              {n != null && (
                <span className="px-1.5 py-0.5 rounded-md text-xs tabular-nums"
                  style={{ background: active ? 'rgba(255,255,255,0.22)' : 'rgba(148,163,184,0.15)', color: active ? '#fff' : C.ink }}>
                  {fmt(n)}
                </span>
              )}
            </button>
          );
        })}
      </div>
      <p className="text-xs mb-4" style={{ color: C.muted }}>{seg?.hint}</p>

      {error && <div className="mb-4 rounded-xl px-4 py-3 text-sm" style={{ background: 'rgba(208,59,59,0.12)', color: '#fca5a5' }}>⚠ {error}</div>}

      <section className="rounded-2xl overflow-hidden"
        style={{ background: 'rgba(15,23,42,0.82)', border: '1px solid rgba(148,163,184,0.12)' }}>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs uppercase tracking-wider" style={{ color: C.muted, background: 'rgba(148,163,184,0.05)' }}>
                <th className="px-4 py-3 font-medium">Foydalanuvchi</th>
                <th className="px-4 py-3 font-medium">Telefon</th>
                <th className="px-4 py-3 font-medium">PRO</th>
                <th className="px-4 py-3 font-medium">Oxirgi buyurtma</th>
                <th className="px-4 py-3 font-medium text-right">Jami to'lov</th>
                <th className="px-4 py-3 font-medium">Ro'yxat</th>
                <th className="px-4 py-3 font-medium" />
              </tr>
            </thead>
            <tbody style={{ opacity: loading ? 0.55 : 1 }}>
              {rows.map((u) => {
                const o = u.last_order;
                const st = o ? ORDER_STATUS[o.status] ?? { label: o.status, color: C.muted } : null;
                return (
                  <tr key={u.id} style={{ borderTop: '1px solid rgba(148,163,184,0.08)' }} className="hover:bg-white/[0.02]">
                    <td className="px-4 py-3">
                      <div className="font-medium truncate max-w-[220px]" style={{ color: C.ink }}>{u.full_name || 'Ismsiz'}</div>
                      <div className="text-xs mt-0.5" style={{ color: C.muted }}>
                        {[LANG[u.language] ?? u.language, u.platform === 'ios' ? 'iOS' : u.platform === 'android' ? 'Android' : ''].filter(Boolean).join(' · ')}
                      </div>
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap tabular-nums font-medium" style={{ color: C.ink }}>{prettyPhone(u.phone)}</td>
                    <td className="px-4 py-3"><ProStatus u={u} /></td>
                    <td className="px-4 py-3">
                      {o ? (
                        <div className="flex flex-col gap-1">
                          <span style={{ color: C.ink }}>{o.title} · {fmt(o.amount)} so'm</span>
                          <span className="flex items-center gap-2">
                            <Chip color={st.color} icon={st.icon}>{st.label}</Chip>
                            <span className="text-xs" style={{ color: C.muted }}>{ago(o.created_at)}</span>
                          </span>
                        </div>
                      ) : <span style={{ color: C.muted }}>—</span>}
                    </td>
                    <td className="px-4 py-3 text-right tabular-nums" style={{ color: u.paid_sum ? C.ink : C.muted }}>
                      {u.paid_sum ? <>{fmt(u.paid_sum)}<div className="text-xs" style={{ color: C.muted }}>{u.paid_orders} ta</div></> : '—'}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap" style={{ color: C.sub }}>
                      {date(u.date_joined)}<div className="text-xs" style={{ color: C.muted }}>{ago(u.date_joined)}</div>
                    </td>
                    <td className="px-4 py-3"><CallButtons phone={u.phone} /></td>
                  </tr>
                );
              })}
              {!loading && rows.length === 0 && (
                <tr><td colSpan={7} className="px-4 py-10 text-center" style={{ color: C.muted }}>
                  {query ? "Qidiruv bo'yicha hech kim topilmadi" : "Bu guruhda hozircha hech kim yo'q 🎉"}
                </td></tr>
              )}
            </tbody>
          </table>
        </div>

        {data && data.pages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 text-sm" style={{ borderTop: '1px solid rgba(148,163,184,0.1)', color: C.sub }}>
            <span>Jami {fmt(data.count)} · {data.page}/{data.pages} sahifa</span>
            <div className="flex gap-2">
              <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)}
                className="px-3 py-1.5 rounded-lg border cursor-pointer disabled:opacity-40 disabled:cursor-default"
                style={{ borderColor: 'rgba(148,163,184,0.25)' }}>← Oldingi</button>
              <button disabled={page >= data.pages} onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1.5 rounded-lg border cursor-pointer disabled:opacity-40 disabled:cursor-default"
                style={{ borderColor: 'rgba(148,163,184,0.25)' }}>Keyingi →</button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
