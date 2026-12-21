import { expect, test } from '@playwright/test'

// E2E smoke: требует поднятый стек (make up / docker compose up -d --build).
// Тесты разделяют одну демо-заявку — workers: 1 в playwright.config.ts.

test.beforeEach(async ({ page }) => {
  await page.goto('/')
  await expect(page.getByText('Заявка № 853933')).toBeVisible({ timeout: 20_000 })
})

test('заявка 853933: итог по оценённым и позиция «Ожидает подбора»', async ({ page }) => {
  // Итог 131 786 ₽ — только по 9 оценённым позициям из 10
  await expect(page.getByText(/131\s*786,00/).first()).toBeVisible()
  await expect(page.getByText(/9 из 10 оценено/)).toBeVisible()
  // 10-я позиция в статусе pending
  await expect(page.getByText('Ожидает подбора')).toBeVisible()
  await expect(page.getByText('Сумма предварительная — изменится после подбора 10-й позиции.').first()).toBeVisible()
})

test('смена статуса сохраняется после reload, сброс возвращает исходный', async ({ page }) => {
  await page.getByRole('button', { name: 'Изменить статус' }).click()
  await page.locator('label', { hasText: 'Счёт сформирован' }).first().click()
  await page.getByRole('button', { name: 'Сохранить' }).click()

  await expect(page.getByText('Счёт сформирован').first()).toBeVisible({ timeout: 10_000 })

  // После перезагрузки статус берётся из БД, а не из памяти
  await page.reload()
  await expect(page.getByText('Заявка № 853933')).toBeVisible({ timeout: 20_000 })
  await expect(page.getByText('Счёт сформирован').first()).toBeVisible()

  // Сброс демо-данных возвращает исходный статус
  await page.getByRole('button', { name: 'Сбросить демо-данные' }).click()
  await page.getByRole('button', { name: 'Подтвердить сброс' }).click()
  await expect(page.getByText('Подбор товаров').first()).toBeVisible({ timeout: 15_000 })
})
