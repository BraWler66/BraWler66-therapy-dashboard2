import { HELPLINES } from '@/lib/brand';

/** Shown when high-risk language is detected. Deliberately plain and still. */
export function Crisis() {
  return (
    <section role="alert" className="mb-7 rounded-3xl bg-[#fff6ee] p-6 text-left text-[#12211f]">
      <h2 className="text-2xl">Please talk to a person now</h2>
      <p className="mt-2">You deserve real help, and I am only an AI. If you may be in danger, call one of these.</p>
      <div className="mt-4 flex flex-wrap gap-3">
        {HELPLINES.map((h) => (
          <a key={h.number} href={h.href} className="inline-flex min-h-[3rem] flex-col justify-center rounded-2xl bg-[#12211f] px-5 py-2 text-[#fff6ee]">
            <span className="text-lg font-bold">Call {h.number}</span><span className="text-sm">{h.label}</span>
          </a>
        ))}
      </div>
      <p className="mt-4">Outside Pakistan, call your local emergency number.</p>
    </section>
  );
}
