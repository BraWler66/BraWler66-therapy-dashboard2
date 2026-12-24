'use client';

import { useEffect, useRef } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { X } from 'lucide-react';
import { useNotices } from '@/lib/store';

export function Notices() {
  const { list, dismiss } = useNotices();
  const ref = useRef<HTMLDivElement>(null);
  // Re-opening the popover lifts it above any drawer that opened in the meantime
  useEffect(() => {
    const box = ref.current;
    if (!list.length || !box?.showPopover) return;
    if (box.matches(':popover-open')) box.hidePopover();
    box.showPopover();
  }, [list.length]);
  return (
    <div ref={ref} {...{ popover: 'manual' }} aria-live="polite" className="notices pointer-events-none fixed inset-x-4 top-4 z-50 flex flex-col items-center gap-2">
      <AnimatePresence>
        {list.map((n) => (
          <motion.div
            key={n.id} layout role={n.problem ? 'alert' : 'status'}
            initial={{ opacity: 0, y: -18 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }}
            className="pointer-events-auto flex max-w-lg items-start gap-3 rounded-2xl border border-line bg-[var(--solid)] py-3 pl-5 pr-3 shadow-xl"
          >
            <p className={n.problem ? 'text-ember' : ''}>{n.text}</p>
            <button onClick={() => dismiss(n.id)} aria-label="Dismiss" className="-my-1 grid h-9 w-9 shrink-0 place-items-center"><X size={16} /></button>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
