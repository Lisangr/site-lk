import { useCallback, useEffect, useState } from 'react'
import { AlertCircle, RefreshCw } from 'lucide-react'
import { api, ApiError } from './api/client'
import type { OrderData } from './types/order'
import { Header } from './components/Header'
import { OrderSummaryCard } from './components/OrderSummaryCard'
import { CounterpartyCard } from './components/CounterpartyCard'
import { ItemsTable } from './components/ItemsTable'
import { StatusTimeline } from './components/StatusTimeline'
import { ChangeStatusModal } from './components/ChangeStatusModal'
import { Button, Card } from './components/ui'

type LoadState =
  | { kind: 'loading' }
  | { kind: 'error'; message: string }
  | { kind: 'ready'; order: OrderData }

function Skeleton({ className = '' }: { className?: string }) {
  return <div className={`animate-pulse rounded-lg bg-slate-200 ${className}`} />
}

function LoadingSkeleton() {
  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
      <Skeleton className="h-32 w-full" />
      <div className="grid gap-6 lg:grid-cols-2">
        <Skeleton className="h-48" />
        <Skeleton className="h-48" />
      </div>
      <Skeleton className="h-96 w-full" />
      <Skeleton className="h-56 w-full" />
    </div>
  )
}

export default function App() {
  const [state, setState] = useState<LoadState>({ kind: 'loading' })
  const [modalOpen, setModalOpen] = useState(false)
  const [resetting, setResetting] = useState(false)

  const load = useCallback(() => {
    setState({ kind: 'loading' })
    api
      .getCurrentOrder()
      .then((order) => setState({ kind: 'ready', order }))
      .catch((err) =>
        setState({
          kind: 'error',
          message: err instanceof ApiError ? err.message : 'Не удалось загрузить данные заявки',
        }),
      )
  }, [])

  useEffect(load, [load])

  const handleReset = async () => {
    setResetting(true)
    try {
      await api.resetDemo()
      load()
    } catch (err) {
      setState({
        kind: 'error',
        message: err instanceof ApiError ? err.message : 'Не удалось сбросить демо-данные',
      })
    } finally {
      setResetting(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Header onReset={handleReset} resetting={resetting} />

      {state.kind === 'loading' && <LoadingSkeleton />}

      {state.kind === 'error' && (
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
          <Card className="mx-auto max-w-lg p-8 text-center">
            <AlertCircle className="mx-auto h-10 w-10 text-red-500" />
            <h2 className="mt-4 text-lg font-semibold text-slate-900">
              Не удалось загрузить заявку
            </h2>
            <p className="mt-2 text-sm text-slate-500">{state.message}</p>
            <Button className="mt-5" onClick={load}>
              <RefreshCw className="h-4 w-4" />
              Повторить
            </Button>
          </Card>
        </div>
      )}

      {state.kind === 'ready' && (
        <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
          <OrderSummaryCard order={state.order} onChangeStatus={() => setModalOpen(true)} />

          <div className={`grid gap-6 ${state.order.supplier?.name ? 'lg:grid-cols-2' : ''}`}>
            <CounterpartyCard title="Покупатель / плательщик" data={state.order.buyer} />
            {state.order.supplier?.name && (
              <CounterpartyCard title="Поставщик" data={state.order.supplier} />
            )}
          </div>

          <ItemsTable
            items={state.order.items}
            currency={state.order.currency}
            totalAmount={state.order.total_amount}
          />

          <StatusTimeline history={state.order.history} />

          <ChangeStatusModal
            orderId={state.order.id}
            open={modalOpen}
            currentStatus={state.order.status}
            onClose={() => setModalOpen(false)}
            onSaved={load}
          />
        </main>
      )}
    </div>
  )
}
