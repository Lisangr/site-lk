import { useState } from 'react'
import { Check, Copy, Mail, MapPin, Phone, User } from 'lucide-react'
import type { Counterparty } from '../types/order'
import { Card, CardHeader } from './ui'

interface CounterpartyCardProps {
  title: string
  data: Counterparty
}

export function CounterpartyCard({ title, data }: CounterpartyCardProps) {
  const [copied, setCopied] = useState(false)

  const copyInn = async () => {
    try {
      await navigator.clipboard.writeText(data.inn ?? '')
      setCopied(true)
      setTimeout(() => setCopied(false), 1500)
    } catch {
      // clipboard unavailable
    }
  }

  return (
    <Card>
      <CardHeader title={title} />
      <div className="space-y-3 px-5 py-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="font-semibold text-slate-900">{data.name || '—'}</p>
          </div>
        </div>
        <dl className="space-y-2.5">
          <div className="flex items-center gap-2 text-sm">
            <dt className="w-24 shrink-0 text-slate-500">ИНН</dt>
            <dd className="tabular-nums text-slate-900">{data.inn || '—'}</dd>
            {data.inn && data.inn !== '-' && (
              <button
                onClick={copyInn}
                className="ml-1 inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs text-slate-500 hover:bg-slate-100 hover:text-slate-700"
                title="Скопировать ИНН"
              >
                {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                {copied ? 'Скопировано' : 'Копировать'}
              </button>
            )}
          </div>
          {data.kpp && (
            <div className="flex items-center gap-2 text-sm">
              <dt className="w-24 shrink-0 text-slate-500">КПП</dt>
              <dd className="tabular-nums text-slate-900">{data.kpp}</dd>
            </div>
          )}
          {data.address && (
            <div className="flex gap-3 text-sm">
              <dt className="flex w-24 shrink-0 items-start gap-1 text-slate-500">
                <MapPin className="mt-0.5 h-3.5 w-3.5" /> Адрес
              </dt>
              <dd className="text-slate-900">{data.address}</dd>
            </div>
          )}
          {data.contact_person && (
            <div className="flex gap-3 text-sm">
              <dt className="flex w-24 shrink-0 items-center gap-1 text-slate-500">
                <User className="h-3.5 w-3.5" /> Контакт
              </dt>
              <dd className="text-slate-900">{data.contact_person}</dd>
            </div>
          )}
          {data.phone && (
            <div className="flex gap-3 text-sm">
              <dt className="flex w-24 shrink-0 items-center gap-1 text-slate-500">
                <Phone className="h-3.5 w-3.5" /> Телефон
              </dt>
              <dd className="tabular-nums text-slate-900">{data.phone}</dd>
            </div>
          )}
          {typeof data.note === 'string' && data.note && (
            <p className="rounded-md bg-amber-50 px-2.5 py-1.5 text-xs text-amber-700">
              {data.note}
            </p>
          )}
          {data.email && (
            <div className="flex gap-3 text-sm">
              <dt className="flex w-24 shrink-0 items-center gap-1 text-slate-500">
                <Mail className="h-3.5 w-3.5" /> Email
              </dt>
              <dd className="text-slate-900">{data.email}</dd>
            </div>
          )}
        </dl>
      </div>
    </Card>
  )
}
