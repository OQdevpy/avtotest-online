// Dashboard: PRO buyurtmalar va foydalanuvchilar (backend: manage/dashboard/).
// Grafiklar kutubxonasiz — SVG. Ranglar: dataviz palitrasi (qorong'i rejim),
// #0f172a fonga nisbatan tekshirilgan: 1-ko'k, 2-to'q sariq, 3-yashil (barcha juftlar CVD ≥ 9).
import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { fetchJSON } from '../services/api';
import { useAuth } from '../context/AuthContext';
import CallList from './CallList';

const C = {
  s1: '#3987e5', s2: '#d95926', s3: '#199e70',
  good: '#0ca30c', warn: '#fab219', crit: '#d03b3b',
  ink: '#e2e8f0', sub: '#94a3b8', muted: '#64748b',
  grid: 'rgba(148,163,184,0.12)', surface: '#0f172a',
};
// Ketma-ket (issiqlik xaritasi): qorong'i fonda past qiymat fonga yaqin, yuqorisi yorqin.
const SEQ = ['#104281', '#184f95', '#256abf', '#3987e5', '#6da7ec', '#9ec5f4', '#cde2fb'];
const PERIODS = [[1, 'Bugun'], [7, '7 kun'], [30, '30 kun'], [90, '90 kun'], [365, '1 yil']];
const WEEKDAYS = ['Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh', 'Ya'];
const WEEKDAYS_FULL = ['Dushanba', 'Seshanba', 'Chorshanba', 'Payshanba', 'Juma', 'Shanba', 'Yakshanba'];
const PROVIDER = { payme: 'Payme', click: 'Click' };
const STATUS = {
  paid: { label: "To'langan", color: C.good, icon: '✓' },
  pending: { label: 'Kutilmoqda', color: C.warn, icon: '◷' },
  cancelled: { label: 'Bekor', color: C.muted, icon: '✕' },
  refunded: { label: 'Qaytarilgan', color: C.crit, icon: '↺' },
};
const LANGS = { uz: "O'zbek (lotin)", kr: "O'zbek (kirill)", ru: 'Rus' };

const fmt = (n) => Math.round(n || 0).toLocaleString('ru-RU').replace(/,/g, ' ');
const money = (n) => `${fmt(n)} so'm`;
function compact(n) {
  const v = n || 0;
  if (v >= 1e6) return `${(v / 1e6).toFixed(v >= 1e7 ? 0 : 1).replace('.', ',')} mln`;
  if (v >= 1e3) return `${Math.round(v / 1e3)} ming`;
  return String(Math.round(v));
}
const pct = (a, b) => (b ? Math.round((a / b) * 100) : 0);
const shortDate = (iso) => { const [, m, d] = iso.split('-'); return `${+d}.${m}`; };
const time = (iso) => (iso ? new Date(iso).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '—');

