import type { CSSProperties } from 'react';

const at = (i: number) => ({ '--i': i }) as CSSProperties;

/** Text that surfaces word by word. Screen readers get it as one sentence. */
export function Said({ children }: { children: string }) {
  return (
    <>
      <span className="sr-only">{children}</span>
      <span aria-hidden="true" className="said">
        {children.split(/\s+/).map((word, i) => <span key={i} style={at(Math.min(i, 40))}>{word}&nbsp;</span>)}
      </span>
    </>
  );
}

/** One word whose letters breathe wider and narrower. */
export function Breathing({ children }: { children: string }) {
  return (
    <>
      <span className="sr-only">{children}</span>
      <span aria-hidden="true" className="breathing">
        {[...children].map((letter, i) => <span key={i} style={at(i)}>{letter === ' ' ? '\u00a0' : letter}</span>)}
      </span>
    </>
  );
}
