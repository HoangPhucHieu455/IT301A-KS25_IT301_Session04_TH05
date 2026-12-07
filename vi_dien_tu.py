"""Nghiệp vụ lịch sử giao dịch ví ZaloPay của một người dùng.

Mỗi giao dịch là một list: [mã giao dịch, loại "NAP" hoặc "CHI", số tiền (đồng)]. Lịch sử xếp theo thời gian.
Số dư = tổng NAP - tổng CHI. Có hai cách cài: ĐỆ QUY (theo chỉ số, không cắt list) và VÒNG LẶP.
"""
import timeit

RECURSION_SAFE = 500           # lịch sử dài hơn mức này thì không dùng bản đệ quy
SAMPLE_TXS = [
    ["ZP001", "NAP", 500000], ["ZP002", "CHI", 45000], ["ZP003", "CHI", 120000],
    ["ZP004", "NAP", 200000], ["ZP005", "CHI", 89000], ["ZP006", "CHI", 35000],
]


def make_txs():
    """Có sẵn. Trả về bản sao lịch sử mẫu."""
    return [t[:] for t in SAMPLE_TXS]


def make_big_txs(n):
    """Có sẵn. Lịch sử giả lập n giao dịch."""
    return [[f"ZP{k}", "NAP" if k % 3 == 0 else "CHI", 1000 + k % 9 * 1000] for k in range(n)]


def money(amount):
    """Có sẵn. 411000 -> "411.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def net_rec(txs, i=0):
    """Số dư của txs[i:]. Đệ quy theo chỉ số i (không cắt list), không vòng lặp."""
    if i >= len(txs):
        return 0
    current_tx = txs[i]
    signed_amount = current_tx[2] if current_tx[1] == "NAP" else -current_tx[2]
    next_index = i + 1
    return signed_amount + net_rec(txs, next_index)


def net_loop(txs):
    """Số dư, viết bằng vòng lặp."""
    running_balance = 0
    for tx in txs:
        if tx[1] == "NAP":
            running_balance += tx[2]
        else:
            running_balance -= tx[2]
    return running_balance


def balance(txs):
    """Trả về bộ (số dư, "đệ quy" hoặc "vòng lặp"): dùng net_rec khi len(txs) <= RECURSION_SAFE, ngược lại dùng net_loop."""
    if len(txs) <= RECURSION_SAFE:
        return net_rec(txs), "đệ quy"
    return net_loop(txs), "vòng lặp"


def largest_spend(txs, i=0):
    """Khoản CHI lớn nhất trong txs[i:] (giao dịch, list) hoặc None; bằng nhau lấy khoản đứng trước.
    Đệ quy theo chỉ số, không vòng lặp, không max()."""
    if i >= len(txs):
        return None
    next_index = i + 1
    rest_largest = largest_spend(txs, next_index)
    current_tx = txs[i]
    if current_tx[1] != "CHI":
        return rest_largest
    if rest_largest is None or current_tx[2] >= rest_largest[2]:
        return current_tx
    return rest_largest


def add_tx(txs, kind_text, amount_text):
    """Ghi giao dịch vào cuối lịch sử, mã "ZP" + số thứ tự 3 chữ số; trả về giao dịch. Lỗi (lịch sử giữ nguyên):
    "Loại phải là NAP hoặc CHI", "Số tiền phải là số nguyên dương", "Số dư không đủ: còn <tiền>"."""
    kind = kind_text.strip().upper()
    if kind not in ("NAP", "CHI"):
        raise ValueError("Loại phải là NAP hoặc CHI")

    if isinstance(amount_text, bool):
        raise ValueError("Số tiền phải là số nguyên dương")
    raw_amount = str(amount_text).strip()
    if not raw_amount or not raw_amount.isascii() or not raw_amount.isdigit() or int(raw_amount) == 0:
        raise ValueError("Số tiền phải là số nguyên dương")
    amount = int(raw_amount)

    if kind == "CHI":
        current_balance, _ = balance(txs)
        if amount > current_balance:
            raise ValueError(f"Số dư không đủ: còn {money(current_balance)}")

    tx_code = f"ZP{len(txs) + 1:03d}"
    new_tx = [tx_code, kind, amount]
    txs.append(new_tx)
    return new_tx


def benchmark(sizes, number=20):
    """Với từng n trong sizes, trên make_big_txs(n): đo bằng timeit một lần net_rec và net_loop (ms).
    Trả về list bộ (n, ms đệ quy, ms vòng lặp)."""
    results = []
    for size_n in sizes:
        sample_txs = make_big_txs(size_n)
        rec_ms = (timeit.timeit(lambda: net_rec(sample_txs), number=number) / number) * 1000.0
        loop_ms = (timeit.timeit(lambda: net_loop(sample_txs), number=number) / number) * 1000.0
        results.append((size_n, rec_ms, loop_ms))
    return results


def recursion_fails(n):
    """True nếu net_rec trên make_big_txs(n) gặp RecursionError, False nếu chạy được."""
    sample_txs = make_big_txs(n)
    try:
        net_rec(sample_txs)
        return False
    except RecursionError:
        return True
