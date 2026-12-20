export type ItemStatus = 'matched' | 'pending' | string

export interface OrderItem {
  id: string | number
  sku: string
  name: string // исходная позиция клиента
  supplier_name?: string | null // предложенный товар поставщика
  unit: string
  quantity: number
  price: number
  total: number
  shipping_eta?: string | null
  item_status?: ItemStatus
}

export interface Counterparty {
  name?: string
  inn?: string
  kpp?: string
  address?: string
  contact_person?: string
  phone?: string
  email?: string
  [key: string]: unknown
}

export interface StatusHistoryEntry {
  id: string | number
  status: string
  comment?: string | null
  created_at: string
}

export type PaymentStatus = 'unpaid' | 'paid' | string

export interface OrderData {
  id: string | number
  number: string
  created_at: string
  status: string
  currency: string
  payment_status?: PaymentStatus | null
  processed_count?: number
  total_count?: number
  pending_count?: number
  buyer: Counterparty
  supplier?: Counterparty
  items: OrderItem[]
  total_amount: number
  vat_amount?: number
  history: StatusHistoryEntry[]
  raw_requisites?: Record<string, unknown>
}
