'use client';

import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';

/** A panel from the right edge. The browser's own dialog handles focus and Escape. */
export function Drawer({ open, title, onClose, children }: {
  open: boolean; title: string; onClose: () => void; children: React.ReactNode;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (open && !ref.current?.open) ref.current?.showModal();
    if (!open) ref.current?.close();
  }, [open]);
  return (
    <dialog
      ref={ref} onClose={onClose} aria-label={title}
      onClick={(e) => e.target === ref.current && onClose()}
      className="drawer m-0 ml-auto h-dvh max-h-none w-full max-w-lg bg-[var(--solid)] p-0 text-ink"
    >
      {open && (
        <div className="flex h-full flex-col">
          <header className="flex items-center justify-between gap-4 border-b border-line px-6 py-4">
            <h2 className="text-2xl">{title}</h2>
            <button onClick={onClose} aria-label="Close" className="grid h-11 w-11 place-items-center"><X /></button>
          </header>
          <div className="flex-1 overflow-y-auto px-6 py-6">{children}</div>
        </div>
      )}
    </dialog>
  );
}
