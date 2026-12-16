// Avtomatik yangilanish (electron-updater, "generic" server).
//
// Manzil package.json → build.publish.url (serverdagi backend/media/desktop/...).
// U yerga yangi versiyaning 3 fayli qo'yiladi: `latest.yml`, `... Setup X.exe`,
// `... Setup X.exe.blockmap`. Internet bo'lmasa tekshiruv jimgina o'tkazib
// yuboriladi — ilova odatdagidek ishlayveradi.
//
// Imtihon paytida hech narsa chiqmaydi: yangi versiya fonda yuklanadi va
// ilova yopilganda o'rnatiladi. Faqat kirish sahifasida turgan bo'lsa,
// "hozir yangilansinmi?" deb so'raladi.
const { app, dialog, BrowserWindow } = require('electron');
const fs = require('fs');
const path = require('path');

const CHECK_EVERY_MS = 4 * 60 * 60 * 1000;
const FIRST_CHECK_DELAY_MS = 15 * 1000;

function log(...parts) {
  try {
    const file = path.join(app.getPath('userData'), 'updater.log');
    if (fs.existsSync(file) && fs.statSync(file).size > 512 * 1024) fs.renameSync(file, `${file}.old`);
    const line = `${new Date().toISOString()} ${parts.join(' ')}\n`;
    fs.appendFileSync(file, line);
  } catch {
    // log yozilmasa ham yangilanish ishlayveradi
  }
}

function onLoginPage(win) {
  try {
    return /#\/login\b/.test(win.webContents.getURL());
  } catch {
    return false;
  }
}

function setupAutoUpdate() {
  if (!app.isPackaged) return;

  let autoUpdater;
  try {
    ({ autoUpdater } = require('electron-updater'));
  } catch (error) {
    log('electron-updater topilmadi:', error.message);
    return;
  }

  autoUpdater.autoDownload = true;
  autoUpdater.autoInstallOnAppQuit = true;
  // electron-updater'ning o'z xabarlari ham (masalan, differensial yuklash
  // qancha yuklagani yoki nega to'liq yuklashga o'tgani) shu log'ga yoziladi.
  autoUpdater.logger = {
    info: (msg) => log(String(msg)),
    warn: (msg) => log('ogohlantirish:', String(msg)),
    error: (msg) => log('xato:', String(msg)),
    debug: () => {},
  };

  let asked = false;

  autoUpdater.on('update-available', (info) => log('yangi versiya:', info.version, '- yuklanmoqda'));
  autoUpdater.on('update-not-available', () => log('yangi versiya yo\'q'));
  autoUpdater.on('error', (error) => log('xato:', error?.message || String(error)));
  autoUpdater.on('update-downloaded', async (info) => {
    log('yuklandi:', info.version, '- ilova yopilganda o\'rnatiladi');
    const [win] = BrowserWindow.getAllWindows();
    if (asked || !win || !onLoginPage(win)) return;
    asked = true;
    const { response } = await dialog.showMessageBox(win, {
      type: 'info',
      title: 'Yangilanish',
      message: `Yangi versiya (${info.version}) yuklandi.`,
      detail: 'Hozir o\'rnatilsinmi? Dastur yopilib, bir necha soniyada qayta ochiladi.\n'
        + '«Keyinroq» bosilsa, dastur yopilganda o\'rnatiladi.',
      buttons: ['Hozir yangilash', 'Keyinroq'],
      defaultId: 0,
      cancelId: 1,
      noLink: true,
    });
    if (response === 0) {
      log('hozir o\'rnatilmoqda:', info.version);
      setImmediate(() => autoUpdater.quitAndInstall(true, true));
    }
  });

  const check = () => {
    autoUpdater.checkForUpdates().catch((error) => log('tekshiruv xatosi:', error?.message || String(error)));
  };
  setTimeout(check, FIRST_CHECK_DELAY_MS);
  setInterval(check, CHECK_EVERY_MS);
}

module.exports = { setupAutoUpdate };
