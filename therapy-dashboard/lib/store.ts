import { create } from 'zustand';

interface Notice { id: number; text: string; problem: boolean }

/** Short messages at the edge of the screen. */
export const useNotices = create<{ list: Notice[]; dismiss: (id: number) => void }>((set) => ({
  list: [],
  dismiss: (id) => set((s) => ({ list: s.list.filter((n) => n.id !== id) })),
}));

let next = 1;
export function notify(text: string, problem = false) {
  const id = next++;
  useNotices.setState((s) => ({ list: [...s.list.filter((n) => n.text !== text), { id, text, problem }].slice(-3) }));
  setTimeout(() => useNotices.getState().dismiss(id), problem ? 9000 : 4500);
}
