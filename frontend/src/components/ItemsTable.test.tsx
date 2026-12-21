import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { OrderItem } from '../types/order'
import { ItemsTable } from './ItemsTable'

const items: OrderItem[] = [
  {
    id: 1,
    sku: 'SUP-001',
    name: 'Кабель ВВГнг 3х2.5',
    supplier_name: 'ООО Ромашка',
    unit: 'м',
    quantity: 100,
    price: 120.5,
    total: 12050,
    shipping_eta: '3 дня',
    item_status: 'matched',
  },
  {
    id: 2,
    sku: 'SUP-002',
    name: 'Автомат 16А',
    supplier_name: 'АО Электро',
    unit: 'шт',
    quantity: 10,
    price: 350,
    total: 3500,
    shipping_eta: '1 день',
    item_status: 'matched',
  },
  {
    id: 3,
    sku: '-',
    name: 'Редкий крепёж М8',
    supplier_name: null,
    unit: 'шт',
    quantity: 50,
    price: 0,
    total: 0,
    shipping_eta: null,
    item_status: 'pending',
  },
]

const renderTable = () =>
  render(<ItemsTable items={items} currency="RUB" totalAmount={15550} />)

describe('ItemsTable', () => {
  it('рендерит все позиции и помечает необработанную', () => {
    renderTable()
    expect(screen.getByText('Кабель ВВГнг 3х2.5')).toBeInTheDocument()
    expect(screen.getByText('Автомат 16А')).toBeInTheDocument()
    expect(screen.getByText('Редкий крепёж М8')).toBeInTheDocument()
    expect(screen.getByText('Ожидает подбора')).toBeInTheDocument()
  })

  it('необработанная позиция не показывает цену и сумму', () => {
    renderTable()
    const pendingRow = screen.getByText('Редкий крепёж М8').closest('tr')
    expect(pendingRow).not.toBeNull()
    // в строке pending цены/суммы заменены на «—»
    const cells = pendingRow!.querySelectorAll('td')
    const dashCount = Array.from(cells).filter((c) => c.textContent === '—').length
    expect(dashCount).toBeGreaterThanOrEqual(3)
  })

  it('фильтрует позиции по поисковому запросу (название и артикул)', () => {
    renderTable()
    const input = screen.getByPlaceholderText('Поиск по позиции или артикулу')

    fireEvent.change(input, { target: { value: 'SUP-002' } })
    expect(screen.queryByText('Кабель ВВГнг 3х2.5')).not.toBeInTheDocument()
    expect(screen.getByText('Автомат 16А')).toBeInTheDocument()

    fireEvent.change(input, { target: { value: 'крепёж' } })
    expect(screen.getByText('Редкий крепёж М8')).toBeInTheDocument()
    expect(screen.queryByText('Автомат 16А')).not.toBeInTheDocument()
  })

  it('показывает сообщение при пустой выдаче', () => {
    renderTable()
    fireEvent.change(screen.getByPlaceholderText('Поиск по позиции или артикулу'), {
      target: { value: 'несуществующий товар' },
    })
    expect(screen.getByText('Позиции не найдены')).toBeInTheDocument()
  })
})
