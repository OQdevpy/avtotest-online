// Formatlangan matn muharriri (CKEditor 5): qalin/kursiv, rang, ro'yxat, havola,
// jadval va MATN ICHIDA RASM. Rasm tanlansa yoki Ctrl+V bilan qo'yilsa — backend'ga
// yuklanadi (`uploadUrl`) va <img> sifatida joylashadi. HTML backend'da tozalanadi.
import { useMemo, useRef, useState, useEffect } from 'react';
import { CKEditor } from '@ckeditor/ckeditor5-react';
import {
  ClassicEditor, Essentials, Paragraph, Heading, Bold, Italic, Underline, Strikethrough,
  FontColor, FontBackgroundColor, Link, List, BlockQuote, Alignment, Table, TableToolbar,
  Image, ImageCaption, ImageResize, ImageStyle, ImageToolbar, ImageUpload, ImageInsertViaUrl,
  PasteFromOffice, RemoveFormat, HorizontalLine, Undo, AutoLink, GeneralHtmlSupport,
} from 'ckeditor5';
import uzTranslations from 'ckeditor5/translations/uz.js';
import 'ckeditor5/ckeditor5.css';
import { uploadFile, fetchJSON } from '../services/api';

// Rang palitrasi — ilovadagi ranglar bilan mos
const COLORS = [
  { color: '#DC2626', label: 'Qizil' }, { color: '#16A34A', label: 'Yashil' },
  { color: '#2563EB', label: 'Ko\'k' }, { color: '#D97706', label: 'Sariq' },
  { color: '#7C3AED', label: 'Binafsha' }, { color: '#111827', label: 'Qora' },
];

function uploadAdapterPlugin(uploadUrl) {
  return function UploadAdapter(editor) {
    editor.plugins.get('FileRepository').createUploadAdapter = (loader) => ({
      async upload() {
        const file = await loader.file;
        const result = await uploadFile(uploadUrl, file, 'file');
        if (!result?.url) throw new Error('Rasm yuklanmadi');
        return { default: result.url };
      },
      abort() {},
    });
  };
}

export default function RichEditor({ value, onChange, uploadUrl = '/manage/rich-image/', placeholder, signs = false, minHeight }) {
  const editorRef = useRef(null);
  const [picker, setPicker] = useState(false);
  const config = useMemo(() => ({
    licenseKey: 'GPL',
    language: 'uz',
    translations: [uzTranslations],
    placeholder: placeholder || "Izoh matni... (rasmni nusxalab Ctrl+V bilan qo'yish mumkin)",
    plugins: [
      Essentials, Paragraph, Heading, Bold, Italic, Underline, Strikethrough, FontColor,
      FontBackgroundColor, Link, AutoLink, List, BlockQuote, Alignment, Table, TableToolbar,
      Image, ImageCaption, ImageResize, ImageStyle, ImageToolbar, ImageUpload, ImageInsertViaUrl,
      PasteFromOffice, RemoveFormat, HorizontalLine, Undo, GeneralHtmlSupport,
    ],
    // Yo'l belgisi rasmi: <img data-sign="3.1"> — ilova uni belgining joriy rasmi bilan ko'rsatadi
    htmlSupport: { allow: [{ name: 'img', attributes: ['data-sign'] }] },
    extraPlugins: uploadUrl ? [uploadAdapterPlugin(uploadUrl)] : [],
    toolbar: {
      items: [
        'undo', 'redo', '|', 'heading', '|', 'bold', 'italic', 'underline', 'strikethrough',
        'fontColor', 'fontBackgroundColor', 'removeFormat', '|', 'bulletedList', 'numberedList',
        'alignment', '|', 'link', 'uploadImage', 'insertTable', 'blockQuote', 'horizontalLine',
      ],
      shouldNotGroupWhenFull: false,
    },
    heading: {
      options: [
        { model: 'paragraph', title: 'Matn', class: 'ck-heading_paragraph' },
        { model: 'heading3', view: 'h3', title: 'Sarlavha', class: 'ck-heading_heading3' },
        { model: 'heading4', view: 'h4', title: 'Kichik sarlavha', class: 'ck-heading_heading4' },
      ],
    },
    fontColor: { colors: COLORS, columns: 6 },
    fontBackgroundColor: { colors: COLORS.map((c) => ({ ...c, color: c.color + '33' })), columns: 6 },
    image: {
      toolbar: ['imageTextAlternative', 'toggleImageCaption', '|', 'imageStyle:inline', 'imageStyle:block', '|', 'resizeImage'],
      resizeOptions: [
        { name: 'resizeImage:original', value: null, label: 'Asl' },
        { name: 'resizeImage:50', value: '50', label: '50%' },
        { name: 'resizeImage:75', value: '75', label: '75%' },
      ],
      upload: { types: ['jpeg', 'png', 'gif', 'webp'] },
    },
    table: { contentToolbar: ['tableColumn', 'tableRow', 'mergeTableCells'] },
    link: { defaultProtocol: 'https://', addTargetToExternalLinks: true },
  }), [uploadUrl, placeholder]);

  return (
    <div className="rich-editor text-slate-900" style={minHeight ? { '--rich-min': `${minHeight}px` } : undefined}>
      {signs && (
        <div className="flex justify-end mb-1">
          <button type="button" onClick={() => setPicker(true)}
            className="text-xs px-2 py-1 rounded bg-rose-600 text-white hover:bg-rose-700">🚦 Belgi qo'yish</button>
        </div>
      )}
      <CKEditor
        editor={ClassicEditor}
        config={config}
        data={value || ''}
        onReady={(editor) => { editorRef.current = editor; }}
        onChange={(_, editor) => onChange(editor.getData())}
      />
      {picker && (
        <SignPicker
          onClose={() => setPicker(false)}
          onPick={(sign) => {
            const editor = editorRef.current;
            if (editor) {
              const html = `<img data-sign="${sign.code}" alt="${sign.code}" src="${sign.image_url || ''}">`;
              editor.model.insertContent(editor.data.toModel(editor.data.processor.toView(html)));
            }
            setPicker(false);
          }}
        />
      )}
    </div>
  );
}

