// Windows NSIS o'rnatuvchisini Linux'da wine'siz yig'ish.
//
//   cd frontend && npx vite build && node ../deploy/desktop/build-win.cjs .
//
// electron-builder uninstaller'ni ajratib olish uchun wine ishlatadi; macOS
// Catalina+ dagi kabi JS `UninstallerReader` ni yoqsak, wine kerak bo'lmaydi.
const path = require('path');

const dir = path.resolve(process.argv[2] || '.');
const req = (m) => require(require.resolve(m, { paths: [dir] }));
const mv = req('app-builder-lib/out/util/macosVersion');
mv.isMacOsCatalina = () => true;
const { build } = req('electron-builder');

build({ projectDir: dir, win: ['nsis'], x64: true, publish: 'never' })
  .then((r) => console.log('TAYYOR:', r.filter((f) => f.endsWith('.exe')).join(', ')))
  .catch((e) => { console.error(e); process.exit(1); });
