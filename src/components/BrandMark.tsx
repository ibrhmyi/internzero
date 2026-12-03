import Link from 'next/link';

export function WarmdoorLogo({ href = '/', showTag = false }: { href?: string; showTag?: boolean }) {
  return (
    <Link href={href} className="inline-flex items-center gap-2.5 group">
      <span
        className="inline-flex h-6 w-6 items-center justify-center rounded-[5px] bg-[#f26522] font-mono-code text-xs font-semibold text-white shadow-xs transition group-hover:bg-[#d95314]"
        aria-hidden="true"
      >
        W
      </span>
      <span className="text-[17px] font-semibold tracking-[-0.03em] text-[#141413]">Warmdoor</span>
      {showTag && (
        <span className="rounded border border-[#e6e3db] bg-[#f4f2ec] px-1.5 py-0.5 font-mono-code text-[10px] font-medium uppercase tracking-wider text-[#696862]">
          Beta
        </span>
      )}
    </Link>
  );
}
