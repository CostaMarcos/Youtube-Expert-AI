import Link from 'next/link'

export function Header() {
  return (
    <header className="sticky top-0 z-50 border-b border-zinc-200 bg-white/80 backdrop-blur-md dark:border-zinc-800 dark:bg-zinc-950/80">
      <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4">
        <Link href="/" className="flex items-center gap-2 group">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-red-600 text-white font-bold text-sm group-hover:bg-red-700 transition-colors">
            YT
          </span>
          <span className="font-semibold text-zinc-900 dark:text-zinc-100">
            Agents<span className="text-red-600">YT</span>
          </span>
        </Link>
        <span className="text-xs text-zinc-400">Análise Multi-Agent</span>
      </div>
    </header>
  )
}
