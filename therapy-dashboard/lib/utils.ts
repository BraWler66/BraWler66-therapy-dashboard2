/** The backend sends UTC times without a zone, which browsers would read as local. */
export const toDate = (time: string) => new Date(/(Z|[+-]\d\d:\d\d)$/.test(time) ? time : `${time}Z`);

const full = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' });
export const formatDate = (time: string) => full.format(toDate(time));

export function ago(time: string): string {
  const minutes = Math.floor((Date.now() - toDate(time).getTime()) / 60000);
  if (minutes < 1) return 'just now';
  if (minutes < 60) return `${minutes} min ago`;
  if (minutes < 1440) return `${Math.floor(minutes / 60)} h ago`;
  if (minutes < 2880) return 'yesterday';
  if (minutes < 10080) return `${Math.floor(minutes / 1440)} days ago`;
  return formatDate(time);
}

export const readable = (tag: string) => tag.replace(/[_-]+/g, ' ');
export const count = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

export function save(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = Object.assign(document.createElement('a'), { href: url, download: filename });
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
