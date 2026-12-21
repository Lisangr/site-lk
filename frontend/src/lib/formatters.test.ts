import { describe, expect, it } from 'vitest'
import { formatCurrency, formatDate, formatNumber } from './formatters'

const normalize = (s: string) => s.replace(/\s/g, ' ')

describe('formatCurrency', () => {
  it('форматирует рубли с копейками и символом ₽', () => {
    expect(normalize(formatCurrency(131786, 'RUB'))).toBe('131 786,00 ₽')
  })

  it('форматирует дробные значения', () => {
    expect(normalize(formatCurrency(1234.5, 'RUB'))).toBe('1 234,50 ₽')
  })

  it('не падает на неизвестной валюте', () => {
    expect(normalize(formatCurrency(10, 'XXX'))).toContain('10,00')
  })
})

describe('formatNumber', () => {
  it('форматирует количество без лишних нулей', () => {
    expect(normalize(formatNumber(2.5))).toBe('2,5')
  })
})

describe('formatDate', () => {
  it('возвращает прочерк для пустой строки', () => {
    expect(formatDate('')).toBe('—')
  })

  it('возвращает дату как есть для не-ISO строк', () => {
    expect(formatDate('21.12.2026')).toBe('21.12.2026')
  })
})