function useWidth() {
  const ref = useRef(null);
  const [w, setW] = useState(600);
  useEffect(() => {
    if (!ref.current) return undefined;
    const ro = new ResizeObserver(([e]) => setW(Math.max(260, e.contentRect.width)));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

/* ---------- kichik qismlar ---------- */

function Card({ title, sub, right, children, className = '' }) {
  return (
    <section className={`rounded-2xl p-5 ${className}`}
      style={{ background: 'rgba(15,23,42,0.82)', border: '1px solid rgba(148,163,184,0.12)', backdropFilter: 'blur(6px)' }}>
      {(title || right) && (
        <header className="flex items-start justify-between gap-3 mb-4">
          <div>
            <h3 className="text-[15px] font-semibold" style={{ color: C.ink }}>{title}</h3>
            {sub && <p className="text-xs mt-0.5" style={{ color: C.sub }}>{sub}</p>}
          </div>
          {right}
        </header>
      )}
      {children}
    </section>
  );
}

function Delta({ cur, prev, invert = false }) {
  if (!prev && !cur) return <span className="text-xs" style={{ color: C.muted }}>—</span>;
  if (!prev) return <span className="text-xs font-semibold" style={{ color: C.good }}>▲ yangi</span>;
  const d = Math.round(((cur - prev) / prev) * 100);
  const up = d >= 0;
  const good = invert ? !up : up;
  return (
    <span className="text-xs font-semibold whitespace-nowrap" style={{ color: d === 0 ? C.sub : good ? C.good : C.crit }}
      title="Oldingi teng davrga nisbatan">
      {d === 0 ? '■' : up ? '▲' : '▼'} {Math.abs(d)}%
    </span>
  );
}

function Sparkline({ values, color = C.s1 }) {
  const w = 120; const h = 34;
  if (!values.length) return null;
  const max = Math.max(...values, 1);
  const pts = values.map((v, i) => `${(i / Math.max(1, values.length - 1)) * w},${h - 3 - (v / max) * (h - 6)}`).join(' ');
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} aria-hidden="true">
      <polyline points={pts} fill="none" stroke={color} strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  );
}

function Kpi({ label, value, hint, delta, spark, accent }) {
  return (
    <div className="rounded-2xl p-4 flex flex-col gap-2 min-w-0"
      style={{ background: 'rgba(15,23,42,0.82)', border: '1px solid rgba(148,163,184,0.12)' }}>
      <div className="flex items-center justify-between gap-2">
        <span className="text-xs font-medium uppercase tracking-wider" style={{ color: C.sub }}>{label}</span>
        {delta}
      </div>
      <div className="flex items-end justify-between gap-2">
        <div className="min-w-0">
          <div className="text-[26px] leading-none font-bold tabular-nums truncate" style={{ color: C.ink }}>{value}</div>
          {hint && <div className="text-xs mt-1.5 truncate" style={{ color: C.muted }}>{hint}</div>}
        </div>
        {spark && <Sparkline values={spark} color={accent} />}
      </div>
    </div>
  );
}

function Legend({ items }) {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1">
      {items.map(([label, color, kind]) => (
        <span key={label} className="flex items-center gap-1.5 text-xs" style={{ color: C.sub }}>
          {kind === 'line'
            ? <span className="inline-block w-4 h-0.5 rounded" style={{ background: color }} />
            : <span className="inline-block w-2.5 h-2.5 rounded-sm" style={{ background: color }} />}
          {label}
        </span>
      ))}
    </div>
  );
}

function Tooltip({ x, y, children, containerW }) {
  const left = Math.min(Math.max(x, 80), containerW - 80);
  return (
    <div className="absolute pointer-events-none z-10 rounded-lg px-3 py-2 text-xs shadow-xl"
      style={{ left, top: y, transform: 'translate(-50%, -100%)', background: '#1e293b', border: '1px solid rgba(148,163,184,0.25)', color: C.ink, minWidth: 140 }}>
      {children}
    </div>
  );
}

/* ---------- ustunli grafik (ustma-ust) + ixtiyoriy chiziq ---------- */

