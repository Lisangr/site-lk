import type { StatusHistoryEntry } from '../types/order'
import { formatDateTime } from '../lib/formatters'
import { statusBadgeClass } from '../lib/statuses'
import { Card, CardHeader } from './ui'

interface StatusTimelineProps {
  history: StatusHistoryEntry[]
}

export function StatusTimeline({ history }: StatusTimelineProps) {
  const sorted = [...history].sort((a, b) => {
    const ta = new Date(a.created_at).getTime()
    const tb = new Date(b.created_at).getTime()
    if (Number.isNaN(ta) || Number.isNaN(tb)) return 0
    return ta - tb
  })

  return (
    <Card>
      <CardHeader title="История статусов" subtitle="События по заявке" />
      <ol className="relative space-y-6 px-5 py-5">
        {sorted.length === 0 && (
          <li className="text-sm text-slate-500">История пуста</li>
        )}
        {sorted.map((entry, idx) => (
          <li key={entry.id} className="relative flex gap-4 pl-1">
            <div className="flex flex-col items-center">
              <span
                className={`mt-1 h-3 w-3 shrink-0 rounded-full ring-4 ${
                  idx === sorted.length - 1
                    ? 'bg-indigo-600 ring-indigo-100'
                    : 'bg-slate-300 ring-slate-100'
                }`}
              />
              {idx < sorted.length - 1 && (
                <span className="mt-1 w-px flex-1 bg-slate-200" />
              )}
            </div>
            <div className="min-w-0 pb-1">
              <div className="flex flex-wrap items-center gap-2">
                <span
                  className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${statusBadgeClass(entry.status)}`}
                >
                  {entry.status}
                </span>
                <span className="text-xs tabular-nums text-slate-400">
                  {formatDateTime(entry.created_at)}
                </span>
              </div>
              {entry.comment && (
                <p className="mt-1.5 text-sm text-slate-600">{entry.comment}</p>
              )}
            </div>
          </li>
        ))}
      </ol>
    </Card>
  )
}
