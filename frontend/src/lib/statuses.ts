export type StatusGroup = 'processing' | 'payment'

export interface StatusMeta {
  label: string
  group: StatusGroup
  description: string
  actionRequired: boolean
  actionHint?: string
}

// Пайплайн обработки заявки (без боковой ветки needs_info)
export const PIPELINE_STATUSES = [
  'Заявка получена',
  'Подбор товаров',
  'Счёт сформирован',
  'Оплата получена',
  'Товар отгружен',
  'Заявка выполнена',
] as const

export const ORDER_STATUSES: StatusMeta[] = [
  {
    label: 'Заявка получена',
    group: 'processing',
    description:
      'Ваша заявка зарегистрирована и получила номер. Менеджер проверяет список позиций перед началом подбора.',
    actionRequired: false,
  },
  {
    label: 'Подбор товаров',
    group: 'processing',
    description:
      'Специалист подбирает товары у поставщиков. Вы можете следить за статусом каждой позиции в таблице ниже.',
    actionRequired: false,
  },
  {
    label: 'Требуется уточнение',
    group: 'processing',
    description:
      'По некоторым позициям нужны уточнения (характеристики, количество, аналоги). Без ответа работа по ним приостановлена.',
    actionRequired: true,
    actionHint: 'Ответьте на запрос менеджера в ответном письме или по телефону.',
  },
  {
    label: 'Счёт сформирован',
    group: 'processing',
    description:
      'Все позиции подобраны, сформировано предложение и счёт. Счёт можно скачать в PDF и оплатить.',
    actionRequired: true,
    actionHint: 'Скачайте счёт и оплатите его в течение срока действия.',
  },
  {
    label: 'Оплата получена',
    group: 'payment',
    description:
      'Оплата по счёту поступила. Заявка передана в работу на комплектацию и отгрузку.',
    actionRequired: false,
  },
  {
    label: 'Товар отгружен',
    group: 'payment',
    description:
      'Заказ собран и передан в доставку. Сроки доставки указаны в счёте и согласованы с менеджером.',
    actionRequired: false,
  },
  {
    label: 'Заявка выполнена',
    group: 'payment',
    description:
      'Все товары поставлены, заявка закрыта. Спасибо за сотрудничество!',
    actionRequired: false,
  },
]

const BY_LABEL = new Map(ORDER_STATUSES.map((s) => [s.label, s]))

export function statusMeta(status: string): StatusMeta | undefined {
  return BY_LABEL.get(status)
}

export function isKnownStatus(status: string): boolean {
  return BY_LABEL.has(status)
}

export function statusBadgeClass(status: string): string {
  const meta = statusMeta(status)
  if (meta?.label === 'Заявка выполнена' || meta?.label === 'Оплата получена' || meta?.label === 'Товар отгружен') {
    return 'bg-emerald-50 text-emerald-700 ring-emerald-200'
  }
  if (meta?.label === 'Требуется уточнение') {
    return 'bg-red-50 text-red-700 ring-red-200'
  }
  if (meta?.label === 'Счёт сформирован') {
    return 'bg-indigo-50 text-indigo-700 ring-indigo-200'
  }
  if (meta) {
    return 'bg-amber-50 text-amber-700 ring-amber-200'
  }
  return 'bg-slate-100 text-slate-700 ring-slate-200'
}
