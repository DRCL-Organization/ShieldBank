import threading
import time
from dataclasses import dataclass
from decimal import Decimal


class InMemoryAccount:
    def __init__(self, initial_balance: Decimal) -> None:
        self.balance = initial_balance
        self._lock = threading.Lock()

    def withdraw(self, amount: Decimal, delay: float = 0.001) -> bool:
        with self._lock:
            current = self.balance
            if current < amount:
                return False
            if delay > 0:
                time.sleep(delay)
            self.balance = current - amount
            return True


@dataclass
class RunResult:
    expected_balance: Decimal
    actual_balance: Decimal
    lost_withdrawals: int


def run_once(
    *,
    num_threads: int = 50,
    initial_balance: Decimal = Decimal('5000.00'),
    withdraw_amount: Decimal = Decimal('100.00'),
    delay: float = 0.001,
) -> RunResult:
    account = InMemoryAccount(initial_balance)
    barrier = threading.Barrier(num_threads)

    def worker() -> None:
        barrier.wait()
        account.withdraw(withdraw_amount, delay=delay)

    threads = [threading.Thread(target=worker) for _ in range(num_threads)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    expected = max(Decimal('0.00'), initial_balance - withdraw_amount * num_threads)
    lost = int((account.balance - expected) // withdraw_amount)
    return RunResult(
        expected_balance=expected,
        actual_balance=account.balance,
        lost_withdrawals=lost,
    )


def run_stress_test(runs: int = 10) -> list[RunResult]:
    return [run_once() for _ in range(runs)]


if __name__ == '__main__':
    results = run_stress_test(runs=10)
    print('=== STRESS TEST CU threading.Lock (50 thread-uri x 10 rulari) ===')
    for i, res in enumerate(results, start=1):
        print(
            f'Rulare {i:2d}: asteptat={res.expected_balance} RON | '
            f'obtinut={res.actual_balance} RON | retrageri pierdute={res.lost_withdrawals}'
        )