/** Saqlangan (backend'da tozalangan) HTML'ni ko'rsatish. Rasm yo'llari nisbiy bo'lishi mumkin. */
export function RichView({ html, mediaBase = '' }) {
  const fixed = (html || '').replace(/src="\/media\//g, `src="${mediaBase}/media/`);
  return <div className="rich-view" dangerouslySetInnerHTML={{ __html: fixed }} />;
}

/** Yo'l belgisini tanlash oynasi (rasmi borlar ko'rsatiladi, kod yoki nom bo'yicha qidiruv). */
function SignPicker({ onPick, onClose }) {
  const [signs, setSigns] = useState([]);
  const [q, setQ] = useState('');
  useEffect(() => { fetchJSON('/manage/rules/signs/').then(setSigns).catch(() => setSigns([])); }, []);
  const k = q.trim().toLowerCase();
  const list = signs.filter((s) => !k || s.code.startsWith(k) || (s.name_uz || '').toLowerCase().includes(k));
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60" onClick={onClose}>
      <div className="bg-slate-900 border border-slate-700 rounded-xl p-4 w-[720px] max-w-[95vw] max-h-[80vh] flex flex-col" onClick={(e) => e.stopPropagation()}>
        <div className="flex gap-2 mb-3">
          <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder="Belgi raqami yoki nomi (masalan 3.1)"
            className="flex-1 bg-slate-800 border border-slate-600 rounded px-3 py-2 text-white text-sm outline-none" />
          <button onClick={onClose} className="px-3 rounded bg-slate-700 text-white text-sm">Yopish</button>
        </div>
        <div className="grid grid-cols-4 gap-2 overflow-auto">
          {list.slice(0, 200).map((s) => (
            <button key={s.id} onClick={() => onPick(s)}
              className="flex flex-col items-center gap-1 p-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-white">
              {s.image_url ? <img src={s.image_url} alt={s.code} className="w-14 h-14 object-contain bg-white rounded" />
                : <span className="w-14 h-14 flex items-center justify-center rounded border-2 border-rose-500 text-rose-300 text-sm font-bold">{s.code}</span>}
              <span className="text-xs text-blue-300 font-bold">{s.code}</span>
              <span className="text-[11px] leading-tight text-center line-clamp-2">{s.name_uz}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
