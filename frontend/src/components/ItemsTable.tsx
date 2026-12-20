import { useMemo, useState } from 'react'
import { ArrowDown, ArrowUp, ArrowUpDown, Clock, Search } from 'lucide-react'
import type { OrderItem } from '../types/order'
import { formatCurrency, formatNumber } from '../lib/formatters'
import { Card, CardHeader, Input } from './ui'

type SortKey = 'price' | 'quantity' | 'total'
type SortDir = 'asc' | 'desc'

interface ItemsTableProps {
  items: OrderItem[]
  currency: string
  totalAmount: number
}

const isPending = (item: OrderItem) => item.item_status === 'pending'

export function ItemsTable({ items, currency, totalAmount }: ItemsTableProps) {
  const [query, setQuery] = useState('')
  const [sortKey, setSortKey] = useState<SortKey>('total')
  const [sortDir, setSortDir] = useState<SortDir>('desc')

  const matched = useMemo(() => items.filter((i) => !isPending(i)), [items])
  const pending = useMemo(() => items.filter(isPending), [items])

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    const base = q
      ? items.filter(
          (i) =>
            i.sku.toLowerCase().includes(q) ||
            i.name.toLowerCase().includes(q) ||
            (i.supplier_name ?? '').toLowerCase().includes(q),
        )
      : [...items]
    base.sort((a, b) => {
      // необработанные позиции всегда в конце
      const ap = isPending(a) ? 1 : 0
      const bp = isPending(b) ? 1 : 0
      if (ap !== bp) return ap - bp
      const diff = a[sortKey] - b[sortKey]
      return sortDir === 'asc' ? diff : -diff
    })
    return base
  }, [items, query, sortKey, sortDir])

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir('desc')
    }
  }

  const SortIcon = ({ col }: { col: SortKey }) => {
    if (sortKey !== col) return <ArrowUpDown className="h-3.5 w-3.5 text-slate-300" />
    return sortDir === 'asc' ? (
      <ArrowUp className="h-3.5 w-3.5 text-indigo-600" />
    ) : (
      <ArrowDown className="h-3.5 w-3.5 text-indigo-600" />
    )
  }

  const thClass = 'px-3 py-3 text-xs font-semibold uppercase tracking-wide text-slate-500'

  return (
    <Card>
      <CardHeader
        title="Товарные позиции"
        subtitle={`${matched.length} из ${items.length} позиций подобрано`}
        action={
          <div className="relative w-full sm:w-96">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Поиск по позиции или предложению…"
              className="pl-9"
            />
          </div>
        }
      />
      <div className="overflow-x-auto">
        <table className="w-full min-w-[1080px] border-collapse text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50">
              <th className={`${thClass} w-12 text-center`}>№</th>
              <th className={`${thClass} text-left`}>Позиция клиента</th>
              <th className={`${thClass} text-left`}>Предложено поставщиком</th>
              <th className={`${thClass} text-right`}>Кол-во</th>
              <th className={`${thClass} text-left`}>Ед. изм.</th>
              <th className={`${thClass} text-right`}>
                <button
                  onClick={() => toggleSort('price')}
                  className="inline-flex items-center gap-1 uppercase tracking-wide hover:text-slate-700"
                >
                  Цена <SortIcon col="price" />
                </button>
              </th>
              <th className={`${thClass} text-right`}>
                <button
                  onClick={() => toggleSort('total')}
                  className="inline-flex items-center gap-1 uppercase tracking-wide hover:text-slate-700"
                >
                  Сумма <SortIcon col="total" />
                </button>
              </th>
              <th className={`${thClass} text-left`}>Срок отгрузки</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 && (
              <tr>
                <td colSpan={8} className="px-3 py-10 text-center text-slate-500">
                  Позиции не найдены
                </td>
              </tr>
            )}
            {filtered.map((item, idx) => {
              const pendingItem = isPending(item)
              return (
                <tr
                  key={item.id}
                  className={`border-b border-slate-100 last:border-0 ${
                    pendingItem ? 'bg-amber-50/50' : 'hover:bg-slate-50'
                  }`}
                >
                  <td className="px-3 py-3 text-center tabular-nums text-slate-400">
                    {idx + 1}
                  </td>
                  <td className="max-w-[260px] px-3 py-3 text-slate-900">{item.name}</td>
                  <td className="max-w-[300px] px-3 py-3">
                    {pendingItem ? (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-medium text-amber-800">
                        <Clock className="h-3.5 w-3.5" />
                        Ожидает подбора
                      </span>
                    ) : (
                      <div>
                        <p className="text-slate-900">{item.supplier_name || '—'}</p>
                        {item.sku && item.sku !== '-' && (
                          <p className="mt-0.5 font-mono text-xs text-slate-400">{item.sku}</p>
                        )}
                      </div>
                    )}
                  </td>
                  <td className="px-3 py-3 text-right tabular-nums text-slate-900">
                    {formatNumber(item.quantity)}
                  </td>
                  <td className="px-3 py-3 text-slate-600">{item.unit}</td>
                  {pendingItem ? (
                    <>
                      <td className="px-3 py-3 text-right text-slate-400">—</td>
                      <td className="px-3 py-3 text-right text-slate-400">—</td>
                    </>
                  ) : (
                    <>
                      <td className="px-3 py-3 text-right tabular-nums text-slate-900">
                        {formatCurrency(item.price, currency)}
                      </td>
                      <td className="px-3 py-3 text-right font-medium tabular-nums text-slate-900">
                        {formatCurrency(item.total, currency)}
                      </td>
                    </>
                  )}
                  <td className="px-3 py-3 text-slate-600">
                    {pendingItem ? '—' : item.shipping_eta || '—'}
                  </td>
                </tr>
              )
            })}
          </tbody>
          <tfoot>
            <tr className="border-t border-slate-200 bg-slate-50">
              <td colSpan={6} className="px-3 py-3 text-right text-sm font-medium text-slate-600">
                Оценено позиций: {matched.length} из {items.length}
                {pending.length > 0 && (
                  <span className="block text-xs font-normal text-amber-700">
                    {pending.length} поз. ожидают подбора — итог может измениться
                  </span>
                )}
              </td>
              <td className="px-3 py-3 text-right tabular-nums text-slate-900">
                {formatCurrency(matched.reduce((sum, i) => sum + i.total, 0), currency)}
              </td>
              <td />
            </tr>
            <tr className="border-t border-slate-200 bg-indigo-50/60">
              <td colSpan={6} className="px-3 py-3 text-right text-sm font-semibold text-slate-900">
                Итого к оплате (по оценённым позициям)
              </td>
              <td className="px-3 py-3 text-right text-lg font-bold tabular-nums text-indigo-700">
                {formatCurrency(totalAmount, currency)}
              </td>
              <td />
            </tr>
          </tfoot>
        </table>
      </div>
    </Card>
  )
}
