import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { createPortal } from 'react-dom'
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react'

type MessageTone = 'error' | 'success' | 'info'

interface MessageContent {
  title: string
  message: string
  tone: MessageTone
}

interface MessageContextValue {
  showMessage: (message: string, tone?: MessageTone, title?: string) => void
}

const MessageContext = createContext<MessageContextValue | null>(null)

export function MessageProvider({ children }: { children: ReactNode }) {
  const [activeMessage, setActiveMessage] = useState<MessageContent | null>(null)
  const closeButton = useRef<HTMLButtonElement>(null)
  const acknowledgeButton = useRef<HTMLButtonElement>(null)
  const showMessageRef = useRef<MessageContextValue['showMessage']>(() => {})
  const contextValue = useMemo<MessageContextValue>(() => ({
    showMessage: (message, tone, title) => showMessageRef.current(message, tone, title),
  }), [])

  showMessageRef.current = (message: string, tone: MessageTone = 'info', title?: string) => {
    const text = message.trim()
    if (!text) return
    setActiveMessage({
      message: text,
      tone,
      title: title ?? (tone === 'error' ? 'Something needs attention' : tone === 'success' ? 'Completed' : 'Update'),
    })
  }

  useEffect(() => {
    if (!activeMessage) return
    closeButton.current?.focus()
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setActiveMessage(null)
      if (event.key === 'Tab' && event.shiftKey && document.activeElement === closeButton.current) {
        event.preventDefault()
        acknowledgeButton.current?.focus()
      } else if (event.key === 'Tab' && !event.shiftKey && document.activeElement === acknowledgeButton.current) {
        event.preventDefault()
        closeButton.current?.focus()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [activeMessage])

  const icon = activeMessage?.tone === 'error'
    ? <AlertCircle size={20} />
    : activeMessage?.tone === 'success'
      ? <CheckCircle2 size={20} />
      : <Info size={20} />
  const toneClass = activeMessage?.tone === 'error'
    ? 'border-red-300/20 bg-red-300/10 text-red-200'
    : activeMessage?.tone === 'success'
      ? 'border-[#B7DD7A]/20 bg-[#B7DD7A]/10 text-[#B7DD7A]'
      : 'border-sky-300/20 bg-sky-300/10 text-sky-200'

  return (
    <MessageContext.Provider value={contextValue}>
      {children}
      {activeMessage && createPortal(
        <div
          className="fixed inset-0 z-[200] grid place-items-center bg-[#030807]/75 p-4 backdrop-blur-sm"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setActiveMessage(null)
          }}
        >
          <section
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="global-message-title"
            aria-describedby="global-message-description"
            className="w-full max-w-md overflow-hidden rounded-2xl border border-white/[0.1] bg-[#101917] shadow-[0_30px_100px_rgba(0,0,0,.65)]"
          >
            <div className="h-px bg-gradient-to-r from-transparent via-[#B7DD7A]/60 to-transparent" />
            <div className="flex items-start gap-4 p-5 sm:p-6">
              <span className={`mt-0.5 grid h-10 w-10 shrink-0 place-items-center rounded-xl border ${toneClass}`}>
                {icon}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex items-start justify-between gap-4">
                  <h2 id="global-message-title" className="font-display text-lg font-bold text-[#F0EEE7]">
                    {activeMessage.title}
                  </h2>
                  <button
                    ref={closeButton}
                    type="button"
                    onClick={() => setActiveMessage(null)}
                    aria-label="Close message"
                    className="rounded-md p-1 text-[#91A098] transition hover:bg-white/[0.06] hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-[#B7DD7A]"
                  >
                    <X size={17} />
                  </button>
                </div>
                <p id="global-message-description" className="mt-2 whitespace-pre-wrap text-sm leading-6 text-[#B7C1B9]">
                  {activeMessage.message}
                </p>
                <button
                  ref={acknowledgeButton}
                  type="button"
                  onClick={() => setActiveMessage(null)}
                  className="mt-5 rounded-lg bg-[#B7DD7A] px-4 py-2 text-xs font-bold text-[#172019] transition hover:bg-[#C8E895] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#B7DD7A]"
                >
                  Got it
                </button>
              </div>
            </div>
          </section>
        </div>,
        document.body,
      )}
    </MessageContext.Provider>
  )
}

export function MessageNotice({
  message,
  tone = 'info',
  title,
}: {
  message: string
  tone?: MessageTone
  title?: string
}) {
  const context = useContext(MessageContext)

  useEffect(() => {
    if (!message) return
    if (!context) throw new Error('MessageNotice must be rendered inside MessageProvider')
    context.showMessage(message, tone, title)
  }, [context, message, tone, title])

  return null
}
