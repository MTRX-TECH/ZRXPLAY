export function BrandLogo({ dark = false }: { dark?: boolean }) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <img
        src="/zrxplay-logo.jpg"
        alt="ZRXPLAY Logo"
        className="h-9 w-auto rounded-lg object-contain bg-black p-0.5 shadow-sm"
      />
      <div className="flex flex-col leading-none">
        <span
          className={`text-lg font-extrabold tracking-tight ${
            dark ? "text-white" : "text-slate-900"
          }`}
        >
          ZRXPLAY
        </span>
        <span
          className={`text-[10px] font-semibold tracking-widest uppercase ${
            dark ? "text-slate-400" : "text-slate-500"
          }`}
        >
          MTRX TECH
        </span>
      </div>
    </div>
  );
}
