import {
  keepPreviousData,
  QueryClient,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'

import { apiRequest } from './client'
import type {
  AuditEntry,
  Beneficiary,
  Card,
  CardDetails,
  CardPaymentRequest,
  CardNetwork,
  CardStatus,
  CreditScore,
  Me,
  Page,
  RiskResult,
  SentTransfer,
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
        invalidateMoney(queryClient),
        queryClient.invalidateQueries({ queryKey: ['sent-transfers'] }),
      ]),
  })
}

function invalidateMoney(queryClient: QueryClient) {
  return Promise.all([
    queryClient.invalidateQueries({ queryKey: ['me'] }),
    queryClient.invalidateQueries({ queryKey: ['transactions'] }),
    queryClient.invalidateQueries({ queryKey: ['credit-score'] }),
  ])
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

export function useCards() {
  return useQuery({
    queryKey: ['cards'],
    queryFn: () => apiRequest<Card[]>('/api/cards/'),
  })
}

export function useIssueCard() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (request: { account: number; network: CardNetwork }) =>
      apiRequest<Card>('/api/cards/', { method: 'POST', body: JSON.stringify(request) }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cards'] }),
  })
}

export function useCardStatus(cardId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (status: CardStatus) =>
      apiRequest<Card>(`/api/cards/${cardId}/`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cards'] }),
  })
}

export function useRevealCard(cardId: number) {
  return useMutation({
    mutationFn: (password: string) =>
      apiRequest<CardDetails>(`/api/cards/${cardId}/reveal/`, {
        method: 'POST',
        body: JSON.stringify({ password }),
      }),
  })
}

export function useCardPayment(cardId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payment: CardPaymentRequest) =>
      apiRequest<Transaction>(`/api/cards/${cardId}/payments/`, {
        method: 'POST',
        body: JSON.stringify(payment),
      }),
    onSuccess: () => invalidateMoney(queryClient),
  })
}

export function useBeneficiaries() {
  return useQuery({
    queryKey: ['beneficiaries'],
    queryFn: () => apiRequest<Beneficiary[]>('/api/beneficiaries/'),
  })
}

export function useSaveBeneficiary() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (beneficiary: { name: string; iban: string }) =>
      apiRequest<Beneficiary>('/api/beneficiaries/', {
        method: 'POST',
        body: JSON.stringify(beneficiary),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['beneficiaries'] }),
  })
}

export function useRenameBeneficiary(beneficiaryId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (name: string) =>
      apiRequest<Beneficiary>(`/api/beneficiaries/${beneficiaryId}/`, {
        method: 'PATCH',
        body: JSON.stringify({ name }),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['beneficiaries'] }),
  })
}

export function useDeleteBeneficiary(beneficiaryId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () =>
      apiRequest<void>(`/api/beneficiaries/${beneficiaryId}/`, { method: 'DELETE' }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['beneficiaries'] }),
  })
}

export function useRecentTransfers() {
  return useQuery({
    queryKey: ['sent-transfers', 'recent'],
    queryFn: () => apiRequest<SentTransfer[]>('/api/transfers/recent/'),
  })
}

export function useBeneficiaryPayments(beneficiaryId: number) {
  return useQuery({
    queryKey: ['sent-transfers', 'beneficiary', beneficiaryId],
    queryFn: () => apiRequest<SentTransfer[]>(`/api/beneficiaries/${beneficiaryId}/payments/`),
  })
}
