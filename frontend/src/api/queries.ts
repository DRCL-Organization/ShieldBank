import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { apiRequest } from './client'
import type {
  AuditEntry,
  CreditScore,
  Me,
  Page,
  RiskResult,
  Transaction,
  TransferRequest,
} from './types'

export function useMe() {
  return useQuery({
    queryKey: ['me'],
    queryFn: () => apiRequest<Me>('/api/me/'),
  })
}

export function useAccountTransactions(accountId: number, page: number) {
  return useQuery({
    queryKey: ['transactions', accountId, page],
    queryFn: () =>
      apiRequest<Page<Transaction>>(`/api/accounts/${accountId}/transactions/?page=${page}`),
    placeholderData: keepPreviousData,
  })
}

export function useTransfer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (transfer: TransferRequest) =>
      apiRequest<Transaction>('/api/transfers/', {
        method: 'POST',
        body: JSON.stringify(transfer),
      }),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['me'] }),
        queryClient.invalidateQueries({ queryKey: ['transactions'] }),
        queryClient.invalidateQueries({ queryKey: ['credit-score'] }),
      ]),
  })
}

export function useRiskSimulation() {
  return useMutation({
    mutationFn: (simulations: number) =>
      apiRequest<RiskResult>(`/api/risk/var/?simulations=${simulations}`),
  })
}

export function useCreditScore() {
  return useQuery({
    queryKey: ['credit-score'],
    queryFn: () => apiRequest<CreditScore>('/api/credit-score/'),
  })
}

export function useAuditLog(limit: number, onlyBlocked: boolean) {
  return useQuery({
    queryKey: ['audit', limit, onlyBlocked],
    queryFn: () =>
      apiRequest<AuditEntry[]>(`/api/audit/?limit=${limit}${onlyBlocked ? '&blocked=true' : ''}`),
  })
}
