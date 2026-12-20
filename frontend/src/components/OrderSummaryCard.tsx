import { AlertCircle, CalendarDays, Check, FileSpreadsheet, FileText, PencilLine } from 'lucide-react'
import type { OrderData } from '../types/order'
import { formatCurrency, formatDate } from '../lib/formatters'
import { PIPELINE_STATUSES, statusBadgeClass, statusMeta } from '../lib/statuses'
import { invoicePdfUrl, reportUrl } from '../api/client'
import { Button, Card } from './ui'

interface OrderSummaryCardProps {
  order: OrderData
  onChangeStatus: () => void
}

const PAYMENT_LABELS: Record<string, { label: string; className: string }> = {
  unpaid: { label: 'Не оплачено', className: 'bg-slate-100 text-slate-600 ring-slate-200' },
  paid: { label: 'Оплачено', className: 'bg-emerald-50 text-emerald-700 ring-emerald-200' },
  partial: { label: 'Частично оплачено', className: 'bg-amber-50 text-amber-700 ring-amber-200' },
}

function StatusStepper({ current }: { current: string }) {
  const idx = (PIPELINE_STATUSES as readonly string[]).indexOf(current)
  if (idx === -1) return null
  return (
    <ol className="mt-5 flex flex-wrap items-center gap-y-2">
      {PIPELINE_STATUSES.map((s, i) => {
        const done = i < idx
        const active = i === idx
        return (
          <li key={s} className="flex items-center">
            {i > 0 && <span className={`mx-2 h-px w-4 sm:w-6 ${done || active ? 'bg-indigo-400' : 'bg-slate-200'}`} />}
            <span
              className={`flex items-center gap-1.5 text-xs font-medium ${
                active ? 'text-indigo-700' : done ? 'text-slate-500' : 'text-slate-400'
              }`}
            >
              <span
                className={`flex h-5 w-5 items-center justify-center rounded-full text-[10px] ${
                  active
                    ? 'bg-indigo-600 text-white'
                    : done
                      ? 'bg-emerald-100 text-emerald-700'
                      : 'bg-slate-100 text-slate-400'
                }`}
              >
                {done ? <Check className="h-3 w-3" /> : i + 1}
              </span>
              <span className="hidden md:inline">{s}</span>
            </span>
          </li>
        )
      })}
    </ol>
  )
}

export function OrderSummaryCard({ order, onChangeStatus }: OrderSummaryCardProps) {
  const meta = statusMeta(order.status)
  const payment = order.payment_status ? PAYMENT_LABELS[order.payment_status] : undefined
  const processed = order.processed_count ?? order.items.filter((i) => i.item_status !== 'pending').length
  const total = order.total_count ?? order.items.length
  const pendingPositions = order.items
    .map((it, i) => (it.item_status === 'pending' ? i + 1 : null))
    .filter((n): n is number => n !== null)
  const pendingNote =
    pendingPositions.length === 1
      ? `Сумма предварительная — изменится после подбора ${pendingPositions[0]}-й позиции.`
      : pendingPositions.length > 1
        ? `Сумма предварительная — изменится после подбора позиций ${pendingPositions.join(', ')}.`
        : null

  return (
    <Card className="overflow-hidden">
      <div className="flex flex-col gap-5 p-5 sm:p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-3">
              <h2 className="text-xl font-bold tracking-tight text-slate-900 sm:text-2xl">
                Заявка № {order.number}
              </h2>
              <span
                className={`inline-flex items-center rounded-full px-3 py-1 text-sm font-medium ring-1 ring-inset ${statusBadgeClass(order.status)}`}
              >
                {order.status}
              </span>
              {payment && (
                <span
                  className={`inline-flex items-center rounded-full px-3 py-1 text-xs font-medium ring-1 ring-inset ${payment.className}`}
                >
                  Оплата: {payment.label}
                </span>
              )}
            </div>
            <div className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-sm text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <CalendarDays className="h-4 w-4" />
                Создана: <span className="tabular-nums">{formatDate(order.created_at)}</span>
              </span>
              <span>
                Позиций:{' '}
                <span className="tabular-nums">
                  {processed} из {total} оценено
                </span>
              </span>
              <span>
                Итого по оценённым:{' '}
                <span className="font-semibold text-slate-900 tabular-nums">
                  {formatCurrency(order.total_amount, order.currency)}
                </span>
                {pendingNote && (
                  <span className="mt-0.5 block text-xs font-normal text-amber-700">
                    {pendingNote}
                  </span>
                )}
              </span>
            </div>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button variant="outline" onClick={() => window.open(invoicePdfUrl(order.id), '_blank')}>
              <FileText className="h-4 w-4" />
              Скачать счёт (PDF)
            </Button>
            <Button variant="outline" onClick={() => window.open(reportUrl(order.id), '_blank')}>
              <FileSpreadsheet className="h-4 w-4" />
              Выгрузить отчёт
            </Button>
            <Button onClick={onChangeStatus}>
              <PencilLine className="h-4 w-4" />
              Изменить статус
            </Button>
          </div>
        </div>

        {meta && (
          <div
            className={`rounded-lg px-4 py-3 text-sm ${
              meta.actionRequired ? 'bg-amber-50 text-amber-900' : 'bg-slate-50 text-slate-600'
            }`}
          >
            <p>{meta.description}</p>
            {pendingNote && (
              <p className="mt-1 text-amber-800">{pendingNote}</p>
            )}
            {meta.actionRequired && meta.actionHint && (
              <p className="mt-1 flex items-center gap-1.5 font-medium text-amber-800">
                <AlertCircle className="h-4 w-4" />
                Требуется ваше действие: {meta.actionHint}
              </p>
            )}
          </div>
        )}

        <StatusStepper current={order.status} />
      </div>
    </Card>
  )
}
