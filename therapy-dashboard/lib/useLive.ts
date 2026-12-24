'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import { explain } from './api';

/** Loads data and keeps it fresh while the page is visible. */
export function useLive<T>(load: () => Promise<T>, seconds = 30) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState('');
  const loader = useRef(load);
  loader.current = load;

  const refresh = useCallback(async () => {
    try { setData(await loader.current()); setError(''); } catch (e) { setError(explain(e)); }
  }, []);
  useEffect(() => {
    refresh();
    const timer = setInterval(() => !document.hidden && refresh(), seconds * 1000);
    return () => clearInterval(timer);
  }, [refresh, seconds]);
  return { data, error, refresh };
}
