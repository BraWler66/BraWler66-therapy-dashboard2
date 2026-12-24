import type { Message } from '@/lib/types';
import { NAME } from '@/lib/brand';
import { readable } from '@/lib/utils';

/** A finished conversation, for reading back. */
export function Transcript({ messages, name }: { messages: Message[]; name: string }) {
  if (!messages.length) return <p className="text-soft">Nothing was said in this session.</p>;
  return (
    <ol className="space-y-5">
      {messages.map((m, i) => (
        <li key={i} className={m.role === 'user' ? 'border-l-2 border-ember pl-4' : 'pl-[1.125rem]'}>
          <p className="text-sm text-soft">
            {m.role === 'user' ? name : NAME}
            {!!m.tags?.length && <span className="text-ember"> ({m.tags.map(readable).join(', ')})</span>}
          </p>
          <p className="whitespace-pre-wrap break-words">{m.content}</p>
        </li>
      ))}
    </ol>
  );
}
