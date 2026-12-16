import { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Navbar from './Navbar';
import { useData } from '../context/DataContext';
import { PREVIEW_NOTICE } from '../utils/newLatin';

export default function Layout() {
  // Navbar'dagi sahifaga xos joylar (sarlavha va tugmalar) — sahifalar unga portal qiladi
  const [navbarSlot, setNavbarSlot] = useState(null);
  const [navbarTitleSlot, setNavbarTitleSlot] = useState(null);
  const { isPreview } = useData();

  return (
    <>
      <div className="bg-wrap" />
      <div className="hex-pattern" />
      <div className="relative z-1 h-screen flex flex-col">
        <Navbar actionsRef={setNavbarSlot} titleRef={setNavbarTitleSlot} />
        {isPreview && (
          <div className="px-4 py-1.5 text-center text-sm font-medium text-amber-200 bg-amber-500/15 border-b border-amber-500/30">
            👁 {PREVIEW_NOTICE}
          </div>
        )}
        <div className="flex-1 overflow-y-auto">
          <Outlet context={{ navbarSlot, navbarTitleSlot }} />
        </div>
      </div>
    </>
  );
}