function StackedBars({ data, keys, line, height = 220, format = fmt }) {
  const [ref, width] = useWidth();
  const [hover, setHover] = useState(null);
  const padL = 62; const padB = 22; const padT = 10;
  const innerW = width - padL; const innerH = height - padB - padT;
  const totals = data.map((d) => keys.reduce((s, k) => s + (d[k.key] || 0), 0));
  const lineMax = line ? Math.max(...data.map((d) => d[line.key] || 0)) : 0;
  const max = Math.max(1, ...totals, lineMax);
  // "Chiroyli" shkala: qadam 1 / 2 / 2.5 / 5 × 10^n, ko'pi bilan 5 oraliq (butun sonlar)
  const { nice, ticks } = (() => {
    const raw = max / 5; const mag = 10 ** Math.floor(Math.log10(raw));
    const step = Math.max(1, [1, 2, 2.5, 5, 10].map((m) => m * mag).find((st) => st >= raw && (st < 1 || Number.isInteger(st))) || mag * 10);
    const top = Math.max(step, Math.ceil(max / step) * step);
    return { nice: top, ticks: Array.from({ length: Math.round(top / step) + 1 }, (_, i) => i * step) };
  })();
  const step = innerW / Math.max(1, data.length);
  const barW = Math.max(2, Math.min(28, step * 0.62));
  const y = (v) => padT + innerH - (v / nice) * innerH;
  const labelEvery = Math.ceil(data.length / Math.max(2, Math.floor(innerW / 56)));

  return (
    <div ref={ref} className="relative w-full" onMouseLeave={() => setHover(null)}>
      <svg width={width} height={height} role="img" aria-label="Kunlik grafik">
        {ticks.map((v) => (
          <g key={v}>
            <line x1={padL} x2={width} y1={y(v)} y2={y(v)} stroke={C.grid} strokeWidth="1" />
            <text x={padL - 8} y={y(v) + 4} textAnchor="end" fontSize="10.5" fill={C.muted}>{compact(v)}</text>
          </g>
        ))}
        {data.map((d, i) => {
          const cx = padL + step * i + step / 2;
          let acc = 0;
          const segs = keys.map((k, ki) => {
            const v = d[k.key] || 0;
            if (!v) return null;
            const y0 = y(acc); acc += v; const y1 = y(acc);
            const top = keys.slice(ki + 1).every((kk) => !d[kk.key]);
            const h = Math.max(0, y0 - y1 - (acc - v > 0 ? 2 : 0)); // segmentlar orasida 2px
            return top
              ? <path key={k.key} d={roundedTop(cx - barW / 2, y1, barW, h, Math.min(4, barW / 2))} fill={k.color} />
              : <rect key={k.key} x={cx - barW / 2} y={y1} width={barW} height={h} fill={k.color} />;
          });
          return (
            <g key={d.date}>
              {segs}
              <rect x={padL + step * i} y={padT} width={step} height={innerH} fill="transparent"
                onMouseEnter={() => setHover(i)} />
              {hover === i && <line x1={cx} x2={cx} y1={padT} y2={padT + innerH} stroke="rgba(148,163,184,0.35)" strokeDasharray="3 3" />}
              {i % labelEvery === 0 && (
                <text x={cx} y={height - 6} textAnchor="middle" fontSize="10.5" fill={C.muted}>{shortDate(d.date)}</text>
              )}
            </g>
          );
        })}
        {line && (
          <>
            <polyline fill="none" stroke={line.color} strokeWidth="2" strokeLinejoin="round"
              points={data.map((d, i) => `${padL + step * i + step / 2},${y(d[line.key] || 0)}`).join(' ')} />
            {hover !== null && (
              <circle cx={padL + step * hover + step / 2} cy={y(data[hover][line.key] || 0)} r="4.5"
                fill={line.color} stroke={C.surface} strokeWidth="2" />
            )}
          </>
        )}
      </svg>
      {hover !== null && (
        <Tooltip x={padL + step * hover + step / 2} y={y(totals[hover]) - 6} containerW={width}>
          <div className="font-semibold mb-1">{shortDate(data[hover].date)}</div>
          {keys.map((k) => (
            <div key={k.key} className="flex justify-between gap-4">
              <span className="flex items-center gap-1.5" style={{ color: C.sub }}>
                <span className="inline-block w-2 h-2 rounded-sm" style={{ background: k.color }} />{k.label}
              </span>
              <span className="tabular-nums">{format(data[hover][k.key])}</span>
            </div>
          ))}
          {line && (
            <div className="flex justify-between gap-4">
              <span className="flex items-center gap-1.5" style={{ color: C.sub }}>
                <span className="inline-block w-3 h-0.5" style={{ background: line.color }} />{line.label}
              </span>
              <span className="tabular-nums">{format(data[hover][line.key])}</span>
            </div>
          )}
          {keys.length > 1 && (
            <div className="flex justify-between gap-4 mt-1 pt-1" style={{ borderTop: '1px solid rgba(148,163,184,0.2)' }}>
              <span style={{ color: C.sub }}>Jami</span><span className="tabular-nums font-semibold">{format(totals[hover])}</span>
            </div>
          )}
        </Tooltip>
      )}
    </div>
  );
}

function roundedTop(x, y, w, h, r) {
  if (h <= 0) return '';
  const rr = Math.min(r, h);
  return `M${x},${y + h} V${y + rr} Q${x},${y} ${x + rr},${y} H${x + w - rr} Q${x + w},${y} ${x + w},${y + rr} V${y + h} Z`;
}

/* ---------- ulush chizig'i (100%) ---------- */

