import { cn } from '@/lib/utils'

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  hover?: boolean
}

export function Card({ hover = false, className, children, ...props }: CardProps) {
  return (
    <div
      className={cn(
        'rounded-2xl border border-zinc-200 bg-white p-4 shadow-sm dark:border-zinc-800 dark:bg-zinc-900',
        hover && 'cursor-pointer transition-all duration-200 hover:shadow-md hover:-translate-y-0.5 hover:border-red-200 dark:hover:border-red-900',
        className,
      )}
      {...props}
    >
      {children}
    </div>
  )
}
