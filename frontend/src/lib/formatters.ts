const currencyFormatters = new Map<string, Intl.NumberFormat>()

export function formatCurrency(value: number, currency = 'RUB'): string {
  let fmt = currencyFormatters.get(currency)
  if (!fmt) {
    try {
      fmt = new Intl.NumberFormat('ru-RU', {
        style: 'currency',
        currency,
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })
    } catch {
      fmt = new Intl.NumberFormat('ru-RU', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })
    }
    currencyFormatters.set(currency, fmt)
  }
  return fmt.format(value)
}

export function formatNumber(value: number): string {
  return new Intl.NumberFormat('ru-RU', {
    maximumFractionDigits: 3,
  }).format(value)
}

export function formatDate(value: string): string {
  if (!value) return '—'
  const d = new Date(value)
  if (!Number.isNaN(d.getTime()) && /[-T:]/.test(value)) {
    return d.toLocaleDateString('ru-RU')
  }
  return value
}

export function formatDateTime(value: string): string {
  if (!value) return '—'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return value
  return d.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}
