// Uch til yorliqlari: o'zbek (lotin), rus, o'zbek (kirill)
import { LANGS } from './formStyles';

export default function LangTabs({ value, onChange }) {
  return (
    <div className="flex gap-1">
      {LANGS.map((l) => (
        <button key={l.code} type="button" onClick={() => onChange(l.code)}
          className={`px-3 py-1.5 rounded-md text-sm font-semibold ${value === l.code ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'}`}>
          {l.label}
        </button>
      ))}
    </div>
  );
}