function SplitBar({ items }) {
  const total = items.reduce((s, i) => s + i.value, 0);
  if (!total) return <p className="text-sm" style={{ color: C.muted }}>Ma'lumot yo'q</p>;
  return (
    <div>
      <div className="flex h-3.5 w-full gap-0.5 rounded-full overflow-hidden">
        {items.filter((i) => i.value).map((i) => (
          <div key={i.label} title={`${i.label}: ${fmt(i.value)} (${pct(i.value, total)}%)`}
            style={{ width: `${(i.value / total) * 100}%`, background: i.color }} />
        ))}
      </div>
      <div className="mt-3 space-y-1.5">
        {items.map((i) => (
          <div key={i.label} className="flex items-center justify-between text-sm">
            <span className="flex items-center gap-2" style={{ color: C.sub }}>
              <span className="inline-block w-2.5 h-2.5 rounded-sm" style={{ background: i.color }} />{i.label}
            </span>
            <span className="tabular-nums" style={{ color: C.ink }}>
              {i.display ?? fmt(i.value)} <span style={{ color: C.muted }}>· {pct(i.value, total)}%</span>
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ---------- voronka ---------- */

function Funnel({ steps }) {
  const max = Math.max(1, steps[0]?.value || 0);
  const ramp = ['#cde2fb', '#86b6ef', '#3987e5', '#1c5cab'];
  return (
    <div className="space-y-3">
      {steps.map((s, i) => (
        <div key={s.label}>
          <div className="flex items-baseline justify-between text-sm mb-1">
            <span style={{ color: C.sub }}>{s.label}</span>
            <span className="tabular-nums" style={{ color: C.ink }}>
              <b>{fmt(s.value)}</b>
              {i > 0 && <span className="ml-2 text-xs" style={{ color: C.muted }}>{pct(s.value, steps[i - 1].value)}% oldingisidan</span>}
            </span>
          </div>
          <div className="h-3 rounded-full" style={{ background: 'rgba(148,163,184,0.08)' }}>
            <div className="h-3 rounded-full" style={{ width: `${Math.max(1.5, (s.value / max) * 100)}%`, background: ramp[i] }} />
          </div>
        </div>
      ))}
    </div>
  );
}

/* ---------- issiqlik xaritasi: hafta kuni × soat ---------- */

function Heatmap({ grid }) {
  const [hover, setHover] = useState(null);
  const max = Math.max(1, ...grid.flat());
  const color = (v) => (v ? SEQ[Math.min(SEQ.length - 1, Math.floor((v / max) * (SEQ.length - 0.01)))] : 'rgba(148,163,184,0.06)');
  let best = null;
  grid.forEach((row, d) => row.forEach((v, h) => { if (v && (!best || v > best.v)) best = { d, h, v }; }));
  return (
    <div>
      <div className="overflow-x-auto">
        <div className="grid gap-[3px] min-w-[560px]" style={{ gridTemplateColumns: '28px repeat(24, minmax(0,1fr))' }}>
          {grid.map((row, d) => (
            <div key={d} className="contents">
              <div className="text-[11px] self-center" style={{ color: C.muted }}>{WEEKDAYS[d]}</div>
              {row.map((v, h) => (
                <div key={h} className="aspect-square rounded-[4px] cursor-default"
                  style={{ background: color(v), outline: hover && hover.d === d && hover.h === h ? `2px solid ${C.ink}` : 'none' }}
                  onMouseEnter={() => setHover({ d, h, v })} onMouseLeave={() => setHover(null)}
                  title={`${WEEKDAYS_FULL[d]}, ${String(h).padStart(2, '0')}:00 — ${v} ta to'lov`} />
              ))}
            </div>
          ))}
          <div />
          {Array.from({ length: 24 }, (_, h) => (
            <div key={h} className="text-[10px] text-center" style={{ color: C.muted }}>{h % 3 === 0 ? h : ''}</div>
          ))}
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 mt-3 text-xs" style={{ color: C.sub }}>
        <span>
          {hover ? `${WEEKDAYS_FULL[hover.d]}, ${String(hover.h).padStart(2, '0')}:00 — ${hover.v} ta to'lov`
            : best ? <>🔥 Eng faol: <b style={{ color: C.ink }}>{WEEKDAYS_FULL[best.d]}, {String(best.h).padStart(2, '0')}:00</b> — push uchun yaxshi vaqt</>
              : "Bu davrda to'lov yo'q"}
        </span>
        <span className="flex items-center gap-1.5">
          kam <span className="inline-flex gap-[2px]">{SEQ.map((c) => <span key={c} className="w-3 h-2.5 rounded-sm" style={{ background: c }} />)}</span> ko'p
        </span>
      </div>
    </div>
  );
}

/* ---------- sahifa ---------- */

function Overview() {
  const [days, setDays] = useState(30);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [updated, setUpdated] = useState(null);

  const load = useCallback(() => {
    fetchJSON(`/manage/dashboard/?days=${days}`)
      .then((d) => { setData(d); setError(''); setUpdated(new Date()); })
      .catch(() => setError("Ma'lumot yuklanmadi. Admin huquqi bilan kirganingizni tekshiring."));
  }, [days]);

  useEffect(() => {
    load();
    const id = setInterval(load, 60000); // har daqiqada yangilanadi
    return () => clearInterval(id);
  }, [load]);

  const k = data?.kpi;
  const rev = data?.revenue_daily ?? [];
  const usersDaily = data?.users_daily ?? [];
  const planColors = useMemo(() => [C.s1, C.s2, C.s3], []);

  return (
    <div className="px-4 sm:px-8 py-6 max-w-[1400px] mx-auto">
      {/* sarlavha + davr */}
      <div className="flex flex-wrap items-end justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold" style={{ color: C.ink }}>📊 Dashboard</h1>
          <p className="text-sm mt-1" style={{ color: C.sub }}>
            PRO sotuvlar va foydalanuvchilar
            {updated && <> · yangilandi {updated.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}</>}
          </p>
        </div>
        <div className="flex gap-1 p-1 rounded-xl" style={{ background: 'rgba(15,23,42,0.82)', border: '1px solid rgba(148,163,184,0.12)' }}>
          {PERIODS.map(([d, label]) => (
            <button key={d} onClick={() => setDays(d)}
              className="px-3.5 py-1.5 text-sm rounded-lg cursor-pointer transition-colors"
              style={days === d ? { background: C.s1, color: '#fff' } : { color: C.sub }}>
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="mb-4 rounded-xl px-4 py-3 text-sm" style={{ background: 'rgba(208,59,59,0.12)', color: '#fca5a5' }}>⚠ {error}</div>}
      {!data && !error && <div className="text-sm" style={{ color: C.sub }}>Yuklanmoqda…</div>}

      {data && (
        <div className="space-y-5">
          {/* KPI */}
          <div className="grid gap-4 grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
            <Kpi label="Daromad" value={compact(k.revenue)} hint={money(k.revenue)}
              delta={<Delta cur={k.revenue} prev={k.revenue_prev} />} spark={rev.map((r) => r.payme + r.click)} accent={C.s1} />
            <Kpi label="Sotuvlar" value={fmt(k.sales)} hint="to'langan buyurtma"
              delta={<Delta cur={k.sales} prev={k.sales_prev} />} spark={rev.map((r) => r.sales)} accent={C.s1} />
            <Kpi label="O'rtacha chek" value={compact(k.avg_check)} hint={money(k.avg_check)} />
            <Kpi label="Yangi foydalanuvchi" value={fmt(k.new_users)} hint="mehmon + ro'yxat"
              delta={<Delta cur={k.new_users} prev={k.new_users_prev} />}
              spark={usersDaily.map((u) => u.guests + u.direct)} accent={C.s2} />
            <Kpi label="Telegram'ga o'tdi" value={fmt(k.converted)} hint={`mehmondan · ${pct(k.converted, k.new_users)}% yangilardan`}
              delta={<Delta cur={k.converted} prev={k.converted_prev} />} spark={usersDaily.map((u) => u.converted)} accent={C.s3} />
            <Kpi label="Faol PRO" value={fmt(k.active_pro)} hint={`${fmt(k.expiring_7d)} tasi 7 kunda tugaydi`} />
          </div>

          {/* daromad + insight */}
          <div className="grid gap-5 grid-cols-1 xl:grid-cols-3">
            <Card className="xl:col-span-2" title="Kunlik daromad" sub="To'lov tizimi bo'yicha, so'm"
              right={<Legend items={[['Payme', C.s1], ['Click', C.s2]]} />}>
              <StackedBars data={rev} keys={[{ key: 'payme', label: 'Payme', color: C.s1 }, { key: 'click', label: 'Click', color: C.s2 }]} format={money} height={300} />
            </Card>
            <div className="flex flex-col gap-5">
              <Card title="💸 Yarim qolgan to'lovlar" sub="To'lov oynasini ochib, to'lamagan va keyin ham sotib olmaganlar">
                <div className="text-3xl font-bold tabular-nums" style={{ color: C.ink }}>{money(k.abandoned_sum)}</div>
                <p className="text-sm mt-2" style={{ color: C.sub }}>
                  <b style={{ color: C.ink }}>{fmt(k.abandoned_users)} kishi</b> to'lovga yaqin kelgan.
                  Ularga eslatma yoki chegirma push'i yuborilsa, bu summaning bir qismi qaytadi.
                </p>
                {k.revenue > 0 && (
                  <p className="text-xs mt-3" style={{ color: C.muted }}>
                    Hozirgi daromadning {pct(k.abandoned_sum, k.revenue)}% iga teng imkoniyat.
                  </p>
                )}
              </Card>
              <Card title="To'lov tizimlari">
                <SplitBar items={['payme', 'click']
                  .map((p) => data.providers.find((x) => x.provider === p) ?? { provider: p, revenue: 0 })
                  .map((p) => ({ label: PROVIDER[p.provider] ?? p.provider, value: p.revenue, display: compact(p.revenue), color: p.provider === 'click' ? C.s2 : C.s1 }))} />
              </Card>
            </div>
          </div>

          {/* foydalanuvchilar + voronka */}
          <div className="grid gap-5 grid-cols-1 xl:grid-cols-3">
            <Card className="xl:col-span-2" title="Kunlik yangi foydalanuvchilar" sub="Chiziq — shu kuni mehmondan Telegram orqali ro'yxatdan o'tganlar"
              right={<Legend items={[['Mehmon', C.s1], ["To'g'ridan ro'yxat", C.s2], ["Mehmondan o'tdi", C.s3, 'line']]} />}>
              <StackedBars data={usersDaily}
                keys={[{ key: 'guests', label: 'Mehmon', color: C.s1 }, { key: 'direct', label: "To'g'ridan ro'yxat", color: C.s2 }]}
                line={{ key: 'converted', label: "Mehmondan o'tdi", color: C.s3 }} />
            </Card>
            <Card title="Voronka" sub="Shu davrda">
              <Funnel steps={[
                { label: 'Yangi kelganlar', value: data.funnel.new_users },
                { label: "Ro'yxatdan o'tgan", value: data.funnel.registered },
                { label: "To'lagan", value: data.funnel.paid_users },
                { label: 'Qayta sotib olgan', value: data.funnel.repeat_users },
              ]} />
            </Card>
          </div>

          {/* tariflar, issiqlik xaritasi, auditoriya */}
          <div className="grid gap-5 grid-cols-1 xl:grid-cols-3">
            <Card title="Tariflar" sub="Sotuvlar soni bo'yicha">
              <SplitBar items={data.plans.map((p, i) => ({
                label: p.title, value: p.sales, display: `${fmt(p.sales)} ta · ${compact(p.revenue)}`, color: planColors[i] ?? C.muted,
              }))} />
              {data.plans[0] && data.kpi.sales > 0 && pct(data.plans[0].sales, data.kpi.sales) >= 70 && (
                <p className="text-xs mt-4" style={{ color: C.muted }}>
                  💡 Sotuvlarning {pct(data.plans[0].sales, data.kpi.sales)}% i «{data.plans[0].title}». Uzunroq tarifga chegirma
                  o'rtacha chekni oshirishi mumkin.
                </p>
              )}
            </Card>
            <Card className="xl:col-span-2" title="Qachon sotib olishadi" sub="To'lovlar: hafta kuni × soat (Toshkent vaqti)">
              <Heatmap grid={data.heatmap} />
            </Card>
          </div>

          <div className="grid gap-5 grid-cols-1 xl:grid-cols-3">
            <Card title="Auditoriya" sub={`Jami ${fmt(data.totals.users)} foydalanuvchi`}>
              <p className="text-xs uppercase tracking-wider mb-2" style={{ color: C.muted }}>Platforma (push faol)</p>
              <SplitBar items={[
                { label: 'Android', value: data.platforms.android || 0, color: C.s3 },
                { label: 'iOS', value: data.platforms.ios || 0, color: C.s1 },
              ]} />
              <p className="text-xs uppercase tracking-wider mt-5 mb-2" style={{ color: C.muted }}>Ilova tili</p>
              <SplitBar items={Object.entries(data.languages).sort((a, b) => b[1] - a[1]).slice(0, 3)
                .map(([code, n], i) => ({ label: LANGS[code] ?? code, value: n, color: [C.s1, C.s2, C.s3][i] }))} />
              <div className="grid grid-cols-2 gap-3 mt-5 text-sm">
                <div><div style={{ color: C.muted }} className="text-xs">O'quvchilar</div><b style={{ color: C.ink }}>{fmt(data.totals.students)}</b></div>
                <div><div style={{ color: C.muted }} className="text-xs">Mehmonlar</div><b style={{ color: C.ink }}>{fmt(data.totals.guests)}</b></div>
                <div><div style={{ color: C.muted }} className="text-xs">Jami daromad</div><b style={{ color: C.ink }}>{compact(data.totals.revenue)}</b></div>
                <div><div style={{ color: C.muted }} className="text-xs">Jami sotuv</div><b style={{ color: C.ink }}>{fmt(data.totals.sales)}</b></div>
              </div>
            </Card>

            <Card className="xl:col-span-2" title="So'nggi buyurtmalar" sub="Har daqiqada yangilanadi">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs uppercase tracking-wider" style={{ color: C.muted }}>
                      <th className="py-2 pr-3 font-medium">Vaqt</th>
                      <th className="py-2 pr-3 font-medium">Foydalanuvchi</th>
                      <th className="py-2 pr-3 font-medium">Tarif</th>
                      <th className="py-2 pr-3 font-medium text-right">Summa</th>
                      <th className="py-2 pr-3 font-medium">Tizim</th>
                      <th className="py-2 font-medium">Holat</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.recent.map((o) => {
                      const st = STATUS[o.status] ?? { label: o.status, color: C.muted, icon: '•' };
                      return (
                        <tr key={o.id} style={{ borderTop: '1px solid rgba(148,163,184,0.08)' }}>
                          <td className="py-2.5 pr-3 whitespace-nowrap tabular-nums" style={{ color: C.sub }}>{time(o.paid_at || o.created_at)}</td>
                          <td className="py-2.5 pr-3">
                            <div style={{ color: C.ink }} className="truncate max-w-[180px]">{o.name || '—'}</div>
                            <div className="text-xs tabular-nums" style={{ color: C.muted }}>{o.phone}</div>
                          </td>
                          <td className="py-2.5 pr-3" style={{ color: C.ink }}>{o.title}</td>
                          <td className="py-2.5 pr-3 text-right tabular-nums" style={{ color: C.ink }}>{fmt(o.amount)}</td>
                          <td className="py-2.5 pr-3" style={{ color: C.sub }}>{PROVIDER[o.provider] ?? o.provider}</td>
                          <td className="py-2.5">
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium"
                              style={{ color: st.color, background: `${st.color}1f` }}>
                              <span aria-hidden="true">{st.icon}</span>{st.label}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

/* ---------- tablar: Umumiy (faqat shef) · Foydalanuvchilar (shef va operator) ---------- */

export default function Dashboard() {
  const { isOperator } = useAuth();
  const [params, setParams] = useSearchParams();
  const tab = isOperator ? 'users' : (params.get('tab') === 'users' ? 'users' : 'overview');
  const tabs = isOperator ? [['users', '📞 Foydalanuvchilar']] : [['overview', '📊 Umumiy'], ['users', '📞 Foydalanuvchilar']];
  return (
    <div>
      <div className="px-4 sm:px-8 pt-5 max-w-[1400px] mx-auto">
        <div className="flex gap-1 border-b" style={{ borderColor: 'rgba(148,163,184,0.15)' }}>
          {tabs.map(([key, label]) => (
            <button key={key} onClick={() => setParams(key === 'overview' ? {} : { tab: key })}
              className="px-4 py-2.5 text-sm font-semibold cursor-pointer -mb-px border-b-2 transition-colors"
              style={tab === key ? { color: C.ink, borderColor: C.s1 } : { color: C.sub, borderColor: 'transparent' }}>
              {label}
            </button>
          ))}
        </div>
      </div>
      {tab === 'users' ? <CallList /> : <Overview />}
    </div>
  );
}
