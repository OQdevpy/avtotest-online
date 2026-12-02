// Formatlangan matn muharriri (CKEditor 5): qalin/kursiv, rang, ro'yxat, havola,
// jadval va MATN ICHIDA RASM. Rasm tanlansa yoki Ctrl+V bilan qo'yilsa — backend'ga
// yuklanadi (`uploadUrl`) va <img> sifatida joylashadi. HTML backend'da tozalanadi.
import { useMemo } from 'react';
import { CKEditor } from '@ckeditor/ckeditor5-react';
import {
  ClassicEditor, Essentials, Paragraph, Heading, Bold, Italic, Underline, Strikethrough,
  FontColor, FontBackgroundColor, Link, List, BlockQuote, Alignment, Table, TableToolbar,
  Image, ImageCaption, ImageResize, ImageStyle, ImageToolbar, ImageUpload, ImageInsertViaUrl,
  PasteFromOffice, RemoveFormat, HorizontalLine, Undo, AutoLink,
} from 'ckeditor5';
import uzTranslations from 'ckeditor5/translations/uz.js';
import 'ckeditor5/ckeditor5.css';
import { uploadFile } from '../services/api';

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

export default function RichEditor({ value, onChange, uploadUrl, placeholder }) {
  const config = useMemo(() => ({
    licenseKey: 'GPL',
    language: 'uz',
    translations: [uzTranslations],
    placeholder: placeholder || "Izoh matni... (rasmni nusxalab Ctrl+V bilan qo'yish mumkin)",
    plugins: [
      Essentials, Paragraph, Heading, Bold, Italic, Underline, Strikethrough, FontColor,
      FontBackgroundColor, Link, AutoLink, List, BlockQuote, Alignment, Table, TableToolbar,
      Image, ImageCaption, ImageResize, ImageStyle, ImageToolbar, ImageUpload, ImageInsertViaUrl,
      PasteFromOffice, RemoveFormat, HorizontalLine, Undo,
    ],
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
    <div className="rich-editor text-slate-900">
      <CKEditor
        editor={ClassicEditor}
        config={config}
        data={value || ''}
        onChange={(_, editor) => onChange(editor.getData())}
      />
    </div>
  );
}

/** Saqlangan (backend'da tozalangan) HTML'ni ko'rsatish. Rasm yo'llari nisbiy bo'lishi mumkin. */
export function RichView({ html, mediaBase = '' }) {
  const fixed = (html || '').replace(/src="\/media\//g, `src="${mediaBase}/media/`);
  return <div className="rich-view" dangerouslySetInnerHTML={{ __html: fixed }} />;
}
