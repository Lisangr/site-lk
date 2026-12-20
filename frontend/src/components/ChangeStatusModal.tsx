import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { ORDER_STATUSES, type StatusGroup } from '../lib/statuses'
import { Button, Textarea } from './ui'

interface ChangeStatusModalProps {
  orderId: string | number
  open: boolean
  currentStatus: string
  onClose: () => void
  onSaved: () => void
}

const GROUP_LABELS: Record<StatusGroup, string> = {
  processing: 'Обработка заявки',
  payment: 'Оплата и доставка',
}

export function ChangeStatusModal({
  orderId,
  open,
  currentStatus,
  onClose,
  onSaved,
}: ChangeStatusModalProps) {
  const options = ORDER_STATUSES.filter((s) => s.label !== currentStatus)
  const [status, setStatus] = useState<string>(options[0]?.label ?? '')
  const [comment, setComment] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (open) {
      setStatus(options[0]?.label ?? '')
      setComment('')
      setError(null)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open])

  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  if (!open) return null

  const submit = async () => {
    setSaving(true)
    setError(null)
    try {
      await api.updateStatus(orderId, status, comment.trim() || undefined)
      onSaved()
      onClose()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Не удалось изменить статус')
    } finally {
      setSaving(false)
    }
  }

  const groups: StatusGroup[] = ['processing', 'payment']

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-slate-900/40 p-4 sm:items-center"
      onClick={onClose}
    >
      <div
        className="max-h-[85vh] w-full max-w-lg overflow-y-auto rounded-xl bg-white p-5 shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <h3 className="text-base font-semibold text-slate-900">Изменить статус заявки</h3>
        <p className="mt-1 text-sm text-slate-500">
          Текущий статус:{' '}
          <span className="font-medium text-slate-700">{currentStatus}</span>
        </p>
        <p className="mt-1 text-xs text-slate-400">
          В прототипе статус меняется вручную — так можно посмотреть, как выглядит кабинет на
          разных этапах обработки.
        </p>

        <div className="mt-4 space-y-4">
          {groups.map((group) => (
            <div key={group}>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                {GROUP_LABELS[group]}
              </p>
              <div className="space-y-2">
                {options
                  .filter((s) => s.group === group)
                  .map((s) => (
                    <label
                      key={s.label}
                      className={`flex cursor-pointer items-start gap-3 rounded-lg border px-3 py-2.5 transition-colors ${
                        status === s.label
                          ? 'border-indigo-500 bg-indigo-50/60'
                          : 'border-slate-200 hover:border-slate-300 hover:bg-slate-50'
                      }`}
                    >
                      <input
                        type="radio"
                        name="order-status"
                        className="mt-1 h-4 w-4 accent-indigo-600"
                        checked={status === s.label}
                        onChange={() => setStatus(s.label)}
                      />
                      <span>
                        <span className="block text-sm font-medium text-slate-900">
                          {s.label}
                          {s.actionRequired && (
                            <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-amber-700">
                              нужно действие
                            </span>
                          )}
                        </span>
                        <span className="mt-0.5 block text-xs text-slate-500">
                          {s.description}
                        </span>
                      </span>
                    </label>
                  ))}
              </div>
            </div>
          ))}

          <div>
            <label className="mb-1.5 block text-sm font-medium text-slate-700">
              Комментарий <span className="font-normal text-slate-400">(необязательно)</span>
            </label>
            <Textarea
              rows={3}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Например: счёт проверен, всё корректно"
            />
          </div>
          {error && (
            <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>
          )}
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <Button variant="ghost" onClick={onClose} disabled={saving}>
            Отмена
          </Button>
          <Button onClick={submit} disabled={saving || !status}>
            {saving ? 'Сохранение…' : 'Сохранить'}
          </Button>
        </div>
      </div>
    </div>
  )
}
