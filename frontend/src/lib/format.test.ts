import { describe, expect, it } from 'vitest'

import type { Transaction } from '../api/types'
import {
  compactIban,
  dayLabel,
  formatCents,
  formatExpiry,
  formatMoney,
  formatSignedAmount,
  groupByDay,
  groupCardNumber,
  groupIban,
  plural,
  toCents,
  typedAmountToApi,
  typedAmountToCents,
} from './format'

function transaction(overrides: Partial<Transaction>): Transaction {
  return {
    id: 1,
    kind: 'transfer',
    direction: 'out',
    amount: '250.00',
    counterparty_iban: 'RO12SHBK0000000000000007',
    description: 'Chirie decembrie',
    created_at: '2026-12-10T09:14:00+02:00',
    ...overrides,
  }
}

describe('money', () => {
  it('adds amounts without floating point drift', () => {
    expect(toCents('0.10') + toCents('0.20')).toBe(toCents('0.30'))
    expect(formatCents(toCents('12450.00') + toCents('20800.55'))).toBe('33.250,55')
  })

  it('formats amounts the Romanian way', () => {
    expect(formatMoney('6000.00', 'RON')).toBe('6.000,00 RON')
    expect(formatMoney('1234567.5', 'RON')).toBe('1.234.567,50 RON')
  })

  it('signs incoming and outgoing amounts with a real minus sign', () => {
    expect(formatSignedAmount(transaction({ direction: 'in', amount: '4800.00' }))).toBe(
      '+4.800,00',
    )
    expect(formatSignedAmount(transaction({ direction: 'out' }))).toBe('−250,00')
  })
})

describe('typed amounts', () => {
  it('reads a comma as the decimal separator', () => {
    expect(typedAmountToApi('6.000,50')).toBe('6000.50')
    expect(typedAmountToApi(' 6 000,5 ')).toBe('6000.5')
    expect(typedAmountToApi('6000.50')).toBe('6000.50')
  })

  it('leaves what it cannot read for the server to reject', () => {
    expect(typedAmountToApi('-5')).toBe('-5')
    expect(typedAmountToCents('-5')).toBeNull()
    expect(typedAmountToCents('abc')).toBeNull()
  })
})

describe('IBAN', () => {
  it('groups by four characters and upper-cases', () => {
    expect(groupIban('ro49shbk0000000000000003')).toBe('RO49 SHBK 0000 0000 0000 0003')
    expect(groupIban('RO49 SHBK 00')).toBe('RO49 SHBK 00')
  })
})

describe('Romanian plurals', () => {
  it('adds "de" from twenty on', () => {
    expect(plural(1, 'secundă', 'secunde')).toBe('1 secundă')
    expect(plural(12, 'secundă', 'secunde')).toBe('12 secunde')
    expect(plural(20, 'secundă', 'secunde')).toBe('20 de secunde')
    expect(plural(101, 'scenariu', 'scenarii')).toBe('101 scenarii')
    expect(plural(100000, 'simulare', 'simulări')).toBe('100.000 de simulări')
  })
})

describe('days', () => {
  const now = new Date('2026-12-14T12:00:00')

  it('names today and yesterday', () => {
    expect(dayLabel(new Date('2026-12-14T08:00:00'), now)).toBe('Azi')
    expect(dayLabel(new Date('2026-12-13T23:59:00'), now)).toBe('Ieri')
    expect(dayLabel(new Date('2026-12-10T09:14:00'), now)).toBe('Joi, 10 decembrie')
  })

  it('groups consecutive transactions of the same day', () => {
    const groups = groupByDay(
      [
        transaction({ id: 3, created_at: '2026-12-14T10:00:00' }),
        transaction({ id: 2, created_at: '2026-12-14T08:00:00' }),
        transaction({ id: 1, created_at: '2026-12-12T08:00:00' }),
      ],
      now,
    )
    expect(groups.map((group) => [group.label, group.transactions.length])).toEqual([
      ['Azi', 2],
      ['Sâmbătă, 12 decembrie', 1],
    ])
  })
})

describe('card display', () => {
  it('groups the card number by four digits', () => {
    expect(groupCardNumber('4000123412341234')).toBe('4000 1234 1234 1234')
  })

  it('writes the expiry as MM/YY', () => {
    expect(formatExpiry(3, 2030)).toBe('03/30')
    expect(formatExpiry(12, 2031)).toBe('12/31')
  })
})

describe('compactIban', () => {
  it('matches a typed IBAN with the one the API stores', () => {
    expect(compactIban('ro49 shbk 0000 0000 0000 0002')).toBe('RO49SHBK0000000000000002')
  })
})
