import { MessageNotice } from './MessageModal'

interface StateMessageProps {
  title: string
  detail?: string
  tone?: 'neutral' | 'error' | 'success'
}

export function StateMessage({ title, detail, tone = 'neutral' }: StateMessageProps) {
  if (tone === 'error') {
    return <MessageNotice message={detail ?? title} title={title} tone="error" />
  }

  const toneClass = tone === 'success'
    ? 'border-[#21C76A]/50 text-[#21C76A]'
    : 'border-[#2C313A] text-[#A7ABB6]'

  return (
    <div className={`rounded border bg-[#141C27] px-4 py-3 ${toneClass}`} role="status">
      <p className="text-sm font-semibold">{title}</p>
      {detail && <p className="mt-1 text-xs opacity-80">{detail}</p>}
    </div>
  )
}
