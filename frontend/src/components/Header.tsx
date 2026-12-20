import { useState } from 'react'
import { RotateCcw } from 'lucide-react'
import { Button } from './ui'

interface HeaderProps {
  onReset: () => void
  resetting: boolean
}

export function Header({ onReset, resetting }: HeaderProps) {
  const [confirming, setConfirming] = useState(false)

  const handleReset = () => {
    if (!confirming) {
      setConfirming(true)
      return
    }
    setConfirming(false)
    onReset()
  }

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white">
            КП
          </div>
          <div>
            <h1 className="text-base font-semibold text-slate-900">Кабинет покупателя</h1>
            <p className="text-xs text-slate-500">Портал закупок и снабжения</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-600 ring-1 ring-slate-200">
            Демо-доступ
          </span>
          <Button variant="outline" onClick={handleReset} disabled={resetting}>
            <RotateCcw className="h-4 w-4" />
            {resetting ? 'Сброс…' : confirming ? 'Подтвердить сброс' : 'Сбросить демо-данные'}
          </Button>
        </div>
      </div>
    </header>
  )
}
